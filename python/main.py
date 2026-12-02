import time
import collections
import threading
import queue
import csv
import os
import json
from datetime import datetime
import customtkinter as ctk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from parse import parse_mpu6050

PORT = "COM4" 
BAUDRATE = 9600
USER_WEIGHT_KG = 65.0 

EXERCISE_PROFILES = {
    "Bicep Curls (Standard)": {"window": 90, "amplitude": 1.5, "type": "Rep", "met": 3.0, "cooldown": 0.7},
    "Squats (Slow/Heavy)": {"window": 120, "amplitude": 1.2, "type": "Rep", "met": 6.0, "cooldown": 0.9},
    "Kettlebell Swings (Explosive)": {"window": 75, "amplitude": 3.0, "type": "Rep", "met": 8.0, "cooldown": 0.6},
    "Push-ups (Bodyweight)": {"window": 100, "amplitude": 1.2, "type": "Rep", "met": 3.8, "cooldown": 0.8},
    "Walking (Waist/Pocket)": {"window": 60, "amplitude": 1.2, "type": "Step", "met": 3.5, "cooldown": 0.35},
    "Running (Waist/Pocket)": {"window": 50, "amplitude": 2.5, "type": "Step", "met": 9.8, "cooldown": 0.25}
}

FILE_PATH = "saved_plans.json"

def load_or_create_plans():
    if not os.path.exists(FILE_PATH):
        default_plans = {
            "Grappling Conditioning Circuit": [
                {"exercise": "Kettlebell Swings (Explosive)", "target": 25},
                {"exercise": "Push-ups (Bodyweight)", "target": 25}
            ]
        }
        with open(FILE_PATH, "w") as f:
            json.dump(default_plans, f, indent=4)
        return default_plans
    
    with open(FILE_PATH, "r") as f:
        return json.load(f)

