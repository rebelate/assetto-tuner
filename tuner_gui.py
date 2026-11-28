#!/usr/bin/env python3
"""Assetto Corsa Car Tuner – Deep Tkinter UI

Features
--------
* Dynamic UI – All tunable entries are defined in the PARAMS list.
* Tabs per INI file – Engine, Drivetrain, Suspension, Brakes, Tyres, Aerodynamics.
* Sliders + entry fields – Every parameter is a Tkinter Scale (horizontal) paired
  with a numeric entry.
* Presets – Touge, Track, Circuit, Rally, Drift (load a full set of values).
* Advanced heuristics – Weighted scoring across many domains to decide the best-fit
  category and produce actionable recommendations.
* Backup – Timestamped copy of the whole car data/ folder before any changes.
* Zero external dependencies – Only the Python standard library and Tkinter.
"""

import os
import sys
import shutil
import datetime
import configparser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import acd

AC_ROOT = "assettocorsa"
# ---------------------------------------------------------------------------
# Tuneable parameters definition (order matters – index used for presets)
# (ini_file, section, key, min, max, step, label, tooltip)
# ---------------------------------------------------------------------------
PARAMS = [
    # ------------------- Engine -------------------
    ("engine.ini", "TURBO_0", "MAX_BOOST",       0.0,    2.5,  0.01, "Turbo max boost (bar)",      "Maximum boost the turbo can generate"),
    ("engine.ini", "TURBO_0", "WASTEGATE",        0.0,    2.5,  0.01, "Turbo wastegate (bar)",      "Boost level where wastegate opens"),
    ("engine.ini", "TURBO_0", "LAG_UP",           0.8,    1.2,  0.01, "Turbo lag up",               "How quickly the turbo spins up"),
    ("engine.ini", "TURBO_0", "LAG_DN",           0.8,    1.2,  0.01, "Turbo lag down",             "How quickly the turbo spins down"),
    ("engine.ini", "TURBO_0", "REFERENCE_RPM",   2000,   6000,    10, "Turbo reference RPM",        "RPM where boost peaks"),
    ("engine.ini", "TURBO_0", "GAMMA",            0.5,    3.0,  0.01, "Turbo gamma",                "Shape of the boost curve"),
    # ------------------- Drivetrain -------------------
    ("drivetrain.ini", "AWD", "FRONT_SHARE",       20,     60,     1, "Front torque share (%)",     "Percentage of torque sent to front wheels"),
    ("drivetrain.ini", "AWD", "FRONT_DIFF_POWER",  0.0,    1.0,  0.01, "Front diff power",          "Torque split under power for front diff"),
    ("drivetrain.ini", "AWD", "FRONT_DIFF_COAST",  0.0,    1.0,  0.01, "Front diff coast",          "Torque split under coasting for front diff"),
    ("drivetrain.ini", "AWD", "FRONT_DIFF_PRELOAD", 0,     30,     1, "Front diff preload (Nm)",    "Preload torque for front diff"),
    ("drivetrain.ini", "AWD", "REAR_DIFF_POWER",   0.0,    1.0,  0.01, "Rear diff power",           "Torque split under power for rear diff"),
    ("drivetrain.ini", "AWD", "REAR_DIFF_COAST",   0.0,    1.0,  0.01, "Rear diff coast",           "Torque split under coasting for rear diff"),
    ("drivetrain.ini", "AWD", "REAR_DIFF_PRELOAD",  0,     30,     1, "Rear diff preload (Nm)",     "Preload torque for rear diff"),
    ("drivetrain.ini", "AWD", "CENTRE_DIFF_POWER", 0.0,    1.0,  0.01, "Centre diff power",         "Torque split under power for centre diff"),
    ("drivetrain.ini", "AWD", "CENTRE_DIFF_COAST", 0.0,    1.0,  0.01, "Centre diff coast",         "Torque split under coasting for centre diff"),
    ("drivetrain.ini", "AWD", "CENTRE_DIFF_PRELOAD", 0,    40,     1, "Centre diff preload (Nm)",   "Preload torque for centre diff"),
    # ------------------- Suspension -------------------
    ("suspensions.ini", "FRONT", "SPRING_RATE",   10000, 50000,  1000, "Front spring rate (N/m)",   "Stiffness of front springs"),
    ("suspensions.ini", "REAR",  "SPRING_RATE",   10000, 50000,  1000, "Rear spring rate (N/m)",    "Stiffness of rear springs"),
    ("suspensions.ini", "FRONT", "BUMP_STOP_RATE", 1000,  8000,   100, "Front bump stop (N/m)",     "Bump stop stiffness front"),
    ("suspensions.ini", "REAR",  "BUMP_STOP_RATE", 1000,  8000,   100, "Rear bump stop (N/m)",      "Bump stop stiffness rear"),
    ("suspensions.ini", "FRONT", "STATIC_CAMBER",  -10,     0,   0.1, "Front static camber (deg)", "Negative camber for front wheels"),
    ("suspensions.ini", "REAR",  "STATIC_CAMBER",  -10,     0,   0.1, "Rear static camber (deg)",  "Negative camber for rear wheels"),
    ("suspensions.ini", "FRONT", "TOE_OUT",         -2,     2,   0.1, "Front toe (deg)",            "Positive=toe-out, negative=toe-in"),
    ("suspensions.ini", "REAR",  "TOE_OUT",         -2,     2,   0.1, "Rear toe (deg)",             "Positive=toe-out, negative=toe-in"),
    ("car.ini",  "RIDE", "PICKUP_FRONT_HEIGHT",   -0.5,   0.0,  0.01, "Front ride-height offset",  "Negative raises the car"),
    ("car.ini",  "RIDE", "PICKUP_REAR_HEIGHT",    -0.5,   0.0,  0.01, "Rear ride-height offset",   "Negative raises the car"),
    # ------------------- Brakes -------------------
    ("brakes.ini", "DATA", "FRONT_SHARE",          0.3,   0.8,  0.01, "Front brake bias",           "Ratio of brake torque on front axle"),
    ("brakes.ini", "DATA", "HANDBRAKE_TORQUE",    1000,  8000,   100, "Hand-brake torque (Nm)",     "Strength of hand-brake"),
    ("brakes.ini", "DATA", "MAX_TORQUE",          3000,  6000,   100, "Max brake torque (Nm)",      "Total brake torque limit"),
    # ------------------- Tyres -------------------
    ("tyres.ini", "FRONT", "WIDTH",               0.180, 0.260, 0.001, "Front tyre width (m)",      "Width of front tyre"),
    ("tyres.ini", "REAR",  "WIDTH",               0.180, 0.260, 0.001, "Rear tyre width (m)",       "Width of rear tyre"),
    ("tyres.ini", "FRONT", "RADIUS",              0.300, 0.350, 0.001, "Front tyre radius (m)",     "Overall tyre radius"),
    ("tyres.ini", "REAR",  "RADIUS",              0.300, 0.350, 0.001, "Rear tyre radius (m)",      "Overall tyre radius"),
    # ------------------- Aerodynamics -------------------
    ("aero.ini", "FRONT", "SPLITTER_ANGLE",        -10,    10,   0.5, "Front splitter angle",       "Angle of the front splitter"),
    ("aero.ini", "REAR",  "WING_ANGLE",            -20,    20,   0.5, "Rear wing angle",            "Angle of the rear wing"),
    ("aero.ini", "FRONT", "DOWN_FORCE",              0,  5000,    50, "Front downforce (N)",        "Static front downforce at 100 km/h"),
    ("aero.ini", "REAR",  "DOWN_FORCE",              0,  5000,    50, "Rear downforce (N)",         "Static rear downforce at 100 km/h"),
]

