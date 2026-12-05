"""
Rideau Canal Skateway - IoT Sensor Simulator
CST8916 Final Project

Simulates three IoT sensors (Dow's Lake, Fifth Avenue, NAC) on the
Rideau Canal Skateway. Every 10 seconds each sensor sends one JSON
reading to Azure IoT Hub using its own device connection string.
"""

import os
import json
import time
import random
from datetime import datetime, timezone

from dotenv import load_dotenv
from azure.iot.device import IoTHubDeviceClient, Message

# Load connection strings from the .env file
load_dotenv()

# How often each sensor sends a reading (seconds)
SEND_INTERVAL_SECONDS = 10

# How strongly each value is pulled back toward its typical level.
# Without this, random changes slowly drift to the min/max limits.
PULL_STRENGTH = 0.05

# One entry per location. "typical" is the normal level each value
# moves around. The levels differ on purpose so the dashboard shows
# Safe (Dow's Lake), Caution (Fifth Avenue) and Unsafe (NAC).
SENSOR_CONFIG = [
    {
        "location": "dows-lake",
        "env_var": "DOWS_LAKE_CONNECTION_STRING",
        "typical": {"ice": 33.0, "surface": -5.0, "snow": 3.0, "external": -10.0},
    },
    {
        "location": "fifth-avenue",
        "env_var": "FIFTH_AVENUE_CONNECTION_STRING",
        "typical": {"ice": 28.0, "surface": -1.5, "snow": 6.0, "external": -6.0},
    },
    {
        "location": "nac",
        "env_var": "NAC_CONNECTION_STRING",
        "typical": {"ice": 24.5, "surface": 0.5, "snow": 9.0, "external": -2.0},
    },
]

# Realistic limits and maximum random change per reading
LIMITS = {
    "ice": (20.0, 40.0, 0.6),
    "surface": (-12.0, 2.0, 0.5),
    "snow": (0.0, 20.0, 0.5),
    "external": (-25.0, 5.0, 0.8),
}


def clamp(value, low, high):
    """Keep a value inside a realistic range."""
    return max(low, min(high, value))


class SkatewaySensor:
    """One simulated sensor device connected to IoT Hub."""

    def __init__(self, location, connection_string, typical):
        self.location = location
        self.client = IoTHubDeviceClient.create_from_connection_string(connection_string)
        self.typical = typical
        # Current state starts at the typical levels
        self.state = dict(typical)

    def connect(self):
        self.client.connect()
        print(f"[{self.location}] connected to IoT Hub")

    def next_value(self, key):
        """Move one value: a small random change plus a pull back toward its typical level."""
        low, high, step = LIMITS[key]
        current = self.state[key]
        pull = (self.typical[key] - current) * PULL_STRENGTH
        new_value = clamp(current + pull + random.uniform(-step, step), low, high)
        self.state[key] = new_value
        return round(new_value, 1)

    def next_reading(self):
        """Generate the next reading as a dictionary."""
        return {
            "location": self.location,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "iceThickness": self.next_value("ice"),
            "surfaceTemperature": self.next_value("surface"),
            "snowAccumulation": self.next_value("snow"),
            "externalTemperature": self.next_value("external"),
        }

    def send(self):
        """Build a reading and send it to IoT Hub as JSON."""
        reading = self.next_reading()
        message = Message(json.dumps(reading))
        # These two settings let Stream Analytics parse the body as JSON
        message.content_type = "application/json"
        message.content_encoding = "utf-8"
        self.client.send_message(message)
        print(f"[{self.location}] sent: {reading}")

    def disconnect(self):
        self.client.shutdown()


def create_sensors():
    """Create one sensor per location, reading its connection string from .env."""
    sensors = []
    for config in SENSOR_CONFIG:
        conn_str = os.getenv(config["env_var"])
        if not conn_str:
            raise SystemExit(f"Missing {config['env_var']} in .env file")
        sensors.append(SkatewaySensor(config["location"], conn_str, config["typical"]))
    return sensors


def main():
    sensors = create_sensors()
    for sensor in sensors:
        sensor.connect()

    print(f"Sending data every {SEND_INTERVAL_SECONDS} seconds. Press Ctrl+C to stop.\n")
    try:
        while True:
            for sensor in sensors:
                sensor.send()
            print("-" * 60)
            time.sleep(SEND_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("\nStopping simulator...")
    finally:
        for sensor in sensors:
            sensor.disconnect()
        print("All sensors disconnected.")


if __name__ == "__main__":
    main()
