import collections
import time
import numpy as np
from config import PORT, BAUDRATE, USER_WEIGHT_KG, EXERCISE_PROFILES
from parse import parse_mpu6050
from storage import log_rep


def sensor_loop(app):
    window_size = EXERCISE_PROFILES[app.active_exercise]["window"]
    min_amp = EXERCISE_PROFILES[app.active_exercise]["amplitude"]
    history = collections.deque(maxlen=window_size)

    in_rep_motion = False
    rep_start_time = 0.0
    last_rep_time = 0.0

    smoothed_mag = 9.8
    alpha = 0.5

    try:
        for data in parse_mpu6050(PORT, BAUDRATE, app.stop_event):
            if app.is_paused:
                continue

            if app.profile_update_flag:
                window_size = EXERCISE_PROFILES[app.active_exercise]["window"]
                min_amp = EXERCISE_PROFILES[app.active_exercise]["amplitude"]
                history = collections.deque(maxlen=window_size)
                in_rep_motion = False
                app.profile_update_flag = False
                app.data_queue.put({"type": "status", "value": "Re-calibrating..."})
                app.data_queue.put({"type": "resize_graph", "value": window_size})
                continue

            x, y, z = data["accel"]["x"], data["accel"]["y"], data["accel"]["z"]
            if app.show_raw_data:
                app.data_queue.put({
                    "type": "raw",
                    "value": f"X:{x:5.2f} Y:{y:5.2f} Z:{z:5.2f}"
                })

            raw_mag = (x**2 + y**2 + z**2) ** 0.5
            smoothed_mag = (alpha * raw_mag) + ((1 - alpha) * smoothed_mag)
            history.append(smoothed_mag)

            if len(history) > 5:
                app.data_queue.put({"type": "graph", "value": list(history)})

            if len(history) < 20:
                app.data_queue.put({"type": "status", "value": f"Calibrating: {len(history)}/20"})
                continue

            if not in_rep_motion:
                app.data_queue.put({"type": "status", "value": "Ready"})

            baseline = float(np.median(history))
            dynamic_upper = baseline + min_amp
            dynamic_lower = baseline - (min_amp * 0.3)

            if not in_rep_motion and smoothed_mag > dynamic_upper:
                in_rep_motion = True
                rep_start_time = time.time()
                app.data_queue.put({"type": "status", "value": "Active..."})

            elif in_rep_motion and smoothed_mag < dynamic_lower:
                now = time.time()
                rep_duration = now - rep_start_time
                in_rep_motion = False

                profile = EXERCISE_PROFILES[app.active_exercise]
                if (now - last_rep_time) < profile["cooldown"]:
                    app.data_queue.put({"type": "status", "value": "Ready"})
                    continue

                last_rep_time = now
                app.session_rep_count += 1

                move_type = profile["type"]
                rep_calories = profile["met"] * USER_WEIGHT_KG * (rep_duration / 3600.0)
                app.total_calories += rep_calories

                if app.active_exercise not in app.session_stats:
                    app.session_stats[app.active_exercise] = {
                        "reps": 0, "duration": 0.0, "calories": 0.0, "type": move_type
                    }
                app.session_stats[app.active_exercise]["reps"] += 1
                app.session_stats[app.active_exercise]["duration"] += rep_duration
                app.session_stats[app.active_exercise]["calories"] += rep_calories

                log_plan_name = "Freestyle" if app.tracking_mode == "Freestyle" else app.current_plan_name
                log_rep(log_plan_name, app.active_exercise, move_type, rep_duration, rep_calories, app.total_calories)

                rep_text = (
                    f"{app.session_rep_count}"
                    if app.tracking_mode == "Freestyle"
                    else f"{app.session_rep_count} / {app.target_reps}"
                )
                app.data_queue.put({"type": "rep", "value": rep_text})
                app.data_queue.put({"type": "duration", "value": f"Last {move_type}: {rep_duration:.2f} sec"})
                app.data_queue.put({"type": "calories", "value": f"Calories: {app.total_calories:.2f}"})
                app.data_queue.put({"type": "status", "value": "Ready!"})

                if app.tracking_mode == "Workout Plan" and app.session_rep_count >= app.target_reps:
                    app.current_step_index += 1
                    plan_sequence = app.workout_plans[app.current_plan_name]

                    if app.current_step_index < len(plan_sequence):
                        app.active_exercise = plan_sequence[app.current_step_index]["exercise"]
                        app.target_reps = plan_sequence[app.current_step_index]["target"]
                        app.session_rep_count = 0
                        app.profile_update_flag = True

                        app.data_queue.put({"type": "exercise_label", "value": f"Current: {app.active_exercise}"})
                        app.data_queue.put({"type": "rep", "value": f"0 / {app.target_reps}"})
                        app.data_queue.put({"type": "status", "value": "Set Complete! Switching..."})
                    else:
                        app.data_queue.put({"type": "status", "value": "Workout Complete!"})
                        app.data_queue.put({"type": "exercise_label", "value": "Done. Select a new plan."})
                        app.data_queue.put({"type": "plan_complete"})

    except Exception as e:
        print(f"SENSOR LOOP ERROR: {e}")
        app.data_queue.put({"type": "status", "value": f"Error: {e}"})