#Test openrouter  before integrating into dashboard
from ai.openrouter import generate_flight_assessment

telemetry = {
    "altitude": 1200,
    "speed": 65,
    "battery_temp": 61,
    "battery": 75,
    "wind": 12,
    "motor_temp": 70,
    "sensor_status": "connected"
}

alerts = [
    {
        "type": "BATTERY_TEMP_HIGH",
        "severity": "warning",
        "message": "Battery temperature exceeds the demonstration threshold."
    }
]

print("Testing AeroAssist AI / OpenRouter connection...\n")

result = generate_flight_assessment(telemetry, alerts)

print(result)
