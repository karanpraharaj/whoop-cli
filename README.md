# Whoop CLI

A command-line interface for accessing your Whoop fitness data using the official Whoop API v2.

## Features

- **Recovery**: Recovery score, HRV, RHR, SpO2, skin temperature
- **Sleep**: Duration, efficiency, performance, sleep stages (Light/Deep/REM), respiratory rate, sleep debt
- **Strain**: Daily strain score, calories, heart rate
- **Workouts**: Activity type, duration, distance, elevation, HR zones
- **Body**: Height, weight, max heart rate
- **Profile**: User information

## Installation

```bash
# Clone the repo
git clone https://github.com/karanpraharaj/whoop-cli.git
cd whoop-cli

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy config template and add your credentials
cp config.example.json config.json
# Edit config.json with your Whoop Developer App credentials
```

## Setup

1. Go to [Whoop Developer Portal](https://developer.whoop.com)
2. Create a new application
3. Set redirect URI to `http://localhost:8080/callback`
4. Copy your Client ID and Client Secret to `config.json`

## Usage

```bash
# Authenticate (opens browser)
./whoop auth

# Get today's summary
./whoop today

# Get recovery data
./whoop recovery
./whoop recovery --detailed

# Get sleep data with full breakdown
./whoop sleep --detailed

# Get strain/cycle data
./whoop strain

# Get workouts with HR zones
./whoop workouts --detailed

# Get body measurements
./whoop body

# Get profile
./whoop profile
```

### Options

| Option | Description |
|--------|-------------|
| `--limit N` | Number of records to fetch |
| `--start YYYY-MM-DD` | Start date filter |
| `--end YYYY-MM-DD` | End date filter |
| `--detailed`, `-d` | Show detailed data |
| `--json` | Output raw JSON |

## Example Output

```
=== Today's Whoop Summary ===

Recovery: 72% (GREEN)
  HRV: 85.2ms | RHR: 52bpm
  SpO2: 96.1% | Skin Temp: 35.2°C

Strain: 12.4
  Calories: 2847 kJ | Avg HR: 68bpm | Max HR: 172bpm

Last Sleep: 7.2 hours
  Efficiency: 94% | Performance: 89%
  Light: 3.1h | Deep: 1.8h | REM: 2.3h
  Respiratory Rate: 14.2 breaths/min

Workouts Today: 1
  - Running: Strain 8.2
```

## API Reference

This CLI uses the [Whoop API v2](https://developer.whoop.com/api/). Available scopes:
- `read:recovery`
- `read:cycles`
- `read:workout`
- `read:sleep`
- `read:profile`
- `read:body_measurement`

## License

MIT
