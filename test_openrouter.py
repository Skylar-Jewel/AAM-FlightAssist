
from simulation.telemetry_generator import generate_telemetry
from monitoring.rules_engine import evaluate_telemetry
from ai.openrouter import generate_flight_assessment


#Test scenario
scenario = "motor_failure"

#Generate simulated telemetry
telemetry = generate_telemetry(scenario)

#Evaluate monitoring rules
alerts = evaluate_telemetry(telemetry)

print("=" * 60)
print("AAM FlightAssist AI - CONTEXT-AWARE ASSESSMENT")
print("=" * 60)

print("\nScenario:", telemetry["scenario"])
print("Description:", telemetry["scenario_description"])
print("Flight phase:", telemetry["flight_phase"])

print("\nGenerated telemetry:")
for key, value in telemetry.items():
    print(f"{key}: {value}")

print("\nMonitoring alerts:")
for alert in alerts:
    print(alert)

print("\nRequesting AI assessment...\n")

assessment = generate_flight_assessment(
    telemetry,
    alerts
)

print("\n" + "=" * 60)
print("AI-GENERATED ASSESSMENT")
print("=" * 60)

print(assessment)
