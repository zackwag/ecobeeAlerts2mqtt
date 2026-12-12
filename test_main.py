import json
from unittest.mock import MagicMock, patch

import pytest

from main import (
    _EQUIPMENT_TYPE_TO_ALERT_NUMBER,
    _REMINDER_NAMES,
    _load_addon_options,
    _load_token,
    _mqtt_tls_from_env,
    _require_env,
    _save_token,
)

# --- _require_env ---


class TestRequireEnv:
    def test_returns_value(self, monkeypatch):
        monkeypatch.setenv("TEST_KEY", "val")
        assert _require_env("TEST_KEY") == "val"

    def test_exits_on_missing(self, monkeypatch):
        monkeypatch.delenv("MISSING_KEY", raising=False)
        with pytest.raises(SystemExit):
            _require_env("MISSING_KEY")

    def test_exits_on_empty(self, monkeypatch):
        monkeypatch.setenv("EMPTY_KEY", "")
        with pytest.raises(SystemExit):
            _require_env("EMPTY_KEY")


# --- _load_addon_options ---


class TestLoadAddonOptions:
    def test_missing_file_is_noop(self, tmp_path):
        environ = {}
        _load_addon_options(environ, str(tmp_path / "missing.json"))
        assert environ == {}

    def test_maps_options_to_env(self, tmp_path):
        options = tmp_path / "options.json"
        options.write_text(
            json.dumps(
                {
                    "ecobee_api_key": "key",
                    "mqtt_host": "core-mosquitto",
                    "mqtt_port": 1883,
                    "mqtt_tls": False,
                    "mqtt_username": "",
                    "ecobee_refresh_token": None,
                }
            )
        )
        environ = {"MQTT_HOST": "already-set"}
        _load_addon_options(environ, str(options))
        assert environ == {
            "ECOBEE_API_KEY": "key",
            "MQTT_HOST": "already-set",
            "MQTT_PORT": "1883",
            "MQTT_TLS": "false",
        }


# --- _load_token / _save_token ---


class TestTokenPersistence:
    def test_load_existing(self, tmp_path):
        token_file = tmp_path / "token.json"
        token_file.write_text(json.dumps({"refresh_token": "rt-saved"}))
        assert _load_token(str(token_file)) == "rt-saved"

    def test_load_missing_file(self, tmp_path):
        assert _load_token(str(tmp_path / "missing.json")) is None

    def test_load_missing_key(self, tmp_path):
        token_file = tmp_path / "token.json"
        token_file.write_text(json.dumps({"other": "data"}))
        assert _load_token(str(token_file)) is None

    def test_save_creates_file(self, tmp_path):
        token_file = tmp_path / "subdir" / "token.json"
        _save_token(str(token_file), "new-rt")
        assert token_file.exists()
        data = json.loads(token_file.read_text())
        assert data["refresh_token"] == "new-rt"

    def test_save_overwrites(self, tmp_path):
        token_file = tmp_path / "token.json"
        _save_token(str(token_file), "first")
        _save_token(str(token_file), "second")
        data = json.loads(token_file.read_text())
        assert data["refresh_token"] == "second"


# --- Lookup tables ---


class TestLookupTables:
    def test_reminder_names_keys_are_ints(self):
        for key in _REMINDER_NAMES:
            assert isinstance(key, int)

    def test_equipment_type_maps_to_valid_alert_numbers(self):
        for eq_type, alert_num in _EQUIPMENT_TYPE_TO_ALERT_NUMBER.items():
            assert alert_num in _REMINDER_NAMES, f"{eq_type} -> {alert_num} not in _REMINDER_NAMES"

    def test_known_mappings(self):
        assert _REMINDER_NAMES[3130] == "Furnace Filter"
        assert _REMINDER_NAMES[3136] == "AC Maintenance"
        assert _EQUIPMENT_TYPE_TO_ALERT_NUMBER["furnaceFilter"] == 3130
        assert _EQUIPMENT_TYPE_TO_ALERT_NUMBER["ac"] == 3136


# --- main loop alert processing ---


