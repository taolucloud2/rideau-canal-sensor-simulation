# Rideau Canal Sensor Simulation

Python simulator for the Rideau Canal Skateway monitoring system (CST8916 Final Project).

## 1. Overview

This simulator acts as three IoT ice sensors on the Rideau Canal Skateway:

- Dow's Lake
- Fifth Avenue
- NAC

Every 10 seconds, each sensor sends one JSON reading to **Azure IoT Hub**. Each reading includes ice thickness, surface temperature, snow accumulation and external temperature. Values change smoothly around a typical level for each location, like a real sensor.

**Technologies:**

- Python 3.10+
- [azure-iot-device](https://pypi.org/project/azure-iot-device/) (Azure IoT SDK for Python)
- [python-dotenv](https://pypi.org/project/python-dotenv/)

## 2. Prerequisites

- Python 3.10 or later
- An Azure IoT Hub with 3 registered devices:
  - `dows-lake`
  - `fifth-avenue`
  - `nac`
- The **Primary connection string** of each device (IoT Hub → Devices → select a device)

## 3. Installation

```bash
git clone https://github.com/taolucloud2/rideau-canal-sensor-simulation.git
cd rideau-canal-sensor-simulation

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

## 4. Configuration

Copy the example file and add your connection strings:

```bash
cp .env.example .env
```

```
DOWS_LAKE_CONNECTION_STRING=HostName=<your-hub>.azure-devices.net;DeviceId=dows-lake;SharedAccessKey=<key>
FIFTH_AVENUE_CONNECTION_STRING=HostName=<your-hub>.azure-devices.net;DeviceId=fifth-avenue;SharedAccessKey=<key>
NAC_CONNECTION_STRING=HostName=<your-hub>.azure-devices.net;DeviceId=nac;SharedAccessKey=<key>
```

## 5. Usage

```bash
python sensor_simulator.py
```

Expected output:

```
[dows-lake] connected to IoT Hub
[fifth-avenue] connected to IoT Hub
[nac] connected to IoT Hub
Sending data every 10 seconds. Press Ctrl+C to stop.

[dows-lake] sent: {'location': 'dows-lake', 'timestamp': '2026-12-05T21:13:19.744509+00:00', 'iceThickness': 33.2, ...}
[fifth-avenue] sent: {...}
[nac] sent: {...}
------------------------------------------------------------
```

Press **Ctrl+C** to stop. All devices disconnect cleanly.

**Notes:**

- Run for at least 30 minutes to generate enough data for the dashboard charts.
- 3 devices send about 1,080 messages per hour. The Free IoT Hub tier allows 8,000 messages per day, which is about 7 hours of continuous running.

## 6. Code Structure

```
rideau-canal-sensor-simulation/
├── sensor_simulator.py   # Main simulation script
├── requirements.txt      # Python dependencies
├── .env.example          # Example environment variables
└── .gitignore            # Excludes .env and venv/
```

### Main Components

| Component        | Description                                                             |
| ---------------- | ----------------------------------------------------------------------- |
| `SENSOR_CONFIG`  | One entry per location: device name, `.env` variable and typical values |
| `LIMITS`         | Realistic min/max and maximum random change for each metric             |
| `SkatewaySensor` | Class representing one device connected to IoT Hub                      |

### Key Functions

| Function           | Description                                                                                       |
| ------------------ | ------------------------------------------------------------------------------------------------- |
| `next_value(key)`  | Adds a small random change plus a pull back toward the typical value, then keeps it within limits |
| `next_reading()`   | Builds one complete reading with a UTC timestamp                                                  |
| `send()`           | Converts the reading to JSON and sends it to IoT Hub (`application/json`, `utf-8`)                |
| `create_sensors()` | Reads connection strings from `.env` and creates the 3 sensors                                    |
| `main()`           | Connects all sensors, sends readings in a loop, disconnects on Ctrl+C                             |

**Why the pull toward a typical value?** A pure random walk slowly drifts until it gets stuck at the min or max. The pull keeps each location near its normal level, so the charts look realistic and each location shows a different safety status.

## 7. Sensor Data Format

### JSON Schema

| Field                 | Type   | Unit           | Description                          |
| --------------------- | ------ | -------------- | ------------------------------------ |
| `location`            | string | –              | `dows-lake`, `fifth-avenue` or `nac` |
| `timestamp`           | string | ISO 8601 (UTC) | Time the reading was taken           |
| `iceThickness`        | number | cm             | Ice thickness (20–40)                |
| `surfaceTemperature`  | number | °C             | Ice surface temperature (-12 to 2)   |
| `snowAccumulation`    | number | cm             | Snow on the ice (0–20)               |
| `externalTemperature` | number | °C             | Air temperature (-25 to 5)           |

### Example Output

```json
{
  "location": "dows-lake",
  "timestamp": "2026-12-05T21:13:19.744509+00:00",
  "iceThickness": 33.2,
  "surfaceTemperature": -5.1,
  "snowAccumulation": 2.1,
  "externalTemperature": -9.5
}
```

### Typical Values per Location

| Location     | Ice (cm) | Surface (°C) | Snow (cm) | Air (°C) | Expected Status  |
| ------------ | -------- | ------------ | --------- | -------- | ---------------- |
| Dow's Lake   | 33       | -5.0         | 3         | -10      | Safe             |
| Fifth Avenue | 28       | -1.5         | 6         | -6       | Caution / Unsafe |
| NAC          | 24.5     | 0.5          | 9         | -2       | Unsafe           |

## 8. Troubleshooting

**Problem: Values drift away from normal levels**

In my first version, each new value was the old value plus a random change. After running for a while, the values slowly drifted away from normal levels and got stuck at the limits. For example, snow stayed at 20 cm and air temperature stayed at 5 °C, which is not realistic.

**Fix: Pull values back toward a typical level**

I added a "pull" in `next_value()`:

```python
pull = (self.typical[key] - current) * PULL_STRENGTH
new_value = current + pull + random change
```

The further a value moves from its typical level, the stronger the pull back. Now the values move around their typical levels like a real sensor and do not get stuck at the limits. You can change `PULL_STRENGTH` (default `0.05`) to make the pull stronger or weaker.