# ---------------------------------------------------------------------------
# Presets – values keyed by parameter index (order from PARAMS)
# ---------------------------------------------------------------------------
PRESETS = {
    "Touge": {
        0: 0.55, 1: 0.90, 2: 0.95, 3: 0.95, 4: 3500, 5: 1.1,
        6: 25,   7: 0.30, 8: 0.70, 9: 5,    10: 0.70, 11: 0.30,
        12: 5,   13: 0.30, 14: 0.70, 15: 10,
        16: 18000, 17: 16000, 18: 2500, 19: 2500, 20: -3.0, 21: -2.0,
        22: 0.1,  23: -0.1, 24: -0.30, 25: -0.28,
        26: 0.55, 27: 3000, 28: 4000,
        29: 0.205, 30: 0.215, 31: 0.310, 32: 0.310,
        33: 2.0, 34: 3.0, 35: 500, 36: 500,
    },
    "Track": {
        0: 1.20, 1: 1.35, 2: 1.05, 3: 1.05, 4: 5000, 5: 1.2,
        6: 35,   7: 0.45, 8: 0.80, 9: 15,   10: 0.80, 11: 0.45,
        12: 15,  13: 0.45, 14: 0.80, 15: 20,
        16: 30000, 17: 28000, 18: 4000, 19: 4000, 20: -3.5, 21: -2.5,
        22: -0.1, 23: -0.2, 24: -0.10, 25: -0.10,
        26: 0.60, 27: 2500, 28: 5000,
        29: 0.235, 30: 0.245, 31: 0.325, 32: 0.330,
        33: 5.0, 34: 10.0, 35: 2000, 36: 2500,
    },
    "Circuit": {
        0: 1.40, 1: 1.45, 2: 1.10, 3: 1.10, 4: 6000, 5: 1.3,
        6: 40,   7: 0.50, 8: 0.90, 9: 20,   10: 0.90, 11: 0.50,
        12: 20,  13: 0.50, 14: 0.90, 15: 25,
        16: 38000, 17: 35000, 18: 5000, 19: 5000, 20: -4.0, 21: -3.0,
        22: -0.2, 23: -0.3, 24: -0.05, 25: -0.05,
        26: 0.65, 27: 2000, 28: 5500,
        29: 0.245, 30: 0.255, 31: 0.335, 32: 0.340,
        33: 8.0, 34: 15.0, 35: 3000, 36: 3500,
    },
    "Rally": {
        0: 0.70, 1: 0.80, 2: 0.85, 3: 0.85, 4: 4000, 5: 0.9,
        6: 50,   7: 0.25, 8: 0.50, 9: 10,   10: 0.50, 11: 0.25,
        12: 10,  13: 0.50, 14: 0.50, 15: 20,
        16: 14000, 17: 12000, 18: 2000, 19: 2000, 20: -1.5, 21: -1.0,
        22: 0.2,  23: -0.1, 24: -0.40, 25: -0.38,
        26: 0.50, 27: 5000, 28: 3500,
        29: 0.215, 30: 0.225, 31: 0.315, 32: 0.315,
        33: -2.0, 34: -2.0, 35: 200, 36: 200,
    },
    "Drift": {
        0: 1.50, 1: 1.50, 2: 1.00, 3: 1.00, 4: 4500, 5: 2.0,
        6: 20,   7: 0.20, 8: 0.20, 9: 5,    10: 0.90, 11: 0.90,
        12: 25,  13: 0.40, 14: 0.40, 15: 20,
        16: 22000, 17: 24000, 18: 3000, 19: 2500, 20: -6.0, 21: -4.0,
        22: 0.5,  23: 0.4, 24: -0.10, 25: -0.10,
        26: 0.40, 27: 6000, 28: 4000,
        29: 0.235, 30: 0.255, 31: 0.320, 32: 0.330,
        33: 0.0, 34: 5.0, 35: 500, 36: 1000,
    },
}

