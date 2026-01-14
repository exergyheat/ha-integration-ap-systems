# APsystems Solar Monitoring Integration for Home Assistant

A Home Assistant custom integration for monitoring APsystems solar inverters using their OpenAPI.

## Features

### System-Level Monitoring
- **Energy Production**: Today, this month, this year, and lifetime totals
- **System Status**: Visual status indicator (green/yellow/red/grey)
- **System Capacity**: Total system capacity in kW
- **Current Power Output**: Real-time power generation

### ECU-Level Monitoring
- **Energy Totals**: Per-ECU daily, monthly, yearly, and lifetime energy
- **Current Power**: Real-time power output per ECU
- **ECU Type Detection**: Automatically detects standard ECU, ECU+Meter, or ECU+Storage

### Advanced Features
- **Shared System Support**: Handles sub-user systems with compound ECU IDs
- **Multiple ECU Support**: Monitors all ECUs in your system
- **Proper Device Registry**: Hierarchical device structure (System → ECU → Inverters)
- **Efficient Polling**: 5-minute updates for energy data, configurable intervals

## Installation

### HACS (Recommended)
1. Open HACS in Home Assistant
2. Go to "Integrations"
3. Click the three dots in the top right corner
4. Select "Custom repositories"
5. Add this repository URL
6. Search for "APsystems Solar Monitoring"
7. Click "Download"
8. Restart Home Assistant

### Manual Installation
Copy the `apsystems` folder to your Home Assistant `custom_components` directory:

```
custom_components/
└── apsystems/
    ├── translations/
    │   └── en.json
    ├── __init__.py
    ├── api.py
    ├── config_flow.py
    ├── const.py
    ├── coordinator.py
    ├── manifest.json
    ├── sensor.py
    └── strings.json
```

Then restart Home Assistant.

## Getting Your API Credentials

You'll need your APsystems API credentials:
- **App ID**: 32-character string
- **App Secret**: 12-character string
- **System ID**: Your system's unique identifier

### Option 1: APsystems Installer Portal
1. Log in to the APsystems installer portal
2. Navigate to **API Management** or **Developer Settings**
3. Generate new API credentials
4. Copy the App ID and App Secret

### Option 2: Contact APsystems Support
Contact APsystems technical support and request your App ID, App Secret, and System ID.

## Configuration

### Setup via UI
1. Go to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for "APsystems"
4. Enter your credentials:
   - **App ID**: 32-character string (e.g., `a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6`)
   - **App Secret**: 12-character string (e.g., `abc123def456`)
   - **System ID**: Your system ID (e.g., `2030000001234`)
   - **Name**: (Optional) Custom name for your system
5. Click **Submit**

The integration will automatically discover your solar system, all ECUs, and connected devices.

### Multiple Systems
If you have multiple systems, add each separately through the UI. Each will get its own entry.

### Verify Installation
1. Go to **Developer Tools** → **States**
2. Search for `sensor.apsystems` or your system name
3. You should see multiple sensors (status, energy today, etc.)

## Entities Created

### System-Level Sensors
| Entity | Description |
|--------|-------------|
| `sensor.apsystems_solar_status` | System status light |
| `sensor.apsystems_solar_energy_today` | Today's energy production (kWh) |
| `sensor.apsystems_solar_energy_this_month` | This month's energy (kWh) |
| `sensor.apsystems_solar_energy_this_year` | This year's energy (kWh) |
| `sensor.apsystems_solar_energy_lifetime` | Lifetime energy production (kWh) |

### Per-ECU Sensors
For each ECU (e.g., ECU ID `2030000001234`):
| Entity | Description |
|--------|-------------|
| `sensor.ecu_[id]_energy_today` | ECU daily energy (kWh) |
| `sensor.ecu_[id]_energy_this_month` | ECU monthly energy (kWh) |
| `sensor.ecu_[id]_energy_this_year` | ECU yearly energy (kWh) |
| `sensor.ecu_[id]_energy_lifetime` | ECU lifetime energy (kWh) |
| `sensor.ecu_[id]_current_power` | ECU current power output (W) |

## Energy Dashboard Integration

Add your APsystems sensors to the Home Assistant Energy Dashboard:

1. Go to **Settings** → **Dashboards** → **Energy**
2. Click **Add Solar Production**
3. Select `sensor.apsystems_solar_energy_today`
4. Click **Save**

## Customization

### Customize Entity Names
In `configuration.yaml`:
```yaml
homeassistant:
  customize:
    sensor.apsystems_solar_energy_today:
      friendly_name: "Solar Production Today"
      icon: mdi:solar-power

    sensor.apsystems_solar_current_power:
      friendly_name: "Current Solar Output"
```

