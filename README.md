# Real-Time Exercise Repetition Counter

An embedded hardware-software system that tracks and counts physical exercise repetitions in real time using an Arduino Uno, an MPU-6050 6-axis accelerometer/gyroscope, Bluetooth module, and a custom Python serial visualization GUI.

---

## Features
* **Dual Tracking Modes:**
  * **Freestyle Mode:** Select any exercise profile on the fly for open-ended tracking.
  * **Workout Plan Mode:** Follow custom multi-exercise circuits stored in `saved_plans.json` with automatic set-to-set progression.
* **Live Waveform Visualization:** Embedded `matplotlib` graph displaying real-time 3D acceleration magnitude with dynamic window resizing per exercise.
* **Plan Builder:** Built-in GUI tab to create, preview, and save custom workout routines directly to JSON without restarting the app.
* **Workout Summary Dashboard:** Parses `workout_log.csv` to display all-time volume, active time, and calories burned per exercise.
* **Pause & Resume Control:** Manual pause/resume toggle and automatic background pausing when navigating between sidebar tabs to prevent false reps.

---

## Tech Stack & Hardware
* **Microcontroller:** Arduino Uno
* **Sensor:** MPU-6050 Accelerometer/Gyroscope
* **Embedded Firmware:** C++ (Arduino IDE)
  * Libraries: `Adafruit_MPU6050`, `Adafruit_Unified_Sensor`, `SoftwareWire`
* **Desktop Interface:** Python 3
  * Libraries: `pyserial`, `matplotlib` 

---

## Repository Structure
```text
├── arduino/
│   └── rep_counter.ino       # Firmware for I2C data acquisition & thresholding
├── python/
│   └── gui_visualizer.py     # Python script for serial parsing & real-time plotting
└── README.md