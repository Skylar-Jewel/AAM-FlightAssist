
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


# Each scenario lasts this many (45) telemetry updates.
SCENARIO_DURATION = 20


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
    },
      "sensor_failure": {
        "battery_temp_c": 40,
        "wind_kt": 12,
        "motor_temp_c": 68,
    },

    "combined": {
        "battery_temp_c": 66,
        "wind_kt": 35,
        "motor_temp_c": 100,
    }
}

#Max measurement changes per telemtry update - the larger the value, the sooner the abnormal conditions appear
SCENARIO_STEP_SIZES = {
    "battery_temp_c": 2.2,
    "wind_kt": 2.8,
    "motor_temp_c": 2.2
}


VALID_SCENARIOS = list(SCENARIO_TARGETS.keys())

def generate_telemetry(scenario="normal"):
    """
    Generate a single telemetry snapshot.

    Retained for compatibility with existing application code and for immediate scenario testing.
    """

    if scenario not in VALID_SCENARIOS:
        scenario = "normal"

    data = {
        "altitude_ft": random.randint(1000, 1500),
        "airspeed_kt": random.randint(55, 75),
        "vertical_speed_fpm": 0,

        "wind_kt": random.randint(8, 15),

        "battery_temp_c": random.randint(35, 42),
        "battery_pct": random.randint(70, 90),
        
        "motor_temp_c": random.randint(60, 75),
        "motor_status": "normal",

        "sensor_status": "connected",

        "flight_phase": "cruise",
        "scenario": scenario,
        "scenario_description": SCENARIO_DESCRIPTIONS[scenario]
    }

#immedaite abnormality generator for individual scentarios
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

#Gradual measurement change
def move_toward(current, target, max_step, noise=0.15):
    """
    Gradually move a measurement toward its target.

    Small random fluctuations prevent perfectly linear readings.
    """

    difference = target - current
#Approach target directly is within one step
    if abs(difference) <= max_step:

        next_value = target + random.uniform(-noise, noise)

    else:

        change = max(
            -max_step,
            min(max_step, difference)
        )

        next_value = current + change + random.uniform(
            -noise,
            noise
        )

    return round(next_value, 2)


#Simulation initialization----------------------------------
def initialize_simulation(mode="autonomous", selected_scenario="normal"):
    """
    Create the initial state for continuous telemetry.

    Modes:
        autonomous: Automatically progress through FLIGHT_SEQUENCE.
        manual: Remains in the selected scenario until changes.
    """
    if mode not in ("autonomous", "manual"):
        mode = "autonomous"

    if selected_scenario not in VALID_SCENARIOS:
        selected_scenario = "normal"

    telemetry = generate_telemetry("normal")

    return {
        "telemetry": telemetry,

        "mode": mode,
        "selected_scenario": selected_scenario,

        "scenario_index": 0,
        "scenario_elapsed": 0,
        "scenario_duration": SCENARIO_DURATION,

        "total_ticks": 0,

        "previous_scenario": "normal",
        "scenario_changed": False
    }

#Configure simulation -------------------------
def configure_simulation(
    simulation,
    mode="autonomous",
    selected_scenario="normal"
):
    """
    Change between autonomous and manually selected scenarios.

    Existing telemetry is preserved so measurements transition
    gradually instead of abruptly resetting.
    """

    if mode not in ("autonomous", "manual"):
        mode = "autonomous"

    if selected_scenario not in VALID_SCENARIOS:
        selected_scenario = "normal"

    simulation["mode"] = mode
    simulation["selected_scenario"] = selected_scenario

    simulation["scenario_elapsed"] = 0

    if mode == "autonomous":
        simulation["scenario_index"] = 0
        scenario = FLIGHT_SEQUENCE[0]

    else:
        scenario = selected_scenario

    simulation["previous_scenario"] = (
        simulation["telemetry"].get("scenario", "normal")
    )

    simulation["telemetry"]["scenario"] = scenario
    simulation["telemetry"]["scenario_description"] = (
        SCENARIO_DESCRIPTIONS[scenario]
    )

    simulation["scenario_changed"] = True

    return simulation