class ArduinoRepCounter(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Arduino Exercise Tracker")
        self.geometry("600x600")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        # Core State Variables
        self.workout_plans = load_or_create_plans()
        self.current_plan_name = list(self.workout_plans.keys())[0] if self.workout_plans else ""
        self.current_step_index = 0
        self.active_exercise = "Bicep Curls (Standard)"
        self.target_reps = 0
        self.tracking_mode = "Freestyle" 
        self.is_paused = False

        self.total_calories = 0.0 
        self.session_rep_count = 0 

        # Initialize CSV Log
        self.log_file = "workout_log.csv"
        if not os.path.exists(self.log_file):
            with open(self.log_file, mode='w', newline='') as f:
                csv.writer(f).writerow(["Timestamp", "Mode/Plan", "Exercise", "Type", "Duration (sec)", "Calories Burned", "Session Total Calories"])

        # Grid Layout Setup 
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Sidebar
        self.sidebar_frame = ctk.CTkFrame(self, width=130, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(3, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Menu", font=("Arial", 16, "bold"))
        self.logo_label.grid(row=0, column=0, padx=10, pady=(20, 20))

        self.tracker_btn = ctk.CTkButton(self.sidebar_frame, text="Live Tracker", 
                                         command=lambda: self.select_frame_by_name("tracker"))
        self.tracker_btn.grid(row=1, column=0, padx=10, pady=5)

        self.builder_btn = ctk.CTkButton(self.sidebar_frame, text="Plan Builder", 
                                         command=lambda: self.select_frame_by_name("builder"))
        self.builder_btn.grid(row=2, column=0, padx=10, pady=5)

        # Main Content
        self.main_container = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        # Page Frames
        self.tab_tracker = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.tab_builder = ctk.CTkFrame(self.main_container, fg_color="transparent")

        self.setup_tracker_tab()
        self.setup_builder_tab()

        # Initialize Default View
        self.select_frame_by_name("tracker")

        # Threading Setup
        self.data_queue = queue.Queue()
        self.profile_update_flag = False  

        # Closing App/Termination
        self.stop_event = threading.Event()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.sensor_thread = threading.Thread(target=self.sensor_loop, daemon=True)
        self.sensor_thread.start()
        self.check_queue()

    def setup_tracker_tab(self):
        self.mode_selector = ctk.CTkSegmentedButton(
            self.tab_tracker, 
            values=["Freestyle", "Workout Plan"], 
            command=self.on_mode_change,
            font=("Arial", 14)
        )
        self.mode_selector.set("Freestyle")
        self.mode_selector.pack(pady=(10, 15))

        self.exercise_menu = ctk.CTkOptionMenu(
            self.tab_tracker, 
            values=list(EXERCISE_PROFILES.keys()),
            command=self.on_freestyle_change,
            font=("Arial", 16),
            width=300
        )
        self.exercise_menu.pack(pady=5)

        self.plan_menu = ctk.CTkOptionMenu(
            self.tab_tracker, 
            values=list(self.workout_plans.keys()) if self.workout_plans else ["No Plans Saved"],
            command=self.on_plan_change,
            font=("Arial", 16),
            width=300
        )

        self.exercise_label = ctk.CTkLabel(self.tab_tracker, text=f"Current: {self.active_exercise}", font=("Arial", 16, "bold"), text_color="#1DB954")
        self.exercise_label.pack(pady=5)

        self.status_label = ctk.CTkLabel(self.tab_tracker, text="Connecting...", font=("Arial", 20))
        self.status_label.pack(pady=5)

        # Graph Setup
        self.fig, self.ax = plt.subplots(figsize=(4, 2.2), facecolor='#242424')
        self.ax.set_facecolor('#242424')
        self.ax.tick_params(colors='gray')
        self.ax.spines['bottom'].set_color('gray')
        self.ax.spines['left'].set_color('gray') 
        self.ax.spines['top'].set_visible(False)
        self.ax.spines['right'].set_visible(False)

        self.max_window = 250
        self.x_data = np.arange(0, self.max_window)
        self.y_data = np.zeros(self.max_window)

        self.line, = self.ax.plot(self.x_data, self.y_data, color='#1DB954', linewidth=2)
        
        self.ax.set_ylim(0, 25) 
        self.ax.set_xlim(0, self.max_window)
        self.ax.set_xticks([]) 

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.tab_tracker)
        self.canvas.get_tk_widget().pack(pady=10)

        self.rep_label = ctk.CTkLabel(self.tab_tracker, text="0", font=("Arial", 60, "bold"), text_color="#1DB954")
        self.rep_label.pack(pady=5)

        self.duration_label = ctk.CTkLabel(self.tab_tracker, text="Last Rep: -- sec", font=("Arial", 16))
        self.duration_label.pack(pady=5)

        self.calorie_label = ctk.CTkLabel(self.tab_tracker, text="Calories: 0.00", font=("Arial", 18, "bold"), text_color="#FF5722")
        self.calorie_label.pack(pady=5)

        # Pause/Resume Button
        self.pause_btn = ctk.CTkButton(self.tab_tracker, text="Pause Tracking", command=self.toggle_pause, width=200, fg_color="#F44336", hover_color="#D32F2F")
        self.pause_btn.pack(pady=15)

    def setup_builder_tab(self):
        self.builder_sequence = []

        title_label = ctk.CTkLabel(self.tab_builder, text="Create New Workout Plan", font=("Arial", 20, "bold"))
        title_label.pack(pady=(20, 10))

        self.plan_name_entry = ctk.CTkEntry(self.tab_builder, placeholder_text="Plan Name", width=300)
        self.plan_name_entry.pack(pady=10)

        self.b_exercise_dropdown = ctk.CTkOptionMenu(self.tab_builder, values=list(EXERCISE_PROFILES.keys()), width=300)
        self.b_exercise_dropdown.pack(pady=10)

        self.b_target_entry = ctk.CTkEntry(self.tab_builder, placeholder_text="Target Reps/Steps", width=300)
        self.b_target_entry.pack(pady=10)

        self.add_btn = ctk.CTkButton(self.tab_builder, text="Add to Sequence", command=self.add_to_sequence, width=300)
        self.add_btn.pack(pady=15)

        self.display_box = ctk.CTkTextbox(self.tab_builder, width=350, height=200)
        self.display_box.pack(pady=10)
        self.display_box.insert("end", "Current Sequence:\n------------------\n")
        self.display_box.configure(state="disabled")

        self.save_btn = ctk.CTkButton(self.tab_builder, text="Save & Refresh Tracker", command=self.save_and_refresh, width=300, fg_color="#1DB954")
        self.save_btn.pack(pady=15)
        
        self.b_status_label = ctk.CTkLabel(self.tab_builder, text="", text_color="gray")
        self.b_status_label.pack(pady=5)

    # Navigation & Control Logic
    def select_frame_by_name(self, name):
        self.tracker_btn.configure(fg_color=("#1DB954") if name == "tracker" else "transparent")
        self.builder_btn.configure(fg_color=("#1DB954") if name == "builder" else "transparent")

        if name == "tracker":
            self.tab_builder.grid_forget()
            self.tab_tracker.grid(row=0, column=0, sticky="nsew")
            self.is_paused = False
            self.profile_update_flag = True 
            self.status_label.configure(text="Resuming...")
            self.pause_btn.configure(text="Pause Tracking", fg_color="#F44336", hover_color="#D32F2F")
        else:
            self.tab_tracker.grid_forget()
            self.tab_builder.grid(row=0, column=0, sticky="nsew")
            self.is_paused = True

    def toggle_pause(self):
        if self.is_paused:
            self.is_paused = False
            self.pause_btn.configure(text="Pause Tracking", fg_color="#F44336", hover_color="#D32F2F")
            self.profile_update_flag = True 
            self.status_label.configure(text="Resuming...")
        else:
            self.is_paused = True
            self.pause_btn.configure(text="Resume Tracking", fg_color="#1DB954", hover_color="#1AA34A")
            self.status_label.configure(text="Paused")

    def on_mode_change(self, mode):
        self.tracking_mode = mode
        self.session_rep_count = 0
        self.profile_update_flag = True
        
        if mode == "Freestyle":
            self.plan_menu.pack_forget()
            self.exercise_menu.pack(pady=5, after=self.mode_selector)
            self.active_exercise = self.exercise_menu.get()
            self.exercise_label.configure(text=f"Current: {self.active_exercise}")
            self.rep_label.configure(text="0")
        else:
            self.exercise_menu.pack_forget()
            self.plan_menu.pack(pady=5, after=self.mode_selector)
            if self.workout_plans:
                self.on_plan_change(self.current_plan_name)

    def on_freestyle_change(self, choice):
        self.active_exercise = choice
        self.session_rep_count = 0 
        self.profile_update_flag = True
        self.exercise_label.configure(text=f"Current: {self.active_exercise}")
        self.rep_label.configure(text="0")

    def on_plan_change(self, choice):
        if not self.workout_plans: return
        self.current_plan_name = choice
        self.current_step_index = 0
        self.active_exercise = self.workout_plans[self.current_plan_name][self.current_step_index]["exercise"]
        self.target_reps = self.workout_plans[self.current_plan_name][self.current_step_index]["target"]
        self.session_rep_count = 0 
        self.profile_update_flag = True  

        self.exercise_label.configure(text=f"Current: {self.active_exercise}")
        self.rep_label.configure(text=f"0 / {self.target_reps}")

    def add_to_sequence(self):
        exercise = self.b_exercise_dropdown.get()
        target_str = self.b_target_entry.get()
        if not target_str.isdigit() or int(target_str) <= 0: return

        self.builder_sequence.append({"exercise": exercise, "target": int(target_str)})
        self.display_box.configure(state="normal")
        self.display_box.insert("end", f"[{len(self.builder_sequence)}] {exercise} - {target_str} Reps/Steps\n")
        self.display_box.configure(state="disabled")
        self.b_target_entry.delete(0, 'end')

    def save_and_refresh(self):
        plan_name = self.plan_name_entry.get().strip()
        if not plan_name or not self.builder_sequence: return

        self.workout_plans[plan_name] = self.builder_sequence
        with open(FILE_PATH, "w") as f:
            json.dump(self.workout_plans, f, indent=4)

        self.plan_menu.configure(values=list(self.workout_plans.keys()))
        if not self.current_plan_name: 
            self.current_plan_name = plan_name
            self.plan_menu.set(plan_name)

        self.b_status_label.configure(text=f"Saved! Ready in Tracker.", text_color="#1DB954")
        self.builder_sequence = []
        self.plan_name_entry.delete(0, 'end')
        self.display_box.configure(state="normal")
        self.display_box.delete("1.0", "end")
        self.display_box.insert("end", "Current Sequence:\n------------------\n")
        self.display_box.configure(state="disabled")


    
    # Handle Termination and Closing
    def on_closing(self):
        self.stop_event.set()
        plt.close(self.fig)            
        self.destroy()  

    def sensor_loop(self):
        window_size = EXERCISE_PROFILES[self.active_exercise]["window"]
        min_amp = EXERCISE_PROFILES[self.active_exercise]["amplitude"]
        history = collections.deque(maxlen=window_size)

        in_rep_motion = False
        rep_start_time = 0.0
        last_rep_time = 0.0  # <-- Fixes UnboundLocalError

        smoothed_mag = 9.8
        alpha = 0.5

        try:
            for data in parse_mpu6050(PORT, BAUDRATE, self.stop_event):
                if self.is_paused:
                    continue

                if self.profile_update_flag:
                    window_size = EXERCISE_PROFILES[self.active_exercise]["window"]
                    min_amp = EXERCISE_PROFILES[self.active_exercise]["amplitude"]
                    history = collections.deque(maxlen=window_size)
                    in_rep_motion = False
                    self.profile_update_flag = False
                    self.data_queue.put({"type": "status", "value": "Re-calibrating..."})
                    self.data_queue.put({"type": "resize_graph", "value": window_size})
                    continue

                # Calculate & smooth 3D magnitude
                x, y, z = data["accel"]["x"], data["accel"]["y"], data["accel"]["z"]
                raw_mag = (x**2 + y**2 + z**2)**0.5
                smoothed_mag = (alpha * raw_mag) + ((1 - alpha) * smoothed_mag)
                history.append(smoothed_mag)

                # Send every frame to the graph
                if len(history) > 5:
                    self.data_queue.put({"type": "graph", "value": list(history)})

                # Only need 20 samples (~0.6 sec) to establish gravity baseline
                if len(history) < 20:
                    self.data_queue.put({"type": "status", "value": f"Calibrating: {len(history)}/20"})
                    continue

                if not in_rep_motion:
                    self.data_queue.put({"type": "status", "value": "Ready"})

                # Median ignores outlier spikes
                baseline = float(np.median(history))
                dynamic_upper = baseline + min_amp
                dynamic_lower = baseline - (min_amp * 0.3)

                if not in_rep_motion and smoothed_mag > dynamic_upper:
                    in_rep_motion = True
                    rep_start_time = time.time()
                    self.data_queue.put({"type": "status", "value": "Active..."})

                elif in_rep_motion and smoothed_mag < dynamic_lower:
                    now = time.time()
                    rep_duration = now - rep_start_time
                    in_rep_motion = False

                    cooldown = EXERCISE_PROFILES[self.active_exercise]["cooldown"]
                    if (now - last_rep_time) < cooldown:
                        self.data_queue.put({"type": "status", "value": "Ready"})
                        continue

                    last_rep_time = now
                    self.session_rep_count += 1

                    move_type = EXERCISE_PROFILES[self.active_exercise]["type"]
                    met_value = EXERCISE_PROFILES[self.active_exercise]["met"]

                    rep_calories = met_value * USER_WEIGHT_KG * (rep_duration / 3600.0)
                    self.total_calories += rep_calories

                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    log_plan_name = "Freestyle" if self.tracking_mode == "Freestyle" else self.current_plan_name
                    with open(self.log_file, mode='a', newline='') as f:
                        csv.writer(f).writerow([timestamp, log_plan_name, self.active_exercise, move_type, round(rep_duration, 2), round(rep_calories, 4), round(self.total_calories, 2)])

                    if self.tracking_mode == "Freestyle":
                        self.data_queue.put({"type": "rep", "value": f"{self.session_rep_count}"})
                    else:
                        self.data_queue.put({"type": "rep", "value": f"{self.session_rep_count} / {self.target_reps}"})

                    self.data_queue.put({"type": "duration", "value": f"Last {move_type}: {rep_duration:.2f} sec"})
                    self.data_queue.put({"type": "calories", "value": f"Calories: {self.total_calories:.2f}"})
                    self.data_queue.put({"type": "status", "value": "Ready!"})

                    if self.tracking_mode == "Workout Plan" and self.session_rep_count >= self.target_reps:
                        self.current_step_index += 1
                        plan_sequence = self.workout_plans[self.current_plan_name]

                        if self.current_step_index < len(plan_sequence):
                            self.active_exercise = plan_sequence[self.current_step_index]["exercise"]
                            self.target_reps = plan_sequence[self.current_step_index]["target"]
                            self.session_rep_count = 0
                            self.profile_update_flag = True

                            self.data_queue.put({"type": "exercise_label", "value": f"Current: {self.active_exercise}"})
                            self.data_queue.put({"type": "rep", "value": f"0 / {self.target_reps}"})
                            self.data_queue.put({"type": "status", "value": "Set Complete! Switching..."})
                        else:
                            self.data_queue.put({"type": "status", "value": "Workout Complete!"})
                            self.data_queue.put({"type": "exercise_label", "value": "Done. Select a new plan."})

        except Exception as e:
            print(f"SENSOR LOOP ERROR: {e}")
            self.data_queue.put({"type": "status", "value": f"Error: {e}"})

    def check_queue(self):
        try:
            latest_graph = None

            while not self.data_queue.empty():
                msg = self.data_queue.get()
                if msg["type"] == "status":
                    self.status_label.configure(text=msg["value"])
                elif msg["type"] == "rep":
                    self.rep_label.configure(text=str(msg["value"]))
                elif msg["type"] == "duration":
                    self.duration_label.configure(text=msg["value"])
                elif msg["type"] == "calories":
                    self.calorie_label.configure(text=msg["value"])
                elif msg["type"] == "exercise_label":
                    self.exercise_label.configure(text=msg["value"])
                elif msg["type"] == "resize_graph":
                    new_window = msg["value"]
                    self.max_window = new_window
                    self.ax.set_xlim(0, new_window)
                    self.x_data = np.arange(0, new_window)
                    self.y_data = np.zeros(new_window)
                    self.line.set_data(self.x_data, self.y_data)
                    latest_graph = None  # Discard stale pre-switch graph data
                    self.canvas.draw_idle()
                elif msg["type"] == "graph":
                    latest_graph = msg["value"]

            # Only draw the most recent graph frame to prevent UI lag
            if latest_graph is not None:
                # Trim if longer than max_window so np.pad never gets a negative value
                trimmed = latest_graph[-self.max_window:]
                pad_len = self.max_window - len(trimmed)
                padded_y = np.pad(trimmed, (pad_len, 0), 'constant', constant_values=0)

                if len(padded_y) == len(self.x_data):
                    self.line.set_ydata(padded_y)
                    self.canvas.draw_idle()
        except Exception as e:
            print(f"GUI update error: {e}")
        finally:
            if not self.stop_event.is_set():
                self.after(50, self.check_queue)


if __name__ == "__main__":
    app = ArduinoRepCounter()
    app.mainloop()