class TestAlertProcessing:
    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_firing_alert_published_as_on(self, MockClient, MockPub, mock_sleep, monkeypatch):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "rt")

        mock_client = MagicMock()
        MockClient.return_value = mock_client
        mock_client.refresh_token = "rt"

        mock_pub = MagicMock()
        MockPub.return_value = mock_pub
        mock_pub.publish_discovery.return_value = "ecobee_alert_t1_3130"

        mock_client.get_thermostats_with_alerts.return_value = [
            {
                "identifier": "t1",
                "name": "Living Room",
                "alerts": [
                    {
                        "acknowledgeRef": "ack-1",
                        "alertNumber": 3130,
                        "text": "Change filter",
                        "alertType": "reminder",
                        "date": "2025-01-01",
                        "time": "12:00",
                        "severity": 2,
                    }
                ],
                "notificationSettings": {"equipment": []},
            }
        ]

        from main import main

        with pytest.raises(StopIteration):
            main()

        mock_pub.publish_state.assert_called()
        state_calls = [
            c
            for c in mock_pub.publish_state.call_args_list
            if c[1].get("is_on") is True or (c[0] and len(c[0]) > 1 and c[0][1] is True)
        ]
        assert len(state_calls) >= 1

    @pytest.mark.parametrize(
        "reminders_only, expected", [("true", ["3130"]), ("", ["3130", "1026"])]
    )
    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_reminders_only_skips_other_alerts(
        self, MockClient, MockPub, mock_sleep, monkeypatch, reminders_only, expected
    ):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "rt")
        monkeypatch.setenv("REMINDERS_ONLY", reminders_only)
        MockClient.return_value.refresh_token = "rt"
        MockClient.return_value.get_thermostats_with_alerts.return_value = [
            {
                "identifier": "t1",
                "alerts": [
                    {"acknowledgeRef": "ack-1", "alertNumber": 3130, "text": "Change filter"},
                    {"acknowledgeRef": "ack-2", "alertNumber": 1026, "text": "Low battery"},
                ],
            }
        ]

        from main import main

        with pytest.raises(StopIteration):
            main()

        keys = [c.args[2] for c in MockPub.return_value.publish_discovery.call_args_list]
        assert keys == expected

    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_equipment_without_alert_published_as_off(
        self, MockClient, MockPub, mock_sleep, monkeypatch
    ):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "rt")

        mock_client = MagicMock()
        MockClient.return_value = mock_client
        mock_client.refresh_token = "rt"

        mock_pub = MagicMock()
        MockPub.return_value = mock_pub
        mock_pub.publish_discovery.return_value = "ecobee_alert_t1_3130"

        mock_client.get_thermostats_with_alerts.return_value = [
            {
                "identifier": "t1",
                "name": "Living Room",
                "alerts": [],
                "notificationSettings": {
                    "equipment": [
                        {
                            "type": "furnaceFilter",
                            "enabled": True,
                            "remindMeDate": "2025-06-01",
                            "filterLastChanged": "2025-01-01",
                        }
                    ]
                },
            }
        ]

        from main import main

        with pytest.raises(StopIteration):
            main()

        off_calls = [
            c
            for c in mock_pub.publish_state.call_args_list
            if c[1].get("is_on") is False or (c[0] and len(c[0]) > 1 and c[0][1] is False)
        ]
        assert len(off_calls) >= 1

    @patch("main.time.sleep", side_effect=[None, StopIteration])
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_stale_alerts_cleared(self, MockClient, MockPub, mock_sleep, monkeypatch):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "rt")

        mock_client = MagicMock()
        MockClient.return_value = mock_client
        mock_client.refresh_token = "rt"

        mock_pub = MagicMock()
        MockPub.return_value = mock_pub
        mock_pub.publish_discovery.return_value = "ecobee_alert_t1_3130"

        alert_thermostat = {
            "identifier": "t1",
            "name": "Living Room",
            "alerts": [{"acknowledgeRef": "ack-1", "alertNumber": 3130}],
            "notificationSettings": {"equipment": []},
        }
        no_alert_thermostat = {
            "identifier": "t1",
            "name": "Living Room",
            "alerts": [],
            "notificationSettings": {"equipment": []},
        }
        mock_client.get_thermostats_with_alerts.side_effect = [
            [alert_thermostat],
            [no_alert_thermostat],
        ]

        from main import main

        with pytest.raises(StopIteration):
            main()

        last_publish_state = mock_pub.publish_state.call_args_list[-1]
        assert last_publish_state[1].get("is_on") is False or (
            last_publish_state[0]
            and len(last_publish_state[0]) > 1
            and last_publish_state[0][1] is False
        )

    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_disabled_equipment_skipped(self, MockClient, MockPub, mock_sleep, monkeypatch):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "rt")

        mock_client = MagicMock()
        MockClient.return_value = mock_client
        mock_client.refresh_token = "rt"

        mock_pub = MagicMock()
        MockPub.return_value = mock_pub

        mock_client.get_thermostats_with_alerts.return_value = [
            {
                "identifier": "t1",
                "name": "T",
                "alerts": [],
                "notificationSettings": {
                    "equipment": [{"type": "furnaceFilter", "enabled": False}]
                },
            }
        ]

        from main import main

        with pytest.raises(StopIteration):
            main()

        mock_pub.publish_discovery.assert_not_called()

    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_token_rotation_saved(self, MockClient, MockPub, mock_sleep, monkeypatch, tmp_path):
        token_file = str(tmp_path / "token.json")
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "old-rt")
        monkeypatch.setenv("TOKEN_FILE_PATH", token_file)

        mock_client = MagicMock()
        MockClient.return_value = mock_client
        mock_client.refresh_token = "new-rt"
        mock_client.get_thermostats_with_alerts.return_value = []

        mock_pub = MagicMock()
        MockPub.return_value = mock_pub

        from main import main

        with pytest.raises(StopIteration):
            main()

        with open(token_file) as f:
            data = json.load(f)
        assert data["refresh_token"] == "new-rt"

    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_saved_token_wins_over_env(
        self, MockClient, MockPub, mock_sleep, monkeypatch, tmp_path
    ):
        token_file = tmp_path / "token.json"
        token_file.write_text(json.dumps({"refresh_token": "saved-rt"}))
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "stale-rt")
        monkeypatch.setenv("TOKEN_FILE_PATH", str(token_file))
        MockClient.return_value.refresh_token = "saved-rt"
        MockClient.return_value.get_thermostats_with_alerts.return_value = []

        from main import main

        with pytest.raises(StopIteration):
            main()

        MockClient.assert_called_once_with("key", "saved-rt")


