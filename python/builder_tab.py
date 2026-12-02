import customtkinter as ctk
from config import EXERCISE_PROFILES
from storage import save_plans


class PlanBuilderTab(ctk.CTkFrame):
    def __init__(self, master, workout_plans, on_plans_changed):
        super().__init__(master, fg_color="transparent")
        self.workout_plans = workout_plans
        self.on_plans_changed = on_plans_changed
        self.builder_sequence = []

        # --- Manage Existing Plans ---
        ctk.CTkLabel(self, text="Manage Saved Plans", font=("Arial", 15, "bold")).pack(pady=(12, 4))

        manage_frame = ctk.CTkFrame(self, fg_color="transparent")
        manage_frame.pack(pady=4)

        plan_names = list(self.workout_plans.keys()) if self.workout_plans else ["No Plans Saved"]
        self.saved_dropdown = ctk.CTkOptionMenu(manage_frame, values=plan_names, width=180)
        self.saved_dropdown.grid(row=0, column=0, padx=4)

        ctk.CTkButton(manage_frame, text="Edit", width=60, command=self.load_plan_for_edit).grid(row=0, column=1, padx=4)
        ctk.CTkButton(
            manage_frame, text="Delete", width=60,
            fg_color="#F44336", hover_color="#D32F2F",
            command=self.delete_saved_plan
        ).grid(row=0, column=2, padx=4)

        # --- Create / Edit Plan ---
        ctk.CTkLabel(self, text="Create / Edit Workout Plan", font=("Arial", 18, "bold")).pack(pady=(12, 6))

        self.plan_name_entry = ctk.CTkEntry(self, placeholder_text="Plan Name", width=320)
        self.plan_name_entry.pack(pady=6)

        self.exercise_dropdown = ctk.CTkOptionMenu(self, values=list(EXERCISE_PROFILES.keys()), width=320)
        self.exercise_dropdown.pack(pady=6)

        self.target_entry = ctk.CTkEntry(self, placeholder_text="Target Reps/Steps", width=320)
        self.target_entry.pack(pady=6)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=8)

        ctk.CTkButton(btn_frame, text="Add to Sequence", command=self.add_to_sequence, width=180).grid(row=0, column=0, padx=5)
        ctk.CTkButton(
            btn_frame, text="Remove Last", command=self.remove_last_step,
            width=130, fg_color="#555555", hover_color="#3D3D3D"
        ).grid(row=0, column=1, padx=5)

        self.display_box = ctk.CTkTextbox(self, width=350, height=160)
        self.display_box.pack(pady=8)
        self.refresh_display()

        ctk.CTkButton(
            self, text="Save & Refresh Tracker", command=self.save_and_refresh,
            width=320, fg_color="#1DB954"
        ).pack(pady=10)

        self.status_label = ctk.CTkLabel(self, text="", text_color="gray")
        self.status_label.pack(pady=4)

    def refresh_display(self):
        self.display_box.configure(state="normal")
        self.display_box.delete("1.0", "end")
        self.display_box.insert("end", "Current Sequence:\n------------------\n")
        for i, step in enumerate(self.builder_sequence, start=1):
            self.display_box.insert("end", f"[{i}] {step['exercise']} - {step['target']} Reps/Steps\n")
        self.display_box.configure(state="disabled")

    def refresh_dropdown(self):
        names = list(self.workout_plans.keys()) if self.workout_plans else ["No Plans Saved"]
        self.saved_dropdown.configure(values=names)
        self.saved_dropdown.set(names[0])

    def load_plan_for_edit(self):
        plan_name = self.saved_dropdown.get()
        if plan_name not in self.workout_plans:
            self.status_label.configure(text="No saved plan to edit.", text_color="red")
            return
        self.plan_name_entry.delete(0, "end")
        self.plan_name_entry.insert(0, plan_name)
        self.builder_sequence = list(self.workout_plans[plan_name])
        self.refresh_display()
        self.status_label.configure(text=f"Loaded '{plan_name}' for editing.", text_color="#1DB954")

    def delete_saved_plan(self):
        plan_name = self.saved_dropdown.get()
        if plan_name not in self.workout_plans:
            self.status_label.configure(text="No saved plan to delete.", text_color="red")
            return
        del self.workout_plans[plan_name]
        save_plans(self.workout_plans)

        if self.plan_name_entry.get().strip() == plan_name:
            self.plan_name_entry.delete(0, "end")
            self.builder_sequence = []
            self.refresh_display()

        self.refresh_dropdown()
        self.on_plans_changed()
        self.status_label.configure(text=f"Deleted '{plan_name}'.", text_color="#F44336")

    def add_to_sequence(self):
        exercise = self.exercise_dropdown.get()
        target_str = self.target_entry.get().strip()
        if not target_str.isdigit() or int(target_str) <= 0:
            self.status_label.configure(text="Target must be a positive number.", text_color="red")
            return
        self.builder_sequence.append({"exercise": exercise, "target": int(target_str)})
        self.refresh_display()
        self.target_entry.delete(0, "end")

    def remove_last_step(self):
        if not self.builder_sequence:
            return
        self.builder_sequence.pop()
        self.refresh_display()

    def save_and_refresh(self):
        plan_name = self.plan_name_entry.get().strip()
        if not plan_name or not self.builder_sequence:
            self.status_label.configure(text="Enter a plan name and at least 1 step.", text_color="red")
            return

        self.workout_plans[plan_name] = self.builder_sequence
        save_plans(self.workout_plans)

        self.refresh_dropdown()
        self.on_plans_changed()
        self.status_label.configure(text=f"Saved '{plan_name}'! Ready in Tracker.", text_color="#1DB954")
        self.builder_sequence = []
        self.plan_name_entry.delete(0, "end")
        self.refresh_display()