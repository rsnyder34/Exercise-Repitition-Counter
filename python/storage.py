import csv
import json
import os
from datetime import datetime
from config import PLANS_FILE, LOG_FILE


def load_or_create_plans():
    if not os.path.exists(PLANS_FILE):
        default_plans = {
            "Grappling Conditioning Circuit": [
                {"exercise": "Kettlebell Swings (Explosive)", "target": 25},
                {"exercise": "Push-ups (Bodyweight)", "target": 25},
            ]
        }
        save_plans(default_plans)
        return default_plans

    with open(PLANS_FILE, "r") as f:
        return json.load(f)


def save_plans(plans):
    with open(PLANS_FILE, "w") as f:
        json.dump(plans, f, indent=4)


def init_log_file():
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, mode="w", newline="") as f:
            csv.writer(f).writerow([
                "Timestamp", "Mode/Plan", "Exercise", "Type",
                "Duration (sec)", "Calories Burned", "Session Total Calories"
            ])


def log_rep(plan_name, exercise, move_type, duration, rep_calories, total_calories):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, mode="a", newline="") as f:
        csv.writer(f).writerow([
            timestamp, plan_name, exercise, move_type,
            round(duration, 2), round(rep_calories, 4), round(total_calories, 2)
        ])