# --- MQTT_PORT ---


class TestMqttPort:
    @pytest.mark.parametrize("val", [None, ""])
    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_defaults_to_1883(self, MockClient, MockPub, mock_sleep, monkeypatch, val):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "rt")
        if val is None:
            monkeypatch.delenv("MQTT_PORT", raising=False)
        else:
            monkeypatch.setenv("MQTT_PORT", val)
        MockClient.return_value.refresh_token = "rt"
        MockClient.return_value.get_thermostats_with_alerts.return_value = []

        from main import main

        with pytest.raises(StopIteration):
            main()

        assert MockPub.call_args.kwargs["port"] == 1883


# --- MQTT TLS env vars ---


class TestMqttTlsFromEnv:
    def test_off_by_default(self):
        assert _mqtt_tls_from_env({}) is None

    @pytest.mark.parametrize("val", ["false", "0", "no", ""])
    def test_explicit_false_is_off(self, val):
        assert _mqtt_tls_from_env({"MQTT_TLS": val}) is None

    @pytest.mark.parametrize("val", ["true", "TRUE", "1", "yes"])
    def test_flag_uses_system_trust_store(self, val):
        assert _mqtt_tls_from_env({"MQTT_TLS": val}) == {
            "ca_certs": None,
            "certfile": None,
            "keyfile": None,
        }

    def test_ca_cert_implies_tls(self):
        assert _mqtt_tls_from_env({"MQTT_CA_CERT": "/certs/ca.crt"}) == {
            "ca_certs": "/certs/ca.crt",
            "certfile": None,
            "keyfile": None,
        }

    def test_client_certificate(self):
        env = {
            "MQTT_CA_CERT": "/certs/ca.crt",
            "MQTT_CLIENT_CERT": "/certs/client.crt",
            "MQTT_CLIENT_KEY": "/certs/client.key",
        }
        assert _mqtt_tls_from_env(env) == {
            "ca_certs": "/certs/ca.crt",
            "certfile": "/certs/client.crt",
            "keyfile": "/certs/client.key",
        }

    @pytest.mark.parametrize("only", ["MQTT_CLIENT_CERT", "MQTT_CLIENT_KEY"])
    def test_cert_and_key_must_be_set_together(self, only):
        with pytest.raises(ValueError, match="must be set together"):
            _mqtt_tls_from_env({only: "/certs/client.pem"})

    def test_false_with_cert_files_is_rejected(self):
        with pytest.raises(ValueError, match="MQTT_TLS is false but MQTT_CA_CERT"):
            _mqtt_tls_from_env({"MQTT_TLS": "false", "MQTT_CA_CERT": "/certs/ca.crt"})

    def test_unrecognized_value_is_rejected(self):
        with pytest.raises(ValueError, match="true or false"):
            _mqtt_tls_from_env({"MQTT_TLS": "ture"})


class TestMainTls:
    @patch("main.time.sleep", side_effect=StopIteration)
    @patch("main.MqttPublisher")
    @patch("main.EcobeeClient")
    def test_passes_tls_to_publisher(self, MockClient, MockPub, mock_sleep, monkeypatch):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("ECOBEE_REFRESH_TOKEN", "rt")
        monkeypatch.setenv("MQTT_CA_CERT", "/certs/ca.crt")
        MockClient.return_value.refresh_token = "rt"
        MockClient.return_value.get_thermostats_with_alerts.return_value = []

        from main import main

        with pytest.raises(StopIteration):
            main()

        assert MockPub.call_args.kwargs["tls"]["ca_certs"] == "/certs/ca.crt"

    @patch("main.MqttPublisher")
    def test_invalid_tls_config_exits(self, MockPub, monkeypatch):
        monkeypatch.setenv("ECOBEE_API_KEY", "key")
        monkeypatch.setenv("MQTT_HOST", "mqtt")
        monkeypatch.setenv("MQTT_CLIENT_CERT", "/certs/client.crt")

        from main import main

        with pytest.raises(SystemExit):
            main()
        MockPub.assert_not_called()