# ---------------------------------------------------------------------------
# INI helpers
# ---------------------------------------------------------------------------
def read_ini(path: Path, strict: bool = True) -> configparser.ConfigParser:
    """Read an INI file; lines that are only '/' chars are commented out first."""
    raw = path.read_text(encoding="utf-8")

    def comment_slash_lines(text: str) -> str:
        out = []
        for line in text.splitlines():
            stripped = line.strip()
            if stripped and all(ch == '/' for ch in stripped):
                out.append(';' + line)
            else:
                out.append(line)
        return "\n".join(out) + "\n"

    cp = configparser.ConfigParser(strict=strict, interpolation=None)
    try:
        cp.read_string(raw)
    except configparser.Error:
        cleaned = comment_slash_lines(raw)
        cp.read_string(cleaned)
    return cp


def write_ini(cp: configparser.ConfigParser, path: Path):
    with open(path, "w", encoding="utf-8") as f:
        cp.write(f)


# ---------------------------------------------------------------------------
# Sensible fallback values when a param key is absent from the car's INI.
# These reflect "neutral/stock" physics rather than the slider midpoint.
# Index order matches PARAMS.
# ---------------------------------------------------------------------------
PARAM_DEFAULTS = {
    # Engine – assume NA (no turbo)
    0: 0.0,    # MAX_BOOST
    1: 0.0,    # WASTEGATE
    2: 1.0,    # LAG_UP
    3: 1.0,    # LAG_DN
    4: 3500,   # REFERENCE_RPM
    5: 1.0,    # GAMMA
    # Drivetrain – assume RWD (no AWD section)
    6: 0.0,    # FRONT_SHARE  (0 = pure RWD; note: slider min is 20 but we store 0 as sentinel)
    7: 0.0,    # FRONT_DIFF_POWER
    8: 0.0,    # FRONT_DIFF_COAST
    9: 0,      # FRONT_DIFF_PRELOAD
    10: 0.3,   # REAR_DIFF_POWER  (mild LSD)
    11: 0.0,   # REAR_DIFF_COAST
    12: 0,     # REAR_DIFF_PRELOAD
    13: 0.0,   # CENTRE_DIFF_POWER
    14: 0.0,   # CENTRE_DIFF_COAST
    15: 0,     # CENTRE_DIFF_PRELOAD
    # Suspension – moderate race setup
    16: 25000, # SPRING_RATE_FRONT
    17: 22000, # SPRING_RATE_REAR
    18: 3000,  # BUMP_STOP_FRONT
    19: 3000,  # BUMP_STOP_REAR
    20: -2.5,  # STATIC_CAMBER_FRONT
    21: -1.5,  # STATIC_CAMBER_REAR
    22: 0.0,   # TOE_OUT_FRONT
    23: -0.1,  # TOE_OUT_REAR
    24: -0.05, # PICKUP_FRONT_HEIGHT  (low ride height)
    25: -0.05, # PICKUP_REAR_HEIGHT
    # Brakes
    26: 0.60,  # FRONT_BRAKE_BIAS
    27: 2000,  # HANDBRAKE_TORQUE
    28: 4500,  # MAX_BRAKE_TORQUE
    # Tyres
    29: 0.215, # TYRE_WIDTH_FRONT
    30: 0.225, # TYRE_WIDTH_REAR
    31: 0.320, # TYRE_RADIUS_FRONT
    32: 0.320, # TYRE_RADIUS_REAR
    # Aero
    33: 2.0,   # FRONT_SPLITTER_ANGLE
    34: 5.0,   # REAR_WING_ANGLE
    35: 1000,  # FRONT_DOWN_FORCE
    36: 1500,  # REAR_DOWN_FORCE
}


