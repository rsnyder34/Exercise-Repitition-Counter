PORT = "COM4"
BAUDRATE = 9600
USER_WEIGHT_KG = 65.0

PLANS_FILE = "saved_plans.json"
LOG_FILE = "workout_log.csv"

EXERCISE_PROFILES = {
    "Bicep Curls (Standard)": {"window": 90, "amplitude": 1.5, "type": "Rep", "met": 3.0, "cooldown": 0.7},
    "Lateral Raises (Dumbbells)": {"window": 90, "amplitude": 1.4, "type": "Rep", "met": 3.5, "cooldown": 1.1},
    "Squats (Slow/Heavy)": {"window": 120, "amplitude": 1.2, "type": "Rep", "met": 6.0, "cooldown": 0.9},
    "Kettlebell Swings (Explosive)": {"window": 75, "amplitude": 3.0, "type": "Rep", "met": 8.0, "cooldown": 0.6},
    "Push-ups (Bodyweight)": {"window": 100, "amplitude": 1.2, "type": "Rep", "met": 3.8, "cooldown": 0.8},
    "Walking (Wrist/Arm)": {"window": 60, "amplitude": 0.75, "type": "Step", "met": 3.5, "cooldown": 0.45},
}