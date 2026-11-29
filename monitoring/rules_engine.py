#Monitoring Engine
def evaluate_telemetry(data):
    """
    Evaluate simulated aircraft telemetry against demo thresholds.

    IMPORTANT:
    These thresholds are for this software demo and are not official limits or conditions.
    """

    alerts = []

    # Sensor connectivity
    if data.get("sensor_status") != "connected":
        alerts.append({
            "type": "SENSOR_DISCONNECTED",
            "severity": "critical",
            "parameter": "sensor_status",
            "observed_value": data.get("sensor_status", "missing"),
            "message": "A telemetry sensor is disconnected. Associated measurements may be unavailable or unreliable."
        })

    # Battery temperature
    battery_temp = data.get("battery_temp_c")

    if battery_temp is not None:
        if battery_temp > 60:
            severity = "critical"
            threshold = 60
        elif battery_temp > 55:
            severity = "warning"
            threshold = 55
        else:
            severity = None
            threshold = None

        if severity:
            alerts.append({
                "type": "BATTERY_TEMP_HIGH",
                "severity": severity,
                "parameter": "battery_temp_c",
                "observed_value": battery_temp,
                "threshold": threshold,
                "comparison": ">",
                "unit": "°C",
                "message": "Battery temperature exceeds a demo threshold."
            })

    # Wind speed
    wind = data.get("wind_kt")

    if wind is not None:
        if wind > 30:
            severity = "critical"
            threshold = 30
        elif wind > 25:
            severity = "warning"
            threshold = 25
        else:
            severity = None
            threshold = None

        if severity:
            alerts.append({
                "type": "HIGH_WIND",
                "severity": severity,
                "parameter": "wind_kt",
                "observed_value": wind,
                "threshold": threshold,
                "comparison": ">",
                "unit": "kt",
                "message": "Wind speed exceeds a demo threshold."
            })

    # Motor temperature
    motor_temp = data.get("motor_temp_c")

    if motor_temp is not None:
        if motor_temp > 95:
            severity = "critical"
            threshold = 95
        elif motor_temp > 85:
            severity = "warning"
            threshold = 85
        else:
            severity = None
            threshold = None

        if severity:
            alerts.append({
                "type": "MOTOR_TEMP_HIGH",
                "severity": severity,
                "parameter": "motor_temp_c",
                "observed_value": motor_temp,
                "threshold": threshold,
                "comparison": ">",
                "unit": "°C",
                "message": "Motor temperature exceeds a demo threshold."
            })

    # Propulsion status
    if data.get("motor_status") == "degraded":
        alerts.append({
            "type": "PROPULSION_DEGRADED",
            "severity": "critical",
            "parameter": "motor_status",
            "observed_value": "degraded",
            "expected_value": "normal",
            "message": "The simulator reports degraded propulsion-system status."
        })

    # Battery charge
    battery = data.get("battery_pct")

    if battery is not None:
        if battery < 10:
            severity = "critical"
            threshold = 10
        elif battery < 20:
            severity = "warning"
            threshold = 20
        else:
            severity = None
            threshold = None

        if severity:
            alerts.append({
                "type": "BATTERY_LEVEL_LOW",
                "severity": severity,
                "parameter": "battery_pct",
                "observed_value": battery,
                "threshold": threshold,
                "comparison": "<",
                "unit": "%",
                "message": "Battery charge is below a demo threshold."
            })

    return alerts
