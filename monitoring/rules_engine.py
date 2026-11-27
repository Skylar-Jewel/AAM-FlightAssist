def evaluate_telemetry(data):

    alerts = []

    if data["battery_temp"] > 55:
        alerts.append({
            "type": "BATTERY_TEMP_HIGH",
            "severity": "warning",
            "message": "Battery temperature exceeds threshold."
        })

    if data["wind"] > 25:
        alerts.append({
            "type": "HIGH_WIND",
            "severity": "warning",
            "message": "Wind speed exceeds threshold."
        })

    if data["motor_temp"] > 85:
        alerts.append({
            "type": "MOTOR_TEMP_HIGH",
            "severity": "warning",
            "message": "Motor temperature exceeds threshold."
        })

    return alerts
