#Simulator - creates measurement changes over time
import random

def generate_telemetry(scenario="normal"):

    data = {
        "altitude": random.randint(1000, 1500),
        "speed": random.randint(55, 75),
        "battery_temp": random.randint(35, 42),
        "battery": random.randint(70, 90),
        "wind": random.randint(8, 15),
        "motor_temp": random.randint(60, 75),
        "sensor_status": "connected"
    }

    if scenario == "battery_failure":
        data["battery_temp"] = random.randint(56, 65)

    elif scenario == "weather":
        data["wind"] = random.randint(26, 35)

    elif scenario == "motor_failure":
        data["motor_temp"] = random.randint(86, 100)

    elif scenario == "sensor_failure":
        data["sensor_status"] = "disconnected"

    elif scenario == "combined":
        data["battery_temp"] = random.randint(56, 65)
        data["wind"] = random.randint(26, 35)
        data["motor_temp"] = random.randint(86, 100)

    return data
