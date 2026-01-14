# APsystems Solar Monitoring Integration for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/exergyheat/ha-integration-ap-systems)](https://github.com/exergyheat/ha-integration-ap-systems/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A Home Assistant custom integration for monitoring APsystems solar inverters using their OpenAPI.

## Features

- **System-Level Monitoring**: Energy production (today/month/year/lifetime), status indicator, capacity, and current power
- **ECU-Level Monitoring**: Per-ECU energy totals and real-time power output
- **Advanced Features**: Multi-system support, shared system handling, proper device registry hierarchy
- **Efficient Polling**: 5-minute updates with configurable intervals

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant
2. Go to **Integrations**
3. Click the three dots in the top right corner
4. Select **Custom repositories**
5. Add `https://github.com/exergyheat/ha-integration-ap-systems` as repository
6. Select **Integration** as category
7. Click **Add**
8. Search for "APsystems Solar Monitoring"
9. Click **Download**
10. Restart Home Assistant

### Manual Installation

1. Download the latest release from the [releases page](https://github.com/exergyheat/ha-integration-ap-systems/releases)
2. Copy the `apsystems` folder to your Home Assistant `custom_components` directory:
   ```
   custom_components/
   └── apsystems/
   ```
3. Restart Home Assistant

## Configuration

1. Go to **Settings** > **Devices & Services**
2. Click **+ Add Integration**
3. Search for "APsystems"
4. Enter your credentials:
   - **App ID**: 32-character string
   - **App Secret**: 12-character string
   - **System ID**: Your system ID
   - **Name**: (Optional) Custom name for your system
5. Click **Submit**

### Getting Your API Credentials

You'll need your APsystems API credentials (App ID, App Secret, and System ID). These can be obtained from:
- The APsystems installer portal under **API Management** or **Developer Settings**
- Contacting APsystems technical support

## Documentation

For detailed documentation including:
- Complete entity listing
- Energy dashboard integration
- Customization options
- Automation examples
- Troubleshooting guide

See the [full documentation](custom_components/apsystems/README.md).

## Support

- [Report a bug](https://github.com/exergyheat/ha-integration-ap-systems/issues)
- [Request a feature](https://github.com/exergyheat/ha-integration-ap-systems/issues)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
