# Changelog

## [1.5.0](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.4.0...v1.5.0) (2026-12-12)


### Features

* REMINDERS_ONLY option to skip non-reminder alerts ([#35](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/35)) ([f1163c0](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/f1163c02c2e54bf55f4b028ec342034abc9daf16))

## [1.4.0](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.3.0...v1.4.0) (2026-12-12)


### Features

* support running as a Home Assistant app ([#33](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/33)) ([1fc25b7](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/1fc25b764fc6a973317fc8ed06dce828729d6c1c))


### Bug Fixes

* prefer the saved token file over ECOBEE_REFRESH_TOKEN ([#32](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/32)) ([2487103](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/248710371e09891d4fd9cf20cf2344f88156906f))

## [1.3.0](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.2.2...v1.3.0) (2026-11-29)


### Features

* TLS and client certificate options for the MQTT connection ([#28](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/28)) ([cd20e1d](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/cd20e1d3552e3bec8d4904b16fdb4395d3398def))


### Bug Fixes

* treat an empty MQTT_PORT as unset ([#27](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/27)) ([e1ce964](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/e1ce9646cfb65977fa0df3113286fa516b6ddb0a))

## [1.2.2](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.2.1...v1.2.2) (2026-11-11)


### Miscellaneous Chores

* **deps:** bump python from 3.14-slim to 3.15-slim ([#24](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/24)) ([096d27c](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/096d27c0cba47166b35a7b3d0aae45d37927d12d))
* **deps:** update paho-mqtt requirement ([0e97aac](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/0e97aac911d8b46f435fd2ff0d4e9a966cc33ac7))
* **deps:** update paho-mqtt requirement from &lt;3.0,&gt;=2.1.0 to &gt;=2.2.0,&lt;3.0 ([#26](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/26)) ([0e97aac](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/0e97aac911d8b46f435fd2ff0d4e9a966cc33ac7))
* fix dependabot commit-message prefixes for conventional commits ([#23](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/23)) ([d014ecf](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/d014ecfb6008bf97019ac3be864904ab90a501b7))

## [1.2.1](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.2.0...v1.2.1) (2026-10-10)


### Miscellaneous Chores

* **deps:** bump actions/checkout from 4 to 7 ([#18](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/18)) ([d1d1409](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/d1d1409ac611fa225e5e93c5c054177168d89a9e))
* **deps:** bump amannn/action-semantic-pull-request from 5 to 6 ([#19](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/19)) ([5680a40](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/5680a400ce252d2bdd6f36317d39ae49ae06ea5a))
* **deps:** bump googleapis/release-please-action from 4 to 5 ([#20](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/20)) ([f4f0d1d](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/f4f0d1d0c9e4da9879a63d4ffec19cafea0f4361))

## [1.2.0](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.1.1...v1.2.0) (2026-09-17)


### Features

* **ci:** add ruff lint + format check ([#15](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/15)) ([343a9e8](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/343a9e825f7ec970aaa689da8b3ddb4471dd1643))

## [1.1.1](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.1.0...v1.1.1) (2026-09-17)


### Bug Fixes

* **ci:** use RELEASE_PLEASE_TOKEN so releases trigger downstream workflows ([#13](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/13)) ([9e3ebb0](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/9e3ebb0f5f80e07af80452d8875fa8181c314942))

## [1.1.0](https://github.com/zackwag/ecobeeAlerts2mqtt/compare/v1.0.3...v1.1.0) (2026-09-17)


### Features

* **ci:** adopt release-please ([#11](https://github.com/zackwag/ecobeeAlerts2mqtt/issues/11)) ([a6a5ae5](https://github.com/zackwag/ecobeeAlerts2mqtt/commit/a6a5ae51b0dd1ecb38f29d811b6bfdfe0cbc2101))