#Determine what scenario is active
def get_active_scenario(simulation):
    """
    Determine which scenario should currently control telemetry.
    """

    if simulation["mode"] == "manual":
        return simulation["selected_scenario"]

    return FLIGHT_SEQUENCE[simulation["scenario_index"]]


#advance continuous simulation
def advance_simulation(simulation):
    """
    Advance the simulation by one telemetry update.

    Measurements gradually move toward the active scenario targets.

    Returns the updated simulation state.
    """

    # Advance scenario timer.
    simulation["scenario_changed"] = False
    simulation["total_ticks"] += 1

    # Move to the next scenario when the current one finishes - for autonomous progression
    if simulation["mode"] == "autonomous":

        if simulation["scenario_elapsed"] >= simulation["scenario_duration"]:

            previous_scenario = get_active_scenario(simulation)

            simulation["scenario_index"] = (
                simulation["scenario_index"] + 1
            ) % len(FLIGHT_SEQUENCE)

            simulation["scenario_elapsed"] = 0

            next_scenario = get_active_scenario(simulation)

            simulation["previous_scenario"] = previous_scenario
            simulation["scenario_changed"] = (
                previous_scenario != next_scenario
            )
    simulation["scenario_elapsed"] += 1
    #Active scenarion----------------
    scenario = get_active_scenario(simulation)

    data = simulation["telemetry"]

    targets = SCENARIO_TARGETS[scenario]

    # Gradually update aircraft measurements.
    data["battery_temp_c"] = move_toward(
        data["battery_temp_c"],
        targets["battery_temp_c"],
        SCENARIO_STEP_SIZES["battery_temp_c"],
        noise=0.2
    )

    data["wind_kt"] = move_toward(
        data["wind_kt"],
        targets["wind_kt"],
        SCENARIO_STEP_SIZES["wind_kt"],
        noise=0.3
    )

    data["motor_temp_c"] = move_toward(
        data["motor_temp_c"],
        targets["motor_temp_c"],
        SCENARIO_STEP_SIZES["motor_temp_c"],
        noise=0.2
    )

    # Simulate gradual battery consumption.
    data["battery_pct"] = max(
        0,
        round(data["battery_pct"] - 0.03, 2)
    )

    # Introduce small flight measurement fluctuations.
    previous_altitude = data["altitude_ft"]

    data["altitude_ft"] = max(
        0,
        data["altitude_ft"] + random.uniform(-0.2, 0.2)
    )

    # Calculate vertical speed from altitude change.
    # Each simulation tick represents approximately 0.25 seconds.
    data["vertical_speed_fpm"] = (
        data["altitude_ft"] - previous_altitude
    ) * 240

    data["airspeed_kt"] = max(
        0,
        data["airspeed_kt"] + random.randint(-1, 1)
    )



    # Update propulsion status after gradual degradation
    if scenario in ("motor_failure", "combined"):

        #Introduce degradation early
        if simulation["scenario_elapsed"] >= 3:
            data["motor_status"] = "degraded"

    elif data["motor_temp_c"] < 85:

        #Restore normal status after recovery
        data["motor_status"] = "normal"

    #Keep sensor connectivity normal in this flight sequence
    if scenario == "sensor_failure":

        # Simulate loss of sensor connectivity.
        if simulation["scenario_elapsed"] >= 2:
            data["sensor_status"] = "disconnected"

    else:
        data["sensor_status"] = "connected"


    # Update simulation context.
    data["scenario"] = scenario
    data["scenario_description"] = SCENARIO_DESCRIPTIONS[scenario]

    data["flight_phase"] = "cruise"

    simulation["telemetry"] = data

    return simulation
