#Simulator - creates measurement changes over time

import random


SCENARIO_DESCRIPTIONS = {
    "normal": (
        "Normal simulated flight conditions with no intentionally "
        "introduced system abnormality."
    ),
    "battery_failure": (
        "Simulated battery thermal abnormality. Battery temperature "
        "is intentionally elevated to demonstrate thermal monitoring."
    ),
    "weather": (
        "Simulated deterioration in wind conditions. Wind speed "
        "is intentionally elevated."
    ),
    "motor_failure": (
        "Simulated propulsion-system degradation. The motor status "
        "is marked degraded and motor temperature is elevated."
    ),
    "sensor_failure": (
        "Simulated telemetry sensor disconnection. Sensor data "
        "availability and reliability are affected."
    ),
    "combined": (
        "Multiple simulated abnormalities involving battery "
        "temperature, wind conditions, and propulsion temperature."
    )
}


def generate_telemetry(scenario="normal"):

    data = {
        # Flight measurements
        "altitude_ft": random.randint(1000, 1500),
        "airspeed_kt": random.randint(55, 75),
        "vertical_speed_fpm": random.randint(-100, 100),

        # Environmental measurements
        "wind_kt": random.randint(8, 15),

        # Electrical and propulsion measurements
        "battery_temp_c": random.randint(35, 42),
        "battery_pct": random.randint(70, 90),
        "motor_temp_c": random.randint(60, 75),
        "motor_status": "normal",

        # Sensor information
        "sensor_status": "connected",

        # Simulation context
        "flight_phase": "cruise",
        "scenario": scenario,
        "scenario_description": SCENARIO_DESCRIPTIONS.get(
            scenario,
            "Unknown simulated scenario."
        )
    }

    if scenario == "battery_failure":
        data["battery_temp_c"] = random.randint(56, 65)

    elif scenario == "weather":
        data["wind_kt"] = random.randint(26, 35)

    elif scenario == "motor_failure":
        data["motor_temp_c"] = random.randint(86, 100)
        data["motor_status"] = "degraded"

    elif scenario == "sensor_failure":
        data["sensor_status"] = "disconnected"

    elif scenario == "combined":
        data["battery_temp_c"] = random.randint(56, 65)
        data["wind_kt"] = random.randint(26, 35)
        data["motor_temp_c"] = random.randint(86, 100)
        data["motor_status"] = "degraded"

    return data
