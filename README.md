# Real-Time Exercise Repetition Counter

An embedded hardware-software system that tracks and counts physical exercise repetitions in real time using an **Arduino Uno**, an **MPU-6050** 6-axis IMU, an **HC-05** Bluetooth module, and a modular **Python (`CustomTkinter`)** desktop application.

---

## Features
- **Dual Tracking Modes:**
  - **Freestyle Mode:** Switch between 5 tuned exercise profiles (Bicep Curls, Lateral Raises, Squats, Kettlebell Swings, Walking) on the fly.
  - **Workout Plan Mode:** Run custom multi-exercise circuits from `saved_plans.json` with automatic set-to-set progression and completion alerts.
- **Real-Time Signal Processing:** Background-threaded serial reader using Exponential Moving Average (EMA) smoothing, rolling median baselines, and per-exercise cooldown filtering to prevent double-counting.
- **Live Waveform & Raw Data:** Embedded `matplotlib` graph displaying 3D acceleration magnitude with dynamic window resizing, plus a collapsible sidebar feed for raw X/Y/Z accelerometer values.
- **Built-in Plan Builder:** Create, edit, delete, and reorder steps in custom workout routines directly inside the app with instant JSON persistence.
- **Workout Summary & CSV Logging:** Click **Finish Workout** (or complete a plan) to view a per-exercise breakdown of total reps/steps, active time, and estimated calories burned (MET-based). Every rep is also logged to `workout_log.csv`.
- **Pause & Resume Control:** Manual pause/resume toggle and automatic pausing when switching to the Plan Builder tab.

### Supported Exercise Profiles

| Exercise | Unit | MET Value | Rolling Window | Amplitude Threshold | Cooldown |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Bicep Curls** | Rep | `3.0` | `90` samples | `1.50` | `0.70 s` |
| **Lateral Raises** | Rep | `3.5` | `90` samples | `1.40` | `1.10 s` |
| **Squats** | Rep | `6.0` | `120` samples | `1.20` | `0.90 s` |
| **Kettlebell Swings** | Rep | `8.0` | `75` samples | `3.00` | `0.60 s` |
| **Walking** | Step | `3.5` | `60` samples | `0.75` | `0.45 s` |

---

## Tech Stack & Hardware
- **Microcontroller:** Arduino Uno
- **Sensors & Comms:** MPU-6050 (I2C), HC-05 Bluetooth Module (`SoftwareSerial`), 7–12V Battery Pack (DC Barrel Jack)
- **Embedded Firmware:** C++ (Arduino IDE) — `Adafruit_MPU6050`, `Adafruit_Sensor`, `SoftwareSerial`
- **Desktop Application:** Python 3 — `customtkinter`, `matplotlib`, `numpy`, `pyserial`

---

## Hardware Setup & Wiring

All components connect directly to the Arduino Uno using jumper wires (no breadboard or external resistors).

| Component | Component Pin | Arduino Uno Pin | Signal / Purpose | Notes |
| :--- | :--- | :--- | :--- | :--- |
| **MPU-6050** | `VCC` | `5V` (or `3.3V`) | Power | Direct jumper connection |
| **MPU-6050** | `GND` | `GND` | Ground | Dedicated `GND` pin on Uno |
| **MPU-6050** | `SDA` | `A4` | I2C Data | Hardware I2C bus |
| **MPU-6050** | `SCL` | `A5` | I2C Clock | Hardware I2C bus |
| **HC-05** | `VCC` | `5V` | Power | Direct jumper connection (`5V` / ICSP `5V` pin) |
| **HC-05** | `GND` | `GND` | Ground | Dedicated `GND` pin on Uno |
| **HC-05** | `TXD` | `D10` | Serial TX → Uno RX | Direct connection |
| **HC-05** | `RXD` | `D11` | Uno TX → Serial RX | Direct connection |
| **Battery Pack** | `Barrel Plug` | `DC Barrel Jack` | External Power | Plugs into the black DC jack (7–12V regulated) |

---

## Repository Structure
```text
├── arduino/
│   └── rep_counter.ino       # Firmware for MPU-6050 I2C acquisition & Bluetooth streaming
├── config.py                 # COM port, baud rate, user weight, and exercise tuning profiles
├── parse.py                  # Serial port reader and accelerometer data parser
├── sensor_worker.py          # Background thread for EMA smoothing, rep detection, and MET math
├── storage.py                # JSON workout plan persistence and CSV rep logging
├── builder_tab.py            # CustomTkinter UI tab for creating, editing, and deleting plans
├── main.py                   # Main application shell, sidebar, live tracker, and summary popup
├── saved_plans.json          # Auto-generated user workout routines
├── workout_log.csv           # Auto-generated session rep/calorie log
└── README.md
```

---

## Getting Started

### Prerequisites
- **Hardware:** Arduino Uno, MPU-6050 IMU, HC-05 Bluetooth module, jumper wires, and a 7–12V battery pack (or USB cable for bench testing)
- **Software:** [Python 3.9+](https://www.python.org/downloads/) and [Arduino IDE](https://www.arduino.cc/en/software)

### 1. Clone the Repository
```bash
git clone [https://github.com/rsnyder34/Exercise-Repitition-Counter.git](https://github.com/rsnyder34/Exercise-Repitition-Counter.git)
cd Exercise-Repitition-Counter
```

### 2. Upload the Arduino Firmware
1. Open `arduino/rep_counter.ino` in the **Arduino IDE**.
2. Install the required libraries via **Sketch → Include Library → Manage Libraries**:
   - `Adafruit MPU6050`
   - `Adafruit Unified Sensor`
3. Connect the Arduino Uno via USB, select **Tools → Board → Arduino Uno** and your active USB **Port**, then click **Upload**.

### 3. Pair the HC-05 & Find Your COM Port
1. Power the Arduino via the DC barrel jack (or USB) and verify the HC-05 LED is blinking.
2. On Windows, open **Settings → Bluetooth & devices → Add device → Bluetooth**, select **HC-05**, and enter the default pairing PIN (`1234` or `0000`).
3. Open **Device Manager → Ports (COM & LPT)** (or **Bluetooth Settings → More Bluetooth options → COM Ports**) and note the **Outgoing** COM port assigned to the HC-05 (e.g., `COM4`).

### 4. Install Python Dependencies
```bash
pip install customtkinter matplotlib numpy pyserial
```

### 5. Configure Settings
Open `config.py` and update your serial port and body weight (used for MET calorie calculations):
```python
PORT = "COM4"          # Replace with your HC-05 Outgoing COM port
BAUDRATE = 9600        # Must match the HC-05 / Arduino baud rate
USER_WEIGHT_KG = 65.0  # Your body weight in kilograms
```

### 6. Run the Application
```bash
python main.py
```
Hold the sensor steady for ~1 second while the status reads `Calibrating: 20/20`. Once it switches to **Ready**, you can begin tracking in **Freestyle** or **Workout Plan** mode.

### Quick Troubleshooting
- **`SerialException` / Port Not Found:** Confirm you are using the **Outgoing** HC-05 COM port in `config.py` and that the Arduino IDE Serial Monitor is closed.
- **No Data Streaming:** Toggle **Raw Data ▼** in the left sidebar to verify live `X / Y / Z` accelerometer readings are arriving.
- **Missed or Double-Counted Reps:** Fine-tune `amplitude` (trigger threshold) and `cooldown` (minimum seconds between reps) for that exercise in `config.py`.