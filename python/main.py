import queue
import threading
import time
import customtkinter as ctk
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from builder_tab import PlanBuilderTab
from config import EXERCISE_PROFILES
from sensor_worker import sensor_loop
from storage import init_log_file, load_or_create_plans


class ArduinoRepCounter(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Arduino Exercise Tracker")
        self.geometry("700x600")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        # Core State
        init_log_file()
        self.workout_plans = load_or_create_plans()
        self.current_plan_name = list(self.workout_plans.keys())[0] if self.workout_plans else ""
        self.current_step_index = 0
        self.active_exercise = "Bicep Curls (Standard)"
        self.target_reps = 0
        self.tracking_mode = "Freestyle"
        self.is_paused = False

        self.total_calories = 0.0
        self.session_rep_count = 0
        self.session_stats = {}
        self.workout_start_time = time.time()

        self.data_queue = queue.Queue()
        self.profile_update_flag = False
        self.stop_event = threading.Event()

        # Grid Layout
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.setup_sidebar()

        self.main_container = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_container.grid(row=0, column=1, sticky="nsew")
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        self.tab_tracker = ctk.CTkFrame(self.main_container, fg_color="transparent")
        self.setup_tracker_tab()

        self.tab_builder = PlanBuilderTab(
            self.main_container,
            self.workout_plans,
            on_plans_changed=self.sync_plan_menu
        )

        self.select_frame_by_name("tracker")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.sensor_thread = threading.Thread(target=sensor_loop, args=(self,), daemon=True)
        self.sensor_thread.start()
        self.check_queue()

    def setup_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_propagate(False)
        self.sidebar_frame.grid_columnconfigure(0, weight=1)
        self.sidebar_frame.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(self.sidebar_frame, text="Menu", font=("Arial", 16, "bold")).grid(row=0, column=0, padx=10, pady=(20, 20))

        self.tracker_btn = ctk.CTkButton(self.sidebar_frame, text="Live Tracker", command=lambda: self.select_frame_by_name("tracker"))
        self.tracker_btn.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        self.builder_btn = ctk.CTkButton(self.sidebar_frame, text="Plan Builder", command=lambda: self.select_frame_by_name("builder"))
        self.builder_btn.grid(row=2, column=0, padx=10, pady=5, sticky="ew")

        # Raw Output Dropdown
        self.show_raw_data = False
        self.raw_toggle_btn = ctk.CTkButton(
            self.sidebar_frame, text="Raw Data ▼", fg_color="transparent",
            border_width=1, command=self.toggle_raw_dropdown
        )
        self.raw_toggle_btn.grid(row=3, column=0, padx=10, pady=(15, 5), sticky="ew")

        self.raw_textbox = ctk.CTkTextbox(self.sidebar_frame, width=200, height=220, font=("Consolas", 11))
        self.raw_textbox.configure(state="disabled")

        # Bottom Controls
        self.pause_btn = ctk.CTkButton(
            self.sidebar_frame, text="Pause Tracking", command=self.toggle_pause,
            fg_color="#F44336", hover_color="#D32F2F"
        )
        self.pause_btn.grid(row=6, column=0, padx=10, pady=(10, 8), sticky="ew")

        self.finish_btn = ctk.CTkButton(
            self.sidebar_frame, text="Finish Workout", command=self.finish_workout,
            fg_color="#1F6AA5", hover_color="#144870"
        )
        self.finish_btn.grid(row=7, column=0, padx=10, pady=(0, 20), sticky="ew")

    def setup_tracker_tab(self):
        self.mode_selector = ctk.CTkSegmentedButton(
            self.tab_tracker, values=["Freestyle", "Workout Plan"],
            command=self.on_mode_change, font=("Arial", 14)
        )
        self.mode_selector.set("Freestyle")
        self.mode_selector.pack(pady=(10, 15))

        self.exercise_menu = ctk.CTkOptionMenu(
            self.tab_tracker, values=list(EXERCISE_PROFILES.keys()),
            command=self.on_freestyle_change, font=("Arial", 16), width=300
        )
        self.exercise_menu.pack(pady=5)

        self.plan_menu = ctk.CTkOptionMenu(
            self.tab_tracker,
            values=list(self.workout_plans.keys()) if self.workout_plans else ["No Plans Saved"],
            command=self.on_plan_change, font=("Arial", 16), width=300
        )

        self.exercise_label = ctk.CTkLabel(
            self.tab_tracker, text=f"Current: {self.active_exercise}",
            font=("Arial", 16, "bold"), text_color="#1DB954"
        )
        self.exercise_label.pack(pady=5)

        self.status_label = ctk.CTkLabel(self.tab_tracker, text="Connecting...", font=("Arial", 20))
        self.status_label.pack(pady=5)

        # Live Graph
        self.fig, self.ax = plt.subplots(figsize=(4, 2.2), facecolor="#242424")
        self.ax.set_facecolor("#242424")
        self.ax.tick_params(colors="gray")
        self.ax.spines["bottom"].set_color("gray")
        self.ax.spines["left"].set_color("gray")
        self.ax.spines["top"].set_visible(False)
        self.ax.spines["right"].set_visible(False)

        self.max_window = 250
        self.x_data = np.arange(0, self.max_window)
        self.y_data = np.zeros(self.max_window)
        self.line, = self.ax.plot(self.x_data, self.y_data, color="#1DB954", linewidth=2)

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

    # --- Navigation & Controls ---
    def select_frame_by_name(self, name):
        self.tracker_btn.configure(fg_color="#1DB954" if name == "tracker" else "transparent")
        self.builder_btn.configure(fg_color="#1DB954" if name == "builder" else "transparent")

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

    def toggle_raw_dropdown(self):
        self.show_raw_data = not self.show_raw_data
        if self.show_raw_data:
            self.raw_toggle_btn.configure(text="Raw Data ▲")
            self.raw_textbox.grid(row=4, column=0, padx=10, pady=5, sticky="nsew")
        else:
            self.raw_toggle_btn.configure(text="Raw Data ▼")
            self.raw_textbox.grid_remove()

    def sync_plan_menu(self):
        names = list(self.workout_plans.keys()) if self.workout_plans else ["No Plans Saved"]
        self.plan_menu.configure(values=names)
        if self.current_plan_name not in self.workout_plans:
            self.current_plan_name = names[0] if self.workout_plans else ""
            self.plan_menu.set(names[0])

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
        if not self.workout_plans or choice not in self.workout_plans:
            return
        self.current_plan_name = choice
        self.current_step_index = 0
        self.active_exercise = self.workout_plans[choice][0]["exercise"]
        self.target_reps = self.workout_plans[choice][0]["target"]
        self.session_rep_count = 0
        self.profile_update_flag = True

        self.exercise_label.configure(text=f"Current: {self.active_exercise}")
        self.rep_label.configure(text=f"0 / {self.target_reps}")

    # --- Workout Summary & Reset ---
    def finish_workout(self):
        if not self.is_paused:
            self.toggle_pause()

        total_elapsed = time.time() - self.workout_start_time
        mins, secs = divmod(int(total_elapsed), 60)

        popup = ctk.CTkToplevel(self)
        popup.title("Workout Summary")
        popup.geometry("420x420")
        popup.attributes("-topmost", True)

        ctk.CTkLabel(popup, text="Workout Complete", font=("Arial", 22, "bold"), text_color="#1DB954").pack(pady=(15, 5))
        ctk.CTkLabel(
            popup,
            text=f"Total Time: {mins}m {secs}s   |   Total Calories: {self.total_calories:.2f} kcal",
            font=("Arial", 14, "bold")
        ).pack(pady=(0, 10))

        summary_box = ctk.CTkTextbox(popup, width=380, height=240, font=("Consolas", 12))
        summary_box.pack(pady=10, padx=15)

        if not self.session_stats:
            summary_box.insert("end", "No reps recorded in this session.\n")
        else:
            for ex, stats in self.session_stats.items():
                summary_box.insert(
                    "end",
                    f"{ex}\n"
                    f"  • Total: {stats['reps']} {stats['type']}s\n"
                    f"  • Active Time: {stats['duration']:.1f} sec\n"
                    f"  • Calories: {stats['calories']:.2f} kcal\n"
                    f"{'-' * 38}\n"
                )
        summary_box.configure(state="disabled")

        ctk.CTkButton(
            popup, text="Start New Workout", fg_color="#1DB954", hover_color="#1AA34A",
            command=lambda: self.reset_workout(popup)
        ).pack(pady=10)

    def reset_workout(self, popup):
        self.session_stats.clear()
        self.total_calories = 0.0
        self.session_rep_count = 0
        self.workout_start_time = time.time()

        if self.tracking_mode == "Workout Plan" and self.workout_plans:
            self.on_plan_change(self.current_plan_name)
        else:
            self.rep_label.configure(text="0")

        self.duration_label.configure(text="Last Rep: -- sec")
        self.calorie_label.configure(text="Calories: 0.00")
        popup.destroy()
        if self.is_paused:
            self.toggle_pause()

    # --- Queue & Shutdown ---
    def check_queue(self):
        try:
            latest_graph = None
            latest_raw = []

            while not self.data_queue.empty():
                msg = self.data_queue.get()
                msg_type = msg["type"]

                if msg_type == "status":
                    self.status_label.configure(text=msg["value"])
                elif msg_type == "rep":
                    self.rep_label.configure(text=str(msg["value"]))
                elif msg_type == "duration":
                    self.duration_label.configure(text=msg["value"])
                elif msg_type == "calories":
                    self.calorie_label.configure(text=msg["value"])
                elif msg_type == "exercise_label":
                    self.exercise_label.configure(text=msg["value"])
                elif msg_type == "resize_graph":
                    new_window = msg["value"]
                    self.max_window = new_window
                    self.ax.set_xlim(0, new_window)
                    self.x_data = np.arange(0, new_window)
                    self.y_data = np.zeros(new_window)
                    self.line.set_data(self.x_data, self.y_data)
                    latest_graph = None
                    self.canvas.draw_idle()
                elif msg_type == "graph":
                    latest_graph = msg["value"]
                elif msg_type == "raw":
                    latest_raw.append(msg["value"])
                elif msg_type == "plan_complete":
                    self.finish_workout()

            if latest_raw and self.show_raw_data:
                self.raw_textbox.configure(state="normal")
                for line in latest_raw[-5:]:
                    self.raw_textbox.insert("end", line + "\n")
                line_count = int(self.raw_textbox.index("end-1c").split(".")[0])
                if line_count > 15:
                    self.raw_textbox.delete("1.0", f"{line_count - 15}.0")
                self.raw_textbox.see("end")
                self.raw_textbox.configure(state="disabled")

            if latest_graph is not None:
                trimmed = latest_graph[-self.max_window:]
                pad_len = self.max_window - len(trimmed)
                padded_y = np.pad(trimmed, (pad_len, 0), "constant", constant_values=0)
                if len(padded_y) == len(self.x_data):
                    self.line.set_ydata(padded_y)
                    self.canvas.draw_idle()
        except Exception as e:
            print(f"GUI update error: {e}")
        finally:
            if not self.stop_event.is_set():
                self.after(50, self.check_queue)

    def on_closing(self):
        self.stop_event.set()
        plt.close(self.fig)
        self.destroy()


if __name__ == "__main__":
    app = ArduinoRepCounter()
    app.mainloop()