def evaluate_telemetry(data):
    """
    Evaluate simulated aircraft telemetry against demonstration thresholds.

    IMPORTANT:
    These thresholds are for this software demo and are not official limits or conditions.
    """

    alerts = []

    # Sensor connectivity
    if data.get("sensor_status") != "connected":
        alerts.append({
            "type": "SENSOR_DISCONNECTED",
            "severity": "critical",
            "message": "A telemetry sensor is disconnected. Its measurements may be unavailable or unreliable."
        })

    # Battery temperature
    if data["battery_temp"] > 60:
        alerts.append({
            "type": "BATTERY_TEMP_HIGH",
            "severity": "critical",
            "message": "Battery temperature exceeds the critical demo threshold."
        })
    elif data["battery_temp"] > 55:
        alerts.append({
            "type": "BATTERY_TEMP_HIGH",
            "severity": "warning",
            "message": "Battery temperature exceeds the warning demo threshold."
        })

    # Wind speed
    if data["wind"] > 30:
        alerts.append({
            "type": "HIGH_WIND",
            "severity": "critical",
            "message": "Wind speed exceeds the critical demo threshold."
        })
    elif data["wind"] > 25:
        alerts.append({
            "type": "HIGH_WIND",
            "severity": "warning",
            "message": "Wind speed exceeds the warning demo threshold."
        })

    # Motor temperature
    if data["motor_temp"] > 95:
        alerts.append({
            "type": "MOTOR_TEMP_HIGH",
            "severity": "critical",
            "message": "Motor temperature exceeds the critical demo threshold."
        })
    elif data["motor_temp"] > 85:
        alerts.append({
            "type": "MOTOR_TEMP_HIGH",
            "severity": "warning",
            "message": "Motor temperature exceeds the warning demo threshold."
        })

    # Battery charge
    if data["battery"] < 10:
        alerts.append({
            "type": "BATTERY_LEVEL_LOW",
            "severity": "critical",
            "message": "Battery charge is below the critical demo threshold."
        })
    elif data["battery"] < 20:
        alerts.append({
            "type": "BATTERY_LEVEL_LOW",
            "severity": "warning",
            "message": "Battery charge is below the warning demo threshold."
        })

    return alerts