### Template Sensors
Calculate your own metrics:
```yaml
template:
  - sensor:
      - name: "Solar Efficiency"
        unit_of_measurement: "%"
        state: >
          {% set power = states('sensor.ecu_xxx_current_power') | float(0) %}
          {% set capacity = state_attr('sensor.apsystems_solar_energy_lifetime', 'capacity_kw') | float(1) %}
          {{ ((power / 1000) / capacity * 100) | round(1) }}
```

## Automation Examples

### Notify When System Goes Offline
```yaml
automation:
  - alias: "Solar System Offline Alert"
    trigger:
      - platform: state
        entity_id: sensor.apsystems_solar_status
        to: 'grey'
        for:
          minutes: 15
    action:
      - service: notify.mobile_app
        data:
          title: "Solar System Offline"
          message: "Your solar system has been offline for 15 minutes"
```

### Daily Production Report
```yaml
automation:
  - alias: "Daily Solar Production Report"
    trigger:
      - platform: time
        at: "20:00:00"
    action:
      - service: notify.mobile_app
        data:
          title: "Solar Production Today"
          message: >
            Generated {{ states('sensor.apsystems_solar_energy_today') }} kWh today
```

### Low Production Warning
```yaml
automation:
  - alias: "Low Solar Production Warning"
    trigger:
      - platform: time
        at: "16:00:00"
    condition:
      - condition: numeric_state
        entity_id: sensor.apsystems_solar_energy_today
        below: 10
      - condition: state
        entity_id: weather.home
        state: 'sunny'
    action:
      - service: notify.mobile_app
        data:
          title: "Low Solar Production"
          message: "Only {{ states('sensor.apsystems_solar_energy_today') }} kWh today, but it's sunny. Check system."
```

## Troubleshooting

### Integration Not Showing in Add Integration
1. Check file structure matches exactly
2. Restart Home Assistant
3. Check logs: **Settings** → **System** → **Logs**
4. Look for errors mentioning `apsystems`

### Authentication Failed
1. Verify credentials are correct (no extra spaces)
2. Ensure App ID is exactly 32 characters
3. Ensure App Secret is exactly 12 characters
4. Try regenerating credentials from APsystems portal

### No Data / Sensors Unavailable
1. Check Home Assistant logs for API errors
2. Verify system is online in APsystems mobile app
3. Check internet connectivity
4. Enable debug logging (see below)

### Rate Limiting
The APsystems API has rate limits. This integration:
- Polls system data every 5 minutes
- Refreshes device details every 30 minutes
- Fetches current power every 1 minute (when available)

Rate limit errors should resolve automatically.

## Debug Logging

Enable detailed logging in `configuration.yaml`:
```yaml
logger:
  default: warning
  logs:
    custom_components.apsystems: debug
    custom_components.apsystems.api: debug
    custom_components.apsystems.coordinator: debug
```

Check logs at **Settings** → **System** → **Logs** or `/config/home-assistant.log`.

## Updating

### Manual Update
1. Download new version
2. Replace files in `/config/custom_components/apsystems/`
3. Restart Home Assistant

### HACS Update
1. HACS will notify of updates
2. Click **Update**
3. Restart Home Assistant

## Uninstalling

1. Go to **Settings** → **Devices & Services**
2. Find "APsystems Solar Monitoring"
3. Click three dots → **Delete**
4. (Optional) Delete `/config/custom_components/apsystems/`
5. Restart Home Assistant

## Development Roadmap

### Completed
- Config flow with validation
- API client with signature authentication
- System-level sensors
- ECU-level sensors
- Current power monitoring
- Device registry integration

### Planned
- Per-inverter sensors (voltage, current, temperature per channel)
- Meter sensors (consumed/exported/imported energy)
- Storage sensors (SOC, charge/discharge power)
- Historical energy graphs
- Service calls for manual refresh

## Technical Details

### API Authentication
This integration implements APsystems' signature-based authentication:
- Uses HMAC-SHA256 for request signing
- Generates unique nonce for each request
- Includes timestamp validation
- Fully compliant with APsystems OpenAPI specification

### Architecture
- **Data Update Coordinator**: Efficient polling with automatic error handling
- **API Client**: Standalone, reusable client with proper authentication
- **Entity Platform**: Sensor-only (for now)
- **Device Hierarchy**: System → ECU → Inverters

### Performance
- ~5 API calls per 5-minute cycle
- Async throughout (non-blocking)
- Implements exponential backoff on errors
- Automatic cleanup on unload

## License

This integration is provided as-is for personal use. APsystems and associated trademarks are property of their respective owners.