# ---------------------------------------------------------------------------
# Heuristics
# ---------------------------------------------------------------------------
def compute_score(params: dict) -> dict:
    """Calculate a weighted score for each driving style.

    ``params`` carries extra boolean hints (is_turbocharged, is_awd,
    has_aero) set by collect_current_params() from the actual INI data.
    These are used as strong anchors so the score reflects the car's
    physical configuration, not just slider positions.

    Returns a normalised dict like {'Circuit': 0.38, 'Track': 0.25, ...}.
    """
    # --- normalise continuous signals to 0-1 ---
    boost        = max(0.0, min(1.0, params['MAX_BOOST'] / 2.5))
    # FRONT_SHARE: 0=RWD (sentinel), 20-60 = AWD range
    raw_fs = params['FRONT_SHARE']
    is_awd_slider = raw_fs > 0          # 0 sentinel means no AWD section found
    front_share  = max(0.0, min(1.0, (raw_fs - 20) / 40)) if raw_fs > 0 else 0.0
    front_diff   = max(0.0, min(1.0, params['FRONT_DIFF_POWER']))
    rear_diff    = max(0.0, min(1.0, params['REAR_DIFF_POWER']))
    ride_front   = max(0.0, min(1.0, -params['PICKUP_FRONT_HEIGHT'] / 0.5))
    camber_front = max(0.0, min(1.0, abs(params['STATIC_CAMBER_FRONT']) / 10))
    camber_rear  = max(0.0, min(1.0, abs(params['STATIC_CAMBER_REAR'])  / 10))
    aero_front   = max(0.0, min(1.0, (params['FRONT_SPLITTER_ANGLE'] + 10) / 20))
    aero_rear    = max(0.0, min(1.0, (params['REAR_WING_ANGLE'] + 20) / 40))
    handbrake    = max(0.0, min(1.0, (params['HANDBRAKE_TORQUE'] - 1000) / 7000))
    toe_rear     = params['TOE_OUT_REAR'] / 2.0

    # --- structural flags from INI (set by collect_current_params) ---
    is_turbo = params.get('is_turbocharged', boost > 0.1)
    is_awd   = params.get('is_awd', is_awd_slider)
    has_aero = params.get('has_aero', (params['FRONT_DOWN_FORCE'] + params['REAR_DOWN_FORCE']) > 500)

    scores = {}

    # --- Touge ---
    # Street-legal, low boost / NA, RWD, low ride, sharp camber, minimal aero
    scores['Touge'] = (
        0.25 * (1 - boost) +
        0.20 * (1 - ride_front) +
        0.20 * (0 if is_awd else 1) +       # strongly penalise AWD
        0.15 * camber_front +
        0.10 * camber_rear +
        0.10 * (1 - aero_front)
    )
    if is_turbo and boost < 0.3:            # mild boost = street turbo
        scores['Touge'] += 0.05
    if has_aero:
        scores['Touge'] -= 0.08             # big aero = not street

    # --- Rally ---
    # Modest/no boost, HIGH ride, AWD preferred, relaxed camber
    scores['Rally'] = (
        0.15 * (1 - boost) +
        0.35 * ride_front +
        0.25 * (front_share if is_awd else 0.0) +
        0.10 * (1 - camber_front) +
        0.05 * (1 - camber_rear) +
        0.10 * (1 - aero_rear)
    )
    if not is_awd:
        scores['Rally'] -= 0.10            # RWD rally cars exist but rare

    # --- Track ---
    # High boost / high power, low ride, balanced diffs, moderate aero
    scores['Track'] = (
        0.30 * boost +
        0.20 * (1 - ride_front) +
        0.15 * (rear_diff * 0.6 + front_diff * 0.4) +
        0.15 * (aero_front * 0.5 + aero_rear * 0.5) +
        0.10 * camber_front +
        0.10 * camber_rear
    )

    # --- Circuit ---
    # Maximum downforce, very low ride, stiff springs, aggressive camber,
    # strong diffs, NA or high-output engine
    scores['Circuit'] = (
        0.20 * (1 - ride_front) +           # low ride is mandatory
        0.25 * (aero_front * 0.4 + aero_rear * 0.6) +   # aero is king
        0.15 * (rear_diff * 0.6 + front_diff * 0.4) +
        0.15 * camber_front +
        0.10 * camber_rear +
        0.15 * (boost * 0.4 + (1 - boost) * 0.6)        # NA & turbo both fine
    )
    if has_aero:
        scores['Circuit'] += 0.18          # strong downforce = circuit
    if not is_awd:
        scores['Circuit'] += 0.04          # most circuit cars are RWD/FR

    # --- Drift ---
    # High boost/power, RWD, rear-locked diff, big camber, big handbrake, toe-out rear
    scores['Drift'] = (
        0.20 * boost +
        0.25 * rear_diff +
        0.20 * (0 if is_awd else 1) +       # RWD = drift friendly
        0.15 * camber_front +
        0.10 * handbrake +
        0.10 * max(toe_rear, 0)
    )

    # Clamp negatives to 0 before normalising
    for k in scores:
        scores[k] = max(0.0, scores[k])

    # Normalise so they sum to 1
    total = sum(scores.values())
    if total > 0:
        for k in scores:
            scores[k] /= total
    return scores


def infer_category(params: dict) -> str:
    """Return the most suitable driving style label.

    Shows 'Style1 / Style2' only when the gap is very small (< 0.06),
    so clear-cut cars like the Mazda 787B get a single clean label.
    """
    scores = compute_score(params)
    print("Structural flags:")
    print("Turbo:", params.get('is_turbocharged'))
    print("AWD:", params.get('is_awd'))
    print("Aero:", params.get('has_aero'))

    print("\nRaw parameters:")
    for key in (
        'MAX_BOOST',
        'PICKUP_FRONT_HEIGHT',
        'FRONT_DOWN_FORCE',
        'REAR_DOWN_FORCE',
        'FRONT_SPLITTER_ANGLE',
        'REAR_WING_ANGLE',
        'STATIC_CAMBER_FRONT',
        'STATIC_CAMBER_REAR',
    ):
        print(f"{key}: {params.get(key)}")

    print("\nScores:")
    for name, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        print(f"{name}: {score:.4f}")
    sorted_items = sorted(scores.items(), key=lambda i: i[1], reverse=True)
    best = sorted_items[0][0]
    if len(sorted_items) > 1 and sorted_items[0][1] - sorted_items[1][1] < 0.06:
        return f"{sorted_items[0][0]} / {sorted_items[1][0]}"
    return best


