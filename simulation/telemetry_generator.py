
# Simulator - creates gradual measurement changes over time

import random


SCENARIO_DESCRIPTIONS = {
    "normal": (
        "Normal simulated flight conditions with no intentionally "
        "introduced system abnormality."
    ),
    "battery_failure": (
        "Simulated battery thermal abnormality. Battery temperature "
        "gradually increases."
    ),
    "weather": (
        "Simulated deterioration in wind conditions. Wind speed "
        "gradually increases."
    ),
    "motor_failure": (
        "Simulated propulsion-system degradation. Motor temperature "
        "gradually increases."
    ),
    "recovery": (
        "Simulated recovery. Aircraft measurements gradually return "
        "toward normal operating conditions."
    ),
    "sensor_failure": (
        "Simulated telemetry sensor disconnection."
    ),
    "combined": (
        "Multiple simulated abnormalities involving battery "
        "temperature, wind conditions, and propulsion temperature."
    )
}


# Each scenario lasts this many telemetry updates.
SCENARIO_DURATION = 30


# Automatically progressing flight scenario sequence.
FLIGHT_SEQUENCE = [
    "normal",
    "battery_failure",
    "weather",
    "motor_failure",
    "recovery"
]


# Target measurements for each scenario.
SCENARIO_TARGETS = {
    "normal": {
        "battery_temp_c": 40,
        "wind_kt": 12,
        "motor_temp_c": 68,
    },
    "battery_failure": {
        "battery_temp_c": 64,
        "wind_kt": 12,
        "motor_temp_c": 68,
    },
    "weather": {
        "battery_temp_c": 40,
        "wind_kt": 33,
        "motor_temp_c": 68,
    },
    "motor_failure": {
        "battery_temp_c": 40,
        "wind_kt": 12,
        "motor_temp_c": 99,
    },
    "recovery": {
        "battery_temp_c": 40,
        "wind_kt": 12,
        "motor_temp_c": 68,
    }
}


def generate_telemetry(scenario="normal"):
    """
    Generate a single telemetry snapshot.

    Retained for compatibility with existing application code.
    """

    data = {
        "altitude_ft": random.randint(1000, 1500),
        "airspeed_kt": random.randint(55, 75),
        "vertical_speed_fpm": random.randint(-100, 100),

        "wind_kt": random.randint(8, 15),

        "battery_temp_c": random.randint(35, 42),
        "battery_pct": random.randint(70, 90),
        "motor_temp_c": random.randint(60, 75),
        "motor_status": "normal",

        "sensor_status": "connected",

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


def move_toward(current, target, max_step, noise=0.15):
    """
    Gradually move a measurement toward its target.

    Small random fluctuations prevent perfectly linear readings.
    """

    difference = target - current

    change = max(
        -max_step,
        min(max_step, difference)
    )

    return round(
        current + change + random.uniform(-noise, noise),
        2
    )


def initialize_simulation():
    """
    Create the initial state for continuous telemetry.
    """

    telemetry = generate_telemetry("normal")

    return {
        "telemetry": telemetry,
        "scenario_index": 0,
        "scenario_elapsed": 0,
        "total_ticks": 0
    }


def advance_simulation(simulation):
    """
    Advance the simulation by one telemetry update.

    Returns the updated simulation state.
    """

    # Advance scenario timer.
    simulation["scenario_elapsed"] += 1
    simulation["total_ticks"] += 1

    # Move to the next scenario when the current one finishes.
    if simulation["scenario_elapsed"] >= SCENARIO_DURATION:

        simulation["scenario_index"] = (
            simulation["scenario_index"] + 1
        ) % len(FLIGHT_SEQUENCE)

        simulation["scenario_elapsed"] = 0

    # Determine the active scenario.
    scenario = FLIGHT_SEQUENCE[
        simulation["scenario_index"]
    ]

    # Get current telemetry and target measurements.
    data = simulation["telemetry"]
    targets = SCENARIO_TARGETS[scenario]

    # Gradually update aircraft measurements.
    data["battery_temp_c"] = move_toward(
        data["battery_temp_c"],
        targets["battery_temp_c"],
        max_step=0.8
    )

    data["wind_kt"] = move_toward(
        data["wind_kt"],
        targets["wind_kt"],
        max_step=0.7
    )

    data["motor_temp_c"] = move_toward(
        data["motor_temp_c"],
        targets["motor_temp_c"],
        max_step=0.9
    )

    # Simulate gradual battery consumption.
    data["battery_pct"] = max(
        0,
        round(data["battery_pct"] - 0.03, 2)
    )

    # Introduce small flight measurement fluctuations.
    data["altitude_ft"] = max(
        0,
        data["altitude_ft"] + random.randint(-3, 3)
    )

    data["airspeed_kt"] = max(
        0,
        data["airspeed_kt"] + random.randint(-1, 1)
    )

    data["vertical_speed_fpm"] = move_toward(
        data["vertical_speed_fpm"],
        0,
        max_step=15,
        noise=2
    )

    # Update propulsion status after gradual degradation.
    if scenario == "motor_failure" and simulation["scenario_elapsed"] >= 12:
        data["motor_status"] = "degraded"
    else:
        data["motor_status"] = "normal"

    # Keep sensor connectivity normal in this flight sequence.
    data["sensor_status"] = "connected"

    # Update simulation context.
    data["scenario"] = scenario
    data["scenario_description"] = SCENARIO_DESCRIPTIONS[scenario]

    data["flight_phase"] = "cruise"

    simulation["telemetry"] = data

    return simulation
