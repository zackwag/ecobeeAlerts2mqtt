# ecobeeAlerts2mqtt

Polls ecobee for thermostat alerts/reminders (filter change, maintenance, etc.) and publishes them to Home Assistant via MQTT discovery — one `binary_sensor` per reminder, `on` while pending, `off` once cleared.

Acknowledgement happens on the thermostat itself (or the ecobee app); the next poll picks up that the alert cleared and flips the sensor off.

## Run as a Home Assistant App

On Home Assistant OS or Supervised, you can run ecobeeAlerts2mqtt as an app (formerly add-on) instead of a separate container. Add `https://github.com/zackwag/ha-addons` under Settings → Apps → App store → ⋮ → Repositories, then install **EcobeeAlerts2MQTT**. The options match the env vars below, lowercased, except for MQTT TLS and `TOKEN_FILE_PATH`. The first-run PIN shows up in the app's Log tab.

If you're moving from the container, stop it, then copy `refresh_token` from its `/data/ecobee_token.json` into the app's `ecobee_refresh_token` option so you don't have to authorize again.

## Env vars

| Variable | Required | Default | Notes |
|---|---|---|---|
| `ECOBEE_API_KEY` | yes | | From your ecobee developer app (scope: Smart Read) |
| `ECOBEE_REFRESH_TOKEN` | no | | Skip first-run PIN auth if you already have one. Ignored once the token file exists, since the token rotates on every use |
| `MQTT_CA_CERT` | no | | Path to a CA certificate (PEM) to verify the broker against, for a private CA |
| `MQTT_CLIENT_CERT` | no | | Path to a client certificate (PEM) for brokers that require one. Needs `MQTT_CLIENT_KEY` |
| `MQTT_CLIENT_KEY` | no | | Path to the client certificate's private key (PEM, unencrypted) |
| `MQTT_DISCOVERY_PREFIX` | no | `homeassistant` | |
| `MQTT_HOST` | yes | | |
| `MQTT_PASSWORD` | no | | |
| `MQTT_PORT` | no | `1883` | |
| `MQTT_TLS` | no | `false` | Connect over TLS, verifying the broker against the system trust store. Implied by `MQTT_CA_CERT` / `MQTT_CLIENT_CERT` / `MQTT_CLIENT_KEY` |
| `MQTT_TOPIC_PREFIX` | no | `ecobeeAlerts2mqtt` | |
| `MQTT_USERNAME` | no | | |
| `POLL_INTERVAL_SECONDS` | no | `300` | |
| `REMINDERS_ONLY` | no | `false` | Only publish maintenance reminders (filter, HVAC, UV lamp, etc.), skipping alerts like a sensor's low battery |
| `TOKEN_FILE_PATH` | no | `/data/ecobee_token.json` | Mount `/data` as a volume so the refresh token survives restarts |

### TLS

Set `MQTT_PORT` to the broker's TLS listener (usually `8883`); the broker's certificate must match `MQTT_HOST`. Mount the certificate files into the container (e.g. `./certs:/certs:ro`) and point the variables at them (`/certs/ca.crt`). With a client certificate, `MQTT_USERNAME` / `MQTT_PASSWORD` can be left out if the broker uses the certificate as the login. Certificates are read once at startup, so restart after renewing them.

## First run

1. Register a developer app at ecobee.com → Developer → Create New:
   Authorization Method **ecobee PIN**, scope **Smart Read**. Copy the API key.
2. Run the container with `ECOBEE_API_KEY` and `MQTT_HOST` set, `/data` mounted.
3. `docker logs -f` it — it'll print a PIN and wait (blocking, checking on the interval ecobee gives it). Go to ecobee.com → My Apps → Add Application, enter the PIN.
4. Once authorized it saves the refresh token to `/data/ecobee_token.json` and starts polling. Restarts after that are silent — no re-auth needed unless you revoke access on ecobee's side (refresh token rotates on every use and gets re-saved automatically).

## Compose example

```yaml
services:
  ecobee-alerts-2-mqtt:
    image: zackwag/ecobeealerts2mqtt
    restart: unless-stopped
    environment:
      ECOBEE_API_KEY: "[[ECOBEE_API_KEY]]"
      MQTT_HOST: mqtt.internal
      MQTT_USERNAME: "[[MQTT_USERNAME]]"
      MQTT_PASSWORD: "[[MQTT_PASSWORD]]"
    volumes:
      - ./data:/data
```

## Releasing

Push a version tag to `main` (e.g. `git tag v1.2.0 && git push origin v1.2.0`). That triggers `.github/workflows/release.yml`, which:

1. Creates a GitHub Release for the tag with auto-generated notes.
2. Builds the Docker image and pushes `zackwag/ecobeealerts2mqtt:1.2.0` and `:latest` to Docker Hub.

One-time setup: add `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (a Docker Hub access token, not your password) as repo secrets under Settings → Secrets and variables → Actions.

## Notes

- **Stable entities**: ecobee issues a new `acknowledgeRef` each time it raises the same reminder again (e.g. the next filter change), so the `binary_sensor` object_id is derived from the alert's `alertNumber` instead (a fixed numeric code ecobee documents, e.g. `3140` = HVAC maintenance, `3135` = UV lamp) -- not the ref, and not the free-text body either. That keeps one entity per distinct reminder that just flips `on`/`off` across recurrences, instead of spawning a new entity each time -- easier to build a persistent automation/notification against. `acknowledgeRef` and the full alert `text` are still published as attributes for reference.
- **Entity naming**: known maintenance-reminder `alertNumber`s are mapped to the same short names ecobee's own app uses (e.g. "HVAC Maintenance", "Furnace Filter", "UV Lamp") instead of the full sentence ecobee sends as `text`. Unrecognized alert numbers fall back to the raw text.
- **Entities exist before they fire**: every *enabled* reminder configured on the thermostat (Settings -> Reminders in the ecobee app) gets an entity right away, defaulting to `off`, not just ones currently due -- so you can build a notification/automation against it ahead of time instead of waiting for the entity to first appear. It flips `on` once ecobee actually raises the alert. Disabled reminders (e.g. a UV lamp reminder turned off) get no entity until re-enabled.
- **Restart gap**: if the service is down when a reminder clears, that reminder's entity keeps its last retained state (`on`) until the service is back up and confirms it's gone from ecobee's alerts. Not a correctness issue, just a delay bounded by your downtime.
- **Rate limits**: ecobee's API has hourly call limits per API key; the 5-minute default poll is comfortably under that for one API key.