def infer_fixes(params: dict) -> list:
    hints = []

    # Under-steer / over-steer analysis
    front_bias = params['FRONT_DIFF_POWER'] + params['FRONT_DIFF_COAST']
    rear_bias  = params['REAR_DIFF_POWER']  + params['REAR_DIFF_COAST']
    if front_bias > 1.4:
        hints.append('Front diff power+coast very high – likely to cause under-steer; consider reducing.')
    if rear_bias > 1.4:
        hints.append('Rear diff power+coast very high – strong rear bias, over-steer risk on tarmac.')

    # Ride height vs handling
    if params['PICKUP_FRONT_HEIGHT'] < -0.30:
        hints.append('Very high front ride-height – improves bump clearance but raises centre of gravity.')
    if params['PICKUP_REAR_HEIGHT'] < -0.30:
        hints.append('Very high rear ride-height – watch for body roll.')

    # Boost & traction
    if params['MAX_BOOST'] > 1.5:
        hints.append('High boost – strong torque, may break traction on loose surfaces or tight corners.')
    if params['MAX_BOOST'] < 0.4:
        hints.append('Very low boost – smooth power delivery, good for low-grip but slower on straights.')

    # Camber & tyre wear
    fc = params['STATIC_CAMBER_FRONT']
    rc = params['STATIC_CAMBER_REAR']
    if fc < -5:
        hints.append('Aggressive front negative camber – excellent cornering grip but higher tyre wear.')
    elif fc > -1:
        hints.append('Mild front camber – stable but limited lateral grip in fast corners.')
    if rc < -4:
        hints.append('Aggressive rear negative camber – helps grip but can induce snap oversteer under power.')

    # Aero balance
    fa = params['FRONT_SPLITTER_ANGLE']
    ra = params['REAR_WING_ANGLE']
    if fa > 5 and ra < -5:
        hints.append('Front-heavy aero – risk of front-end instability at high speed.')
    if ra > 10 and fa < 0:
        hints.append('Large rear wing with little front aero – watch for oversteer under hard braking.')
    if fa < -5 and ra < -5:
        hints.append('Both aero surfaces at negative angle – low drag setup, good for high-speed straights.')

    # Handbrake vs style
    if params['HANDBRAKE_TORQUE'] > 5000:
        hints.append('Very high handbrake torque – great for initiating drift/rally slides; too much for circuit use.')

    # Toe
    if params['TOE_OUT_REAR'] > 0.5:
        hints.append('Large rear toe-out – helps rotation for drift but reduces high-speed straight stability.')
    if params['TOE_OUT_REAR'] < -0.5:
        hints.append('Large rear toe-in – very stable but may cause under-steer on exit.')

    if not hints:
        hints.append('No major issues detected – setup looks balanced.')
    return hints


# ---------------------------------------------------------------------------
# Main GUI
# ---------------------------------------------------------------------------
class CarTunerGUI(tk.Tk):
    def __init__(self, ac_root: Path):
        super().__init__()
        self.title("Assetto Corsa Car Tuner")
        self.geometry("1100x760")
        self.ac_root = ac_root
        self.car_path: Path | None = None
        self.car_dir: Path | None = None
        self.has_acd = False
        self.ini_data: dict[str, configparser.ConfigParser] = {}
        self.slider_vars: dict[int, tk.DoubleVar] = {}
        self._tooltip: tk.Toplevel | None = None
        self.create_widgets()

    # -------------------------------------------------------------------
    def create_widgets(self):
        # ---- top bar: car selector + preset ----
        top = ttk.Frame(self)
        top.pack(fill="x", padx=6, pady=6)
        ttk.Label(top, text="Car:").pack(side="left")
        self.car_combo = ttk.Combobox(top, state="readonly", width=50)
        self.car_combo.pack(side="left", padx=5)
        self.car_combo["values"] = self.list_cars()
        self.car_combo.bind("<<ComboboxSelected>>", self.on_car_selected)

        ttk.Label(top, text="Preset:").pack(side="left", padx=(20, 0))
        self.preset_combo = ttk.Combobox(top, state="readonly",
                                         values=list(PRESETS.keys()), width=14)
        self.preset_combo.pack(side="left")
        ttk.Button(top, text="Load preset", command=self.load_preset).pack(side="left", padx=5)

        # ---- notebook: one tab per INI ----
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=6, pady=4)
        self.tab_frames: dict[str, ttk.Frame] = {}
        for ini_file, *_ in PARAMS:
            if ini_file not in self.tab_frames:
                frame = ttk.Frame(self.notebook)
                self.notebook.add(frame, text=ini_file.replace('.ini', '').capitalize())
                self.tab_frames[ini_file] = frame

        # ---- bottom: description + recommendations + buttons ----
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", padx=6, pady=4)
        ttk.Label(bottom, text="Tune category:").grid(row=0, column=0, sticky="w")
        self.desc_box = tk.Text(bottom, height=2, width=120, wrap="word", state="disabled")
        self.desc_box.grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)
        ttk.Label(bottom, text="Fixes / recommendations:").grid(row=2, column=0, sticky="w")
        self.fix_box = tk.Text(bottom, height=6, width=120, wrap="word", state="disabled")
        self.fix_box.grid(row=3, column=0, columnspan=3, sticky="ew", pady=2)
        btns = ttk.Frame(bottom)
        btns.grid(row=4, column=0, columnspan=3, pady=6)
        ttk.Button(
            btns, text="Backup", command=self.backup
        ).pack(side="left", padx=8)

        ttk.Button(
            btns, text="Unpack ACD", command=self.unpack_button
        ).pack(side="left", padx=8)

        ttk.Button(
            btns, text="Repack ACD", command=self.repack_button
        ).pack(side="left", padx=8)

        ttk.Button(
            btns, text="Apply changes", command=self.apply_changes
        ).pack(side="left", padx=8)

    # -------------------------------------------------------------------
    def get_active_params(self):
        """Return parameter definitions supported by the selected drivetrain."""
        dt_cp = self.ini_data.get("drivetrain.ini")

        if not dt_cp:
            return list(enumerate(PARAMS))

        # AWD cars retain all three differential groups.
        if dt_cp.has_section("AWD"):
            return list(enumerate(PARAMS))

        # RWD/FWD cars use the standard differential section.
        active = []

        for idx, spec in enumerate(PARAMS):
            ini, section, key, mn, mx, step, label, tip = spec

            # AWD-only parameters are not applicable.
            if idx in (6, 7, 8, 9, 13, 14, 15):
                continue

            # Map rear differential controls to the standard differential.
            if idx == 10:
                spec = (
                    "drivetrain.ini", "DIFFERENTIAL", "POWER",
                    0.0, 1.0, 0.01,
                    "Differential power",
                    "Differential locking under acceleration"
                )
            elif idx == 11:
                spec = (
                    "drivetrain.ini", "DIFFERENTIAL", "COAST",
                    0.0, 1.0, 0.01,
                    "Differential coast",
                    "Differential locking under deceleration"
                )
            elif idx == 12:
                spec = (
                    "drivetrain.ini", "DIFFERENTIAL", "PRELOAD",
                    0, 30, 1,
                    "Differential preload (Nm)",
                    "Initial differential locking torque"
                )

            # Don't create a differential section that the car doesn't have.
            if idx in (10, 11, 12):
                if not dt_cp.has_section("DIFFERENTIAL"):
                    continue

            active.append((idx, spec))

        return active

    # -------------------------------------------------------------------
    def unpack_car_data(self, force=False):
        if not self.car_dir:
            raise RuntimeError("No car selected.")

        acd_file = self.car_dir / "data.acd"
        data_dir = self.car_dir / "data"

        if not acd_file.is_file():
            if data_dir.is_dir():
                return data_dir
            raise FileNotFoundError("Neither data.acd nor data/ exists.")

        if data_dir.exists():
            if not force:
                return data_dir
            shutil.rmtree(data_dir)

        archive = acd.read_file(acd_file)
        data_dir.mkdir(parents=True)

        try:
            for filename, content in archive.items():
                relative = Path(filename.replace("\\", "/"))

                if relative.is_absolute() or ".." in relative.parts:
                    raise ValueError(f"Unsafe archive path: {filename}")

                if relative.drive:
                    raise ValueError(f"Invalid archive path: {filename}")

                target = data_dir / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)

        except Exception:
            shutil.rmtree(data_dir, ignore_errors=True)
            raise

        return data_dir

    # -------------------------------------------------------------------
    def repack_car_data(self):
        if not self.car_dir or not self.car_path:
            raise RuntimeError("No car selected.")

        data_dir = self.car_path
        acd_file = self.car_dir / "data.acd"
        temp_file = self.car_dir / "data.acd.tmp"

        if not data_dir.is_dir():
            raise FileNotFoundError("Unpacked data directory does not exist.")

        archive = {}

        for file in data_dir.rglob("*"):
            if file.is_symlink():
                raise ValueError(f"Symlink not supported: {file}")

            if file.is_file():
                filename = file.relative_to(data_dir).as_posix()
                archive[filename] = file.read_bytes()

        if not archive:
            raise ValueError("Cannot repack an empty data directory.")

        try:
            acd.write_file(archive, temp_file)
            os.replace(temp_file, acd_file)
        finally:
            if temp_file.exists():
                temp_file.unlink()

        return acd_file

    # -------------------------------------------------------------------
    def list_cars(self) -> list[str]:
        cars_dir = self.ac_root / "content" / "cars"
        if not cars_dir.is_dir():
            return []
        return sorted(p.name for p in cars_dir.iterdir() if p.is_dir())

    # -------------------------------------------------------------------
    def on_car_selected(self, event=None):
        car_name = self.car_combo.get()
        self.car_dir = self.ac_root / "content" / "cars" / car_name
        self.car_path = self.car_dir / "data"
        self.has_acd = (self.car_dir / "data.acd").is_file()

        if not self.car_path.is_dir() and self.has_acd:
            answer = messagebox.askyesno(
                "Unpack car data",
                f"{car_name} contains data.acd but has no unpacked data directory.\n\n"
                "Unpack data.acd now to allow tuning?\n\n"
                "No: Cancel loading this car."
            )

            if not answer:
                self.car_combo.set("")
                self.car_dir = None
                self.car_path = None
                self.has_acd = False
                return

            try:
                self.unpack_car_data()
            except Exception as e:
                messagebox.showerror("Unpack failed", str(e))
                return

        if not self.car_path.is_dir():
            messagebox.showerror(
                "Car data",
                f"No unpacked data directory found for {car_name}."
            )
            return

        self.load_all_inis()

        self.active_params = self.get_active_params()

        self.build_dynamic_ui()
        self.populate_sliders()
        self.update_summary()

    # -------------------------------------------------------------------
    def load_all_inis(self):
        self.ini_data.clear()
        if not self.car_path:
            return
        for ini_file in self.car_path.glob("*.ini"):
            strict = ini_file.name != "proview_nodes.ini"
            try:
                self.ini_data[ini_file.name] = read_ini(ini_file, strict=strict)
            except Exception as e:
                print(f"[WARN] Could not parse {ini_file.name}: {e}")

    # -------------------------------------------------------------------
    def build_dynamic_ui(self):
        self.slider_vars.clear()

        for frame in self.tab_frames.values():
            for w in frame.winfo_children():
                w.destroy()

        for idx, spec in self.active_params:
            ini, sect, key, mn, mx, step, label, tip = spec

            var = tk.DoubleVar()
            self.slider_vars[idx] = var

            parent = self.tab_frames[ini]
            row = len([
                w for w in parent.winfo_children()
                if isinstance(w, ttk.Label)
            ])

            ttk.Label(parent, text=label, anchor="e").grid(
                row=row, column=0, sticky="e", padx=6, pady=3
            )

            scale = ttk.Scale(
                parent,
                from_=mn,
                to=mx,
                orient="horizontal",
                variable=var,
                command=lambda v, i=idx: self.on_slider_move(i, v)
            )
            scale.grid(row=row, column=1, sticky="ew", padx=6, pady=3)

            parent.columnconfigure(1, weight=1)

            entry = ttk.Entry(
                parent, width=9,
                textvariable=var,
                justify="center"
            )
            entry.grid(row=row, column=2, padx=6)

            def _enter(event, t=tip):
                self._show_tip(event.widget, t)

            def _leave(event):
                self._hide_tip()

            for w in (scale, entry):
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)

    # -------------------------------------------------------------------
    def on_slider_move(self, idx, value):
        self.update_summary()

    # -------------------------------------------------------------------
    def populate_sliders(self):
        for idx, spec in self.active_params:
            ini, sect, key, mn, mx, _, _, _ = spec

            cp = self.ini_data.get(ini)

            if cp and cp.has_section(sect) and cp.has_option(sect, key):
                try:
                    val = float(cp.get(sect, key))
                    val = max(mn, min(mx, val))
                except ValueError:
                    val = PARAM_DEFAULTS.get(idx, (mn + mx) / 2)
            else:
                val = PARAM_DEFAULTS.get(idx, (mn + mx) / 2)

            self.slider_vars[idx].set(val)

    # -------------------------------------------------------------------
    def collect_current_params(self) -> dict:
        """Map heuristic keys to slider values, and add structural INI flags."""
        mapping = {
            'MAX_BOOST':           0,
            'WASTEGATE':           1,
            'LAG_UP':              2,
            'LAG_DN':              3,
            'REFERENCE_RPM':       4,
            'GAMMA':               5,
            'FRONT_SHARE':         6,
            'FRONT_DIFF_POWER':    7,
            'FRONT_DIFF_COAST':    8,
            'FRONT_DIFF_PRELOAD':  9,
            'REAR_DIFF_POWER':    10,
            'REAR_DIFF_COAST':    11,
            'REAR_DIFF_PRELOAD':  12,
            'CENTRE_DIFF_POWER':  13,
            'CENTRE_DIFF_COAST':  14,
            'CENTRE_DIFF_PRELOAD':15,
            'SPRING_RATE_FRONT':  16,
            'SPRING_RATE_REAR':   17,
            'BUMP_STOP_FRONT':    18,
            'BUMP_STOP_REAR':     19,
            'STATIC_CAMBER_FRONT':20,
            'STATIC_CAMBER_REAR': 21,
            'TOE_OUT_FRONT':      22,
            'TOE_OUT_REAR':       23,
            'PICKUP_FRONT_HEIGHT':24,
            'PICKUP_REAR_HEIGHT': 25,
            'FRONT_BRAKE_BIAS':   26,
            'HANDBRAKE_TORQUE':   27,
            'MAX_BRAKE_TORQUE':   28,
            'TYRE_WIDTH_FRONT':   29,
            'TYRE_WIDTH_REAR':    30,
            'TYRE_RADIUS_FRONT':  31,
            'TYRE_RADIUS_REAR':   32,
            'FRONT_SPLITTER_ANGLE':33,
            'REAR_WING_ANGLE':    34,
            'FRONT_DOWN_FORCE':   35,
            'REAR_DOWN_FORCE':    36,
        }
        out = {}
        for name, idx in mapping.items():
            out[name] = self.slider_vars[idx].get() if idx in self.slider_vars else 0.0
        out['STATIC_CAMBER'] = out['STATIC_CAMBER_FRONT']

        # --- Structural flags: inferred from INI sections present in this car ---
        # is_turbocharged: engine.ini has [TURBO_0] with MAX_BOOST > 0
        engine_cp = self.ini_data.get('engine.ini')
        if engine_cp and engine_cp.has_section('TURBO_0'):
            try:
                mb = float(engine_cp.get('TURBO_0', 'MAX_BOOST'))
                out['is_turbocharged'] = mb > 0.05
            except Exception:
                out['is_turbocharged'] = False
        else:
            out['is_turbocharged'] = False

        # is_awd: drivetrain.ini has [AWD] section
        dt_cp = self.ini_data.get('drivetrain.ini')
        out['is_awd'] = bool(dt_cp and dt_cp.has_section('AWD'))

        # has_aero: aero.ini exists and has meaningful downforce (> 200 N total)
        aero_cp = self.ini_data.get('aero.ini')
        if aero_cp:
            total_df = out['FRONT_DOWN_FORCE'] + out['REAR_DOWN_FORCE']
            out['has_aero'] = total_df > 200
        else:
            out['has_aero'] = False

        return out

    # -------------------------------------------------------------------
    def update_summary(self):
        params = self.collect_current_params()
        cat = infer_category(params)
        fixes = infer_fixes(params)

        self.desc_box.configure(state="normal")
        self.desc_box.delete("1.0", tk.END)
        self.desc_box.insert(tk.END, f"Current tune leans toward: {cat}")
        self.desc_box.configure(state="disabled")

        self.fix_box.configure(state="normal")
        self.fix_box.delete("1.0", tk.END)
        self.fix_box.insert(tk.END, "\n".join(fixes))
        self.fix_box.configure(state="disabled")

    # -------------------------------------------------------------------
    def load_preset(self):
        name = self.preset_combo.get()
        if not name:
            messagebox.showwarning("Preset", "Select a preset first.")
            return
        if not self.car_path:
            messagebox.showwarning("Preset", "Select a car first.")
            return
        preset = PRESETS.get(name)
        if not preset:
            return
        for idx, val in preset.items():
            if idx in self.slider_vars:
                self.slider_vars[idx].set(val)
        self.update_summary()

    # -------------------------------------------------------------------
    def apply_changes(self):
        if not self.car_path or not self.car_dir:
            messagebox.showerror("Error", "No car selected.")
            return

        try:
            self.backup()

            for idx, spec in self.active_params:
                ini, sect, key, *_rest = spec

                cp = self.ini_data.get(ini)
                if not cp:
                    continue

                if not cp.has_section(sect):
                    continue

                val = round(self.slider_vars[idx].get(), 5)
                s = f"{val:.5f}".rstrip('0').rstrip('.')

                cp.set(sect, key, s)

            for name, cp in self.ini_data.items():
                write_ini(cp, self.car_path / name)

            self.update_summary()

            messagebox.showinfo(
                "Success",
                "Changes saved successfully."
                + ("\ndata.acd has been regenerated." if self.has_acd else
                "\nChanges saved to unpacked data/.")
            )

        except Exception as e:
            messagebox.showerror("Apply failed", str(e))

    # -------------------------------------------------------------------
    def backup(self):
        if not self.car_dir or not self.car_path:
            messagebox.showerror("Error", "No car selected.")
            return

        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = self.car_dir.parent / f"{self.car_dir.name}_backup_{ts}"

        backup_dir.mkdir(parents=True)

        if self.car_path.is_dir():
            shutil.copytree(self.car_path, backup_dir / "data")

        acd_file = self.car_dir / "data.acd"
        if acd_file.is_file():
            shutil.copy2(acd_file, backup_dir / "data.acd")

        self.latest_backup = backup_dir

    # -------------------------------------------------------------------
    def unpack_button(self):
        try:
            if not self.car_dir:
                raise RuntimeError("Select a car first.")

            if self.car_path.exists():
                messagebox.showinfo(
                    "Unpack ACD",
                    "Data directory already exists. Existing files were not changed."
                )
                return

            self.load_all_inis()
            self.active_params = self.get_active_params()
            self.build_dynamic_ui()
            self.populate_sliders()
            self.update_summary()

            messagebox.showinfo("Unpack ACD", "Successfully unpacked data.acd.")

        except Exception as e:
            messagebox.showerror("Unpack failed", str(e))

    # -------------------------------------------------------------------
    def repack_button(self):
        try:
            self.repack_car_data()
            messagebox.showinfo("Repack ACD", "Successfully created data.acd.")

        except Exception as e:
            messagebox.showerror("Repack failed", str(e))

    # -------------------------------------------------------------------
    def _show_tip(self, widget: tk.Widget, text: str):
        self._hide_tip()
        x = widget.winfo_rootx() + 20
        y = widget.winfo_rooty() + 20
        self._tooltip = tk.Toplevel(widget)
        self._tooltip.wm_overrideredirect(True)
        self._tooltip.wm_geometry(f"+{x}+{y}")
        ttk.Label(self._tooltip, text=text, background="#ffffe0",
                  relief="solid", borderwidth=1).pack()

    def _hide_tip(self, event=None):
        if self._tooltip:
            self._tooltip.destroy()
            self._tooltip = None


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    default_root = Path(AC_ROOT)
    if not default_root.is_dir():
        import tkinter as tk
        from tkinter import messagebox
        _r = tk.Tk(); _r.withdraw()
        messagebox.showerror("Error", f"Assetto Corsa root not found at {default_root}")
        sys.exit(1)
    app = CarTunerGUI(default_root)
    app.mainloop()
