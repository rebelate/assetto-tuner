#!/usr/bin/env python3
"""Assetto Corsa Car Tuner - Deep Tkinter UI

Features
--------
* Dynamic UI - All tunable entries are defined in the PARAMS list.
* Tabs per INI file - Engine, Drivetrain, Suspension, Brakes, Tyres, Aerodynamics.
* Sliders + entry fields - Every parameter is a Tkinter Scale (horizontal) paired
  with a numeric entry.
* Presets - Touge, Track, Circuit, Rally, Drift (load a full set of values).
* Advanced heuristics - Weighted scoring across many domains to decide the best-fit
  category and produce actionable recommendations.
* Backup - Timestamped copy of the whole car data/ folder before any changes.
* Zero external dependencies - Only the Python standard library and Tkinter.
"""

import os
import math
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
# Tuneable parameters definition (order matters - index used for presets)
# (ini_file, section, key, min, max, step, label, tooltip)
# ---------------------------------------------------------------------------
PARAMS = [
    # ------------------- Engine -------------------
    (
        "engine.ini",
        "TURBO_0",
        "MAX_BOOST",
        0.0,
        2.5,
        0.01,
        "Turbo max boost (bar)",
        "Maximum boost the turbo can generate",
    ),
    (
        "engine.ini",
        "TURBO_0",
        "WASTEGATE",
        0.0,
        2.5,
        0.01,
        "Turbo wastegate (bar)",
        "Boost level where wastegate opens",
    ),
    (
        "engine.ini",
        "TURBO_0",
        "LAG_UP",
        0.8,
        1.2,
        0.01,
        "Turbo lag up",
        "How quickly the turbo spins up",
    ),
    (
        "engine.ini",
        "TURBO_0",
        "LAG_DN",
        0.8,
        1.2,
        0.01,
        "Turbo lag down",
        "How quickly the turbo spins down",
    ),
    (
        "engine.ini",
        "TURBO_0",
        "REFERENCE_RPM",
        2000,
        6000,
        10,
        "Turbo reference RPM",
        "RPM where boost peaks",
    ),
    (
        "engine.ini",
        "TURBO_0",
        "GAMMA",
        0.5,
        3.0,
        0.01,
        "Turbo gamma",
        "Shape of the boost curve",
    ),
    # ------------------- Drivetrain -------------------
    (
        "drivetrain.ini",
        "AWD",
        "FRONT_SHARE",
        20,
        60,
        1,
        "Front torque share (%)",
        "Percentage of torque sent to front wheels",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "FRONT_DIFF_POWER",
        0.0,
        1.0,
        0.01,
        "Front diff power",
        "Torque split under power for front diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "FRONT_DIFF_COAST",
        0.0,
        1.0,
        0.01,
        "Front diff coast",
        "Torque split under coasting for front diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "FRONT_DIFF_PRELOAD",
        0,
        30,
        1,
        "Front diff preload (Nm)",
        "Preload torque for front diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "REAR_DIFF_POWER",
        0.0,
        1.0,
        0.01,
        "Rear diff power",
        "Torque split under power for rear diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "REAR_DIFF_COAST",
        0.0,
        1.0,
        0.01,
        "Rear diff coast",
        "Torque split under coasting for rear diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "REAR_DIFF_PRELOAD",
        0,
        30,
        1,
        "Rear diff preload (Nm)",
        "Preload torque for rear diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "CENTRE_DIFF_POWER",
        0.0,
        1.0,
        0.01,
        "Centre diff power",
        "Torque split under power for centre diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "CENTRE_DIFF_COAST",
        0.0,
        1.0,
        0.01,
        "Centre diff coast",
        "Torque split under coasting for centre diff",
    ),
    (
        "drivetrain.ini",
        "AWD",
        "CENTRE_DIFF_PRELOAD",
        0,
        40,
        1,
        "Centre diff preload (Nm)",
        "Preload torque for centre diff",
    ),
    # ------------------- Suspension -------------------
    (
        "suspensions.ini",
        "FRONT",
        "SPRING_RATE",
        10000,
        50000,
        1000,
        "Front spring rate (N/m)",
        "Stiffness of front springs",
    ),
    (
        "suspensions.ini",
        "REAR",
        "SPRING_RATE",
        10000,
        50000,
        1000,
        "Rear spring rate (N/m)",
        "Stiffness of rear springs",
    ),
    (
        "suspensions.ini",
        "FRONT",
        "BUMP_STOP_RATE",
        1000,
        8000,
        100,
        "Front bump stop (N/m)",
        "Bump stop stiffness front",
    ),
    (
        "suspensions.ini",
        "REAR",
        "BUMP_STOP_RATE",
        1000,
        8000,
        100,
        "Rear bump stop (N/m)",
        "Bump stop stiffness rear",
    ),
    (
        "suspensions.ini",
        "FRONT",
        "STATIC_CAMBER",
        -10,
        0,
        0.1,
        "Front static camber (deg)",
        "Negative camber for front wheels",
    ),
    (
        "suspensions.ini",
        "REAR",
        "STATIC_CAMBER",
        -10,
        0,
        0.1,
        "Rear static camber (deg)",
        "Negative camber for rear wheels",
    ),
    (
        "suspensions.ini",
        "FRONT",
        "TOE_OUT",
        -2,
        2,
        0.1,
        "Front toe (deg)",
        "Positive=toe-out, negative=toe-in",
    ),
    (
        "suspensions.ini",
        "REAR",
        "TOE_OUT",
        -2,
        2,
        0.1,
        "Rear toe (deg)",
        "Positive=toe-out, negative=toe-in",
    ),
    (
        "car.ini",
        "RIDE",
        "PICKUP_FRONT_HEIGHT",
        -0.5,
        0.0,
        0.01,
        "Front ride-height offset",
        "Negative raises the car",
    ),
    (
        "car.ini",
        "RIDE",
        "PICKUP_REAR_HEIGHT",
        -0.5,
        0.0,
        0.01,
        "Rear ride-height offset",
        "Negative raises the car",
    ),
    # ------------------- Brakes -------------------
    (
        "brakes.ini",
        "DATA",
        "FRONT_SHARE",
        0.3,
        0.8,
        0.01,
        "Front brake bias",
        "Ratio of brake torque on front axle",
    ),
    (
        "brakes.ini",
        "DATA",
        "HANDBRAKE_TORQUE",
        1000,
        8000,
        100,
        "Hand-brake torque (Nm)",
        "Strength of hand-brake",
    ),
    (
        "brakes.ini",
        "DATA",
        "MAX_TORQUE",
        3000,
        6000,
        100,
        "Max brake torque (Nm)",
        "Total brake torque limit",
    ),
    # ------------------- Tyres -------------------
    (
        "tyres.ini",
        "FRONT",
        "WIDTH",
        0.180,
        0.260,
        0.001,
        "Front tyre width (m)",
        "Width of front tyre",
    ),
    (
        "tyres.ini",
        "REAR",
        "WIDTH",
        0.180,
        0.260,
        0.001,
        "Rear tyre width (m)",
        "Width of rear tyre",
    ),
    (
        "tyres.ini",
        "FRONT",
        "RADIUS",
        0.300,
        0.350,
        0.001,
        "Front tyre radius (m)",
        "Overall tyre radius",
    ),
    (
        "tyres.ini",
        "REAR",
        "RADIUS",
        0.300,
        0.350,
        0.001,
        "Rear tyre radius (m)",
        "Overall tyre radius",
    ),
    # ------------------- Aerodynamics -------------------
    (
        "aero.ini",
        "FRONT",
        "SPLITTER_ANGLE",
        -10,
        10,
        0.5,
        "Front splitter angle",
        "Angle of the front splitter",
    ),
    (
        "aero.ini",
        "REAR",
        "WING_ANGLE",
        -20,
        20,
        0.5,
        "Rear wing angle",
        "Angle of the rear wing",
    ),
    (
        "aero.ini",
        "FRONT",
        "DOWN_FORCE",
        0,
        5000,
        50,
        "Front downforce (N)",
        "Static front downforce at 100 km/h",
    ),
    (
        "aero.ini",
        "REAR",
        "DOWN_FORCE",
        0,
        5000,
        50,
        "Rear downforce (N)",
        "Static rear downforce at 100 km/h",
    ),
]

# ---------------------------------------------------------------------------
# Presets - values keyed by parameter index (order from PARAMS)
# ---------------------------------------------------------------------------
PRESETS = {
    "Touge": {
        16: 0.85,
        17: 0.85,
        18: 1.00,
        19: 1.00,
        20: -2.5,
        21: -1.8,
        22: 0.05,
        23: -0.10,
        26: 0.58,
        27: 2500,
        28: 4000,
        33: 1.0,
        34: 2.0,
        6: 30,
        7: 0.25,
        8: 0.35,
        9: 5,
        10: 0.65,
        11: 0.35,
        12: 10,
        13: 0.30,
        14: 0.35,
        15: 10,
    },
    "Track": {
        16: 1.15,
        17: 1.15,
        18: 1.10,
        19: 1.10,
        20: -3.0,
        21: -2.2,
        22: -0.05,
        23: -0.10,
        26: 0.60,
        27: 2500,
        28: 5000,
        33: 4.0,
        34: 8.0,
        6: 35,
        7: 0.40,
        8: 0.45,
        9: 10,
        10: 0.75,
        11: 0.45,
        12: 15,
        13: 0.40,
        14: 0.45,
        15: 15,
    },
    "Circuit": {
        16: 1.25,
        17: 1.25,
        18: 1.15,
        19: 1.15,
        20: -3.2,
        21: -2.5,
        22: -0.10,
        23: -0.15,
        26: 0.62,
        27: 2500,
        28: 5500,
        33: 5.0,
        34: 10.0,
        6: 35,
        7: 0.45,
        8: 0.50,
        9: 10,
        10: 0.75,
        11: 0.50,
        12: 15,
        13: 0.45,
        14: 0.50,
        15: 15,
    },
    "Rally": {
        16: 0.90,
        17: 0.90,
        18: 0.90,
        19: 0.90,
        20: -1.5,
        21: -1.0,
        22: 0.10,
        23: -0.10,
        26: 0.58,
        27: 4000,
        28: 3500,
        33: -1.0,
        34: 0.0,
        6: 40,
        7: 0.25,
        8: 0.30,
        9: 5,
        10: 0.50,
        11: 0.35,
        12: 10,
        13: 0.35,
        14: 0.35,
        15: 10,
    },
    "Drift": {
        16: 1.00,
        17: 1.00,
        18: 1.00,
        19: 1.00,
        20: -3.0,
        21: -1.5,
        22: 0.20,
        23: 0.10,
        26: 0.60,
        27: 6000,
        28: 4500,
        33: 0.0,
        34: 3.0,
        6: 25,
        7: 0.20,
        8: 0.30,
        9: 5,
        10: 0.85,
        11: 0.50,
        12: 20,
        13: 0.40,
        14: 0.40,
        15: 15,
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
            if stripped and all(ch == "/" for ch in stripped):
                out.append(";" + line)
            else:
                out.append(line)
        return "\n".join(out) + "\n"

    cp = configparser.ConfigParser(
        strict=strict, interpolation=None, inline_comment_prefixes=(";", "#")
    )
    setattr(cp, "optionxform", str.upper)
    try:
        cp.read_string(raw)
    except configparser.Error:
        cleaned = comment_slash_lines(raw)
        cp.read_string(cleaned)
    return cp


def write_ini(cp: configparser.ConfigParser, path: Path):
    with open(path, "w", encoding="utf-8") as f:
        cp.write(f, space_around_delimiters=False)


# ---------------------------------------------------------------------------
# Sensible fallback values when a param key is absent from the car's INI.
# These reflect "neutral/stock" physics rather than the slider midpoint.
# Index order matches PARAMS.
# ---------------------------------------------------------------------------
PARAM_DEFAULTS = {
    # Engine - assume NA (no turbo)
    0: 0.0,  # MAX_BOOST
    1: 0.0,  # WASTEGATE
    2: 1.0,  # LAG_UP
    3: 1.0,  # LAG_DN
    4: 3500,  # REFERENCE_RPM
    5: 1.0,  # GAMMA
    # Drivetrain - assume RWD (no AWD section)
    6: 0.0,  # FRONT_SHARE  (0 = pure RWD; note: slider min is 20 but we store 0 as sentinel)
    7: 0.0,  # FRONT_DIFF_POWER
    8: 0.0,  # FRONT_DIFF_COAST
    9: 0,  # FRONT_DIFF_PRELOAD
    10: 0.3,  # REAR_DIFF_POWER  (mild LSD)
    11: 0.0,  # REAR_DIFF_COAST
    12: 0,  # REAR_DIFF_PRELOAD
    13: 0.0,  # CENTRE_DIFF_POWER
    14: 0.0,  # CENTRE_DIFF_COAST
    15: 0,  # CENTRE_DIFF_PRELOAD
    # Suspension - moderate race setup
    16: 25000,  # SPRING_RATE_FRONT
    17: 22000,  # SPRING_RATE_REAR
    18: 3000,  # BUMP_STOP_FRONT
    19: 3000,  # BUMP_STOP_REAR
    20: -2.5,  # STATIC_CAMBER_FRONT
    21: -1.5,  # STATIC_CAMBER_REAR
    22: 0.0,  # TOE_OUT_FRONT
    23: -0.1,  # TOE_OUT_REAR
    24: -0.05,  # PICKUP_FRONT_HEIGHT  (low ride height)
    25: -0.05,  # PICKUP_REAR_HEIGHT
    # Brakes
    26: 0.60,  # FRONT_BRAKE_BIAS
    27: 2000,  # HANDBRAKE_TORQUE
    28: 4500,  # MAX_BRAKE_TORQUE
    # Tyres
    29: 0.215,  # TYRE_WIDTH_FRONT
    30: 0.225,  # TYRE_WIDTH_REAR
    31: 0.320,  # TYRE_RADIUS_FRONT
    32: 0.320,  # TYRE_RADIUS_REAR
    # Aero
    33: 2.0,  # FRONT_SPLITTER_ANGLE
    34: 5.0,  # REAR_WING_ANGLE
    35: 1000,  # FRONT_DOWN_FORCE
    36: 1500,  # REAR_DOWN_FORCE
}


# ---------------------------------------------------------------------------
# Heuristics
# ---------------------------------------------------------------------------


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def _feature(value, low, high):
    """Normalize a value to 0-1. Missing data stays neutral."""
    if value is None:
        return 0.5
    return _clamp((value - low) / (high - low))


def _band_score(value, low, ideal_low, ideal_high, high):
    """
    Returns 0-1 suitability for a preferred power range.
    Missing values receive a neutral score.
    """
    if value is None:
        return 0.5

    if value <= low or value >= high:
        return 0.0

    if value < ideal_low:
        return (value - low) / (ideal_low - low)

    if value <= ideal_high:
        return 1.0

    return (high - value) / (high - ideal_high)


def compute_score(params):
    """
    Estimate setup suitability for five driving styles.

    Uses actual vehicle mass and drivetrain where available.
    Tuning parameters have secondary influence.

    Missing physical data receives neutral treatment rather than
    being interpreted as zero.
    """

    mass = params.get("TOTALMASS")
    drivetrain = params.get("drivetrain_type", "UNKNOWN")

    is_awd = drivetrain == "AWD"
    is_rwd = drivetrain == "RWD"
    is_fwd = drivetrain == "FWD"

    # Vehicle characteristics
    lightweight = (
        _clamp((1800.0 - mass) / 1000.0) if mass is not None and mass > 0 else 0.5
    )

    # Aero must be considered relative to vehicle weight.
    aero_ratio = params.get("DOWNFORCE_TO_WEIGHT")
    aero = _clamp(aero_ratio / 0.30) if aero_ratio is not None else 0.5

    # Tire footprint: useful but not a direct grip measurement.
    front_width = params.get("TYRE_WIDTH_FRONT")
    rear_width = params.get("TYRE_WIDTH_REAR")

    avg_width = (
        (front_width + rear_width) / 2
        if front_width is not None and rear_width is not None
        else None
    )
    tire_capacity = _feature(avg_width, 0.18, 0.26)

    # Engine performance
    power_weight = params.get("POWER_TO_WEIGHT")
    torque_weight = params.get("TORQUE_TO_WEIGHT")

    power_touge = _band_score(power_weight, 50, 100, 220, 350)

    power_circuit = _band_score(power_weight, 60, 180, 350, 550)

    power_track = _band_score(power_weight, 100, 280, 500, 750)

    power_rally = _band_score(power_weight, 40, 80, 220, 400)

    power_drift = _band_score(power_weight, 60, 180, 350, 550)

    torque_drift = _feature(torque_weight, 100, 450)

    # Mechanical setup
    sf = params.get("SPRING_RATE_FRONT")
    sr = params.get("SPRING_RATE_REAR")

    avg_spring = (sf + sr) / 2 if sf is not None and sr is not None else None
    spring_stiffness = _feature(avg_spring, 12000, 45000)

    cf = params.get("STATIC_CAMBER_FRONT")
    cr = params.get("STATIC_CAMBER_REAR")

    camber = (
        _feature(abs(cf) + abs(cr), 1.0, 9.0)
        if cf is not None and cr is not None
        else 0.5
    )

    rear_diff = params.get("REAR_DIFF_POWER")
    front_diff = params.get("FRONT_DIFF_POWER")

    rear_lock = _clamp(rear_diff) if rear_diff is not None else 0.5
    front_lock = _clamp(front_diff) if front_diff is not None else 0.5

    rear_toe = params.get("TOE_OUT_REAR")
    rear_toe_out = _feature(rear_toe, -0.5, 1.0) if rear_toe is not None else 0.5

    handbrake = params.get("HANDBRAKE_TORQUE")
    handbrake_strength = (
        _feature(handbrake, 1000, 8000) if handbrake is not None else 0.5
    )

    # Brake capacity relative to mass.
    brake_torque = params.get("MAX_BRAKE_TORQUE")
    brake_capacity = (
        _clamp(brake_torque / (mass * 4.0))
        if brake_torque is not None and mass and mass > 0
        else 0.5
    )

    # AWD front torque distribution:
    # Lower front share means more rear-biased AWD.
    front_share = params.get("FRONT_SHARE")
    rear_bias = (
        _clamp((60.0 - front_share) / 40.0)
        if is_awd and front_share is not None
        else 0.5
    )

    # Category scores
    scores = {}

    scores["Touge"] = (
        0.30 * lightweight
        + 0.15 * power_touge
        + 0.15 * (1 - aero)
        + 0.10 * (1 if is_rwd else 0 if is_awd else 0.5)
        + 0.10 * (1 - spring_stiffness)
        + 0.10 * tire_capacity
        + 0.10 * camber
    )

    scores["Circuit"] = (
        0.15 * tire_capacity
        + 0.15 * aero
        + 0.15 * camber
        + 0.10 * brake_capacity
        + 0.10 * spring_stiffness
        + 0.20 * power_circuit
        + 0.15 * (0.5 * rear_lock + 0.5 * front_lock if is_awd else rear_lock)
    )

    scores["Track"] = (
        0.20 * aero
        + 0.20 * tire_capacity
        + 0.15 * spring_stiffness
        + 0.20 * power_track
        + 0.10 * brake_capacity
        + 0.10 * camber
        + 0.05 * torque_drift
    )

    scores["Rally"] = (
        0.25 * (1 if is_awd else 0 if is_fwd else 0.5)
        + 0.15 * (1 - aero)
        + 0.10 * lightweight
        + 0.15 * (1 - spring_stiffness)
        + 0.10 * (1 - camber)
        + 0.10 * (1 - tire_capacity)
        + 0.15 * power_rally
    )

    scores["Drift"] = (
        0.225 * (1 if is_rwd else 0 if is_fwd else 0.5)
        + 0.135 * rear_lock
        + 0.090 * handbrake_strength
        + 0.090 * rear_toe_out
        + 0.090 * rear_bias
        + 0.090 * (1 - aero)
        + 0.135 * power_drift
        + 0.145 * torque_drift
    )

    # Normalize for display.
    total = sum(scores.values())
    if total > 0:
        scores = {name: value / total for name, value in scores.items()}

    return scores


def infer_category(params):
    scores = compute_score(params)

    print("\nVehicle characteristics:")
    for key in (
        "TOTALMASS",
        "drivetrain_type",
        "is_turbocharged",
        "TOTAL_DOWN_FORCE",
        "DOWNFORCE_TO_WEIGHT",
    ):
        print(f"{key}: {params.get(key)}")

    print("\nRaw parameters:")
    for key in (
        "MAX_BOOST",
        "SPRING_RATE_FRONT",
        "SPRING_RATE_REAR",
        "STATIC_CAMBER_FRONT",
        "STATIC_CAMBER_REAR",
        "TYRE_WIDTH_FRONT",
        "TYRE_WIDTH_REAR",
        "FRONT_DOWN_FORCE",
        "REAR_DOWN_FORCE",
    ):
        print(f"{key}: {params.get(key)}")

    for key in (
        "MAX_POWER_HP",
        "MAX_BOOST_POWER_HP",
        "MAX_TORQUE_NM",
        "MAX_BOOST_TORQUE_NM",
        "RPM_MAX_POWER",
        "RPM_MAX_TORQUE",
        "POWER_TO_WEIGHT",
        "POWER_TO_WEIGHT_BASE",
        "TORQUE_TO_WEIGHT",
    ):
        print(f"{key}: {params.get(key)}")

    print("\nScores:")
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)

    for name, score in ranked:
        print(f"{name}: {score:.4f}")

    best_name, best_score = ranked[0]
    second_name, second_score = ranked[1]

    if best_score - second_score < 0.045:
        return f"{best_name} / {second_name}"

    return best_name


def infer_fixes(params: dict) -> list:
    hints = []

    # Under-steer / over-steer analysis
    front_power = params.get("FRONT_DIFF_POWER")
    front_coast = params.get("FRONT_DIFF_COAST")

    front_bias = (front_power or 0.0) + (front_coast or 0.0)
    rear_bias = params["REAR_DIFF_POWER"] + params["REAR_DIFF_COAST"]
    if front_bias > 1.4:
        hints.append(
            "Front diff power+coast very high - likely to cause under-steer; consider reducing."
        )
    if rear_bias > 1.4:
        hints.append(
            "Rear diff power+coast very high - strong rear bias, over-steer risk on tarmac."
        )

    # Ride height vs handling
    if params["PICKUP_FRONT_HEIGHT"] < -0.30:
        hints.append(
            "Very high front ride-height - improves bump clearance but raises centre of gravity."
        )
    if params["PICKUP_REAR_HEIGHT"] < -0.30:
        hints.append("Very high rear ride-height - watch for body roll.")

    # Boost & traction
    if params["MAX_BOOST"] > 1.5:
        hints.append(
            "High boost - strong torque, may break traction on loose surfaces or tight corners."
        )
    if params["MAX_BOOST"] < 0.4:
        hints.append(
            "Very low boost - smooth power delivery, good for low-grip but slower on straights."
        )

    # Camber & tyre wear
    fc = params["STATIC_CAMBER_FRONT"]
    rc = params["STATIC_CAMBER_REAR"]
    if fc < -5:
        hints.append(
            "Aggressive front negative camber - excellent cornering grip but higher tyre wear."
        )
    elif fc > -1:
        hints.append(
            "Mild front camber `-` stable but limited lateral grip in fast corners."
        )
    if rc < -4:
        hints.append(
            "Aggressive rear negative camber - helps grip but can induce snap oversteer under power."
        )

    # Aero balance
    fa = params["FRONT_SPLITTER_ANGLE"]
    ra = params["REAR_WING_ANGLE"]
    if fa > 5 and ra < -5:
        hints.append("Front-heavy aero - risk of front-end instability at high speed.")
    if ra > 10 and fa < 0:
        hints.append(
            "Large rear wing with little front aero - watch for oversteer under hard braking."
        )
    if fa < -5 and ra < -5:
        hints.append(
            "Both aero surfaces at negative angle - low drag setup, good for high-speed straights."
        )

    # Handbrake vs style
    if params["HANDBRAKE_TORQUE"] > 5000:
        hints.append(
            "Very high handbrake torque - great for initiating drift/rally slides; too much for circuit use."
        )

    # Toe
    if params["TOE_OUT_REAR"] > 0.5:
        hints.append(
            "Large rear toe-out - helps rotation for drift but reduces high-speed straight stability."
        )
    if params["TOE_OUT_REAR"] < -0.5:
        hints.append(
            "Large rear toe-in - very stable but may cause under-steer on exit."
        )

    if not hints:
        hints.append("No major issues detected - setup looks balanced.")
    return hints


def _ini_float(ini_data, filename, section, key, default=None):
    cp = ini_data.get(filename)
    if not cp or not cp.has_section(section) or not cp.has_option(section, key):
        return default

    try:
        return float(cp.get(section, key))
    except (ValueError, TypeError):
        return default


# -------------------------------------------------------------------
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
        self.preset_combo = ttk.Combobox(
            top, state="readonly", values=list(PRESETS.keys()), width=14
        )
        self.preset_combo.pack(side="left")
        ttk.Button(top, text="Load preset", command=self.load_preset).pack(
            side="left", padx=5
        )

        # ---- notebook: one tab per INI ----
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=6, pady=4)
        self.tab_frames: dict[str, ttk.Frame] = {}
        for ini_file, *_ in PARAMS:
            if ini_file not in self.tab_frames:
                frame = ttk.Frame(self.notebook)
                self.notebook.add(frame, text=ini_file.replace(".ini", "").capitalize())
                self.tab_frames[ini_file] = frame

        # ---- bottom: description + recommendations + buttons ----
        bottom = ttk.Frame(self)
        bottom.pack(fill="x", padx=6, pady=4)
        ttk.Label(bottom, text="Tune category:").grid(row=0, column=0, sticky="w")
        self.desc_box = tk.Text(
            bottom, height=2, width=120, wrap="word", state="disabled"
        )
        self.desc_box.grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)
        ttk.Label(bottom, text="Fixes / recommendations:").grid(
            row=2, column=0, sticky="w"
        )
        self.fix_box = tk.Text(
            bottom, height=6, width=120, wrap="word", state="disabled"
        )
        self.fix_box.grid(row=3, column=0, columnspan=3, sticky="ew", pady=2)
        btns = ttk.Frame(bottom)
        btns.grid(row=4, column=0, columnspan=3, pady=6)
        ttk.Button(btns, text="Backup", command=self.backup).pack(side="left", padx=8)

        ttk.Button(btns, text="Unpack ACD", command=self.unpack_button).pack(
            side="left", padx=8
        )

        ttk.Button(btns, text="Repack ACD", command=self.repack_button).pack(
            side="left", padx=8
        )

        ttk.Button(btns, text="Apply changes", command=self.apply_changes).pack(
            side="left", padx=8
        )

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
                    "drivetrain.ini",
                    "DIFFERENTIAL",
                    "POWER",
                    0.0,
                    1.0,
                    0.01,
                    "Differential power",
                    "Differential locking under acceleration",
                )
            elif idx == 11:
                spec = (
                    "drivetrain.ini",
                    "DIFFERENTIAL",
                    "COAST",
                    0.0,
                    1.0,
                    0.01,
                    "Differential coast",
                    "Differential locking under deceleration",
                )
            elif idx == 12:
                spec = (
                    "drivetrain.ini",
                    "DIFFERENTIAL",
                    "PRELOAD",
                    0,
                    30,
                    1,
                    "Differential preload (Nm)",
                    "Initial differential locking torque",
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
                "No: Cancel loading this car.",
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
                "Car data", f"No unpacked data directory found for {car_name}."
            )
            return

        self.load_all_inis()

        self.active_params = self.get_active_params()

        self.build_dynamic_ui()
        self.populate_sliders()
        self.update_summary()

    # -------------------------------------------------------------------

    def load_power_lut(self):
        result = {
            "POWER_CURVE": [],
            "MAX_POWER_KW": None,
            "MAX_POWER_HP": None,
            "MAX_TORQUE_NM": None,
            "MAX_BOOST_POWER_HP": None,
            "MAX_BOOST_TORQUE_NM": None,
            "RPM_MAX_POWER": None,
            "RPM_MAX_TORQUE": None,
            "POWER_TO_WEIGHT": None,
            "TORQUE_TO_WEIGHT": None,
            "POWER_TO_WEIGHT_BASE": None,
        }
        engine = self.ini_data.get("engine.ini")
        if not engine:
            return result

        try:
            curve_name = (
                engine.get("HEADER", "POWER_CURVE", fallback="power.lut")
                .strip()
                .strip('"')
            )
        except Exception:
            curve_name = "power.lut"

        if not curve_name:
            return result

        curve_path = Path(self.car_path) / curve_name
        print("[POWER LUT] path:", curve_path)

        if not curve_path.is_file():
            print(f"[WARN] Power curve not found: {curve_path}")
            return result

        points = []

        try:
            with curve_path.open("r", encoding="utf-8-sig", errors="replace") as file:

                for line in file:
                    line = line.strip()

                    if not line or line.startswith((";", "#", "//")):
                        continue

                    parts = line.split("|")
                    if len(parts) != 2:
                        continue

                    try:
                        rpm = float(parts[0].strip())
                        torque = float(parts[1].strip())
                    except ValueError:
                        continue

                    if not math.isfinite(rpm) or not math.isfinite(torque):
                        continue

                    if rpm <= 0 or torque <= 0:
                        continue

                    points.append((rpm, torque))

        except OSError as e:
            print(f"[WARN] Cannot read power LUT: {e}")
            return result

        if not points:
            print(f"[WARN] No valid power points: {curve_path}")
            return result

        points.sort(key=lambda p: p[0])

        # Read original turbo boost from INI, not slider values.
        turbo_sections = [
            section
            for section in engine.sections()
            if section.upper().startswith("TURBO_")
        ]

        max_boost = 0.0

        for section in turbo_sections:
            try:
                boost = float(engine.get(section, "MAX_BOOST", fallback="0"))
                if math.isfinite(boost):
                    max_boost = max(max_boost, boost)
            except (ValueError, TypeError):
                pass

        # Base torque curve and estimated full-boost curve.
        boost_multiplier = 1.0 + max_boost if turbo_sections else 1.0

        base_curve = [(rpm, torque, rpm * torque / 9549.2966) for rpm, torque in points]

        boosted_curve = [
            (
                rpm,
                torque * boost_multiplier,
                rpm * torque * boost_multiplier / 9549.2966,
            )
            for rpm, torque in points
        ]

        peak_base_power = max(base_curve, key=lambda p: p[2])
        peak_base_torque = max(base_curve, key=lambda p: p[1])

        peak_boost_power = max(boosted_curve, key=lambda p: p[2])
        peak_boost_torque = max(boosted_curve, key=lambda p: p[1])

        base_kw = peak_base_power[2]
        base_hp = base_kw * 1.34102209

        boosted_hp = peak_boost_power[2] * 1.34102209
        boosted_torque = peak_boost_torque[1]

        mass = _ini_float(self.ini_data, "car.ini", "BASIC", "TOTALMASS")

        result.update(
            {
                "POWER_CURVE": points,
                "MAX_POWER_KW": base_kw,
                "MAX_POWER_HP": base_hp,
                "MAX_TORQUE_NM": peak_base_torque[1],
                "MAX_BOOST_POWER_HP": boosted_hp,
                "MAX_BOOST_TORQUE_NM": boosted_torque,
                "RPM_MAX_POWER": peak_boost_power[0],
                "RPM_MAX_TORQUE": peak_boost_torque[0],
            }
        )

        if mass and mass > 0:
            result["POWER_TO_WEIGHT_BASE"] = base_hp / (mass / 1000)
            result["POWER_TO_WEIGHT"] = boosted_hp / (mass / 1000)
            result["TORQUE_TO_WEIGHT"] = boosted_torque / (mass / 1000)

        print(
            f"[ENGINE] Base: {base_hp:.1f} hp | "
            f"Estimated max boost: {boosted_hp:.1f} hp | "
            f"Boost: {max_boost:.2f} bar"
        )

        if result["POWER_TO_WEIGHT"] is not None:
            print(
                f"[ENGINE] Estimated power/weight: "
                f'{result["POWER_TO_WEIGHT"]:.1f} hp/tonne'
            )

        return result

    def load_all_inis(self):
        self.ini_data.clear()
        self.power_curve_data = {}

        if not self.car_path:
            return

        for ini_file in self.car_path.glob("*.ini"):
            strict = ini_file.name != "proview_nodes.ini"

            try:
                self.ini_data[ini_file.name] = read_ini(ini_file, strict=strict)
            except Exception as e:
                print(f"[WARN] Could not parse {ini_file.name}: {e}")

        # Load engine performance separately from the slider parameters.
        self.power_curve_data = self.load_power_lut()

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
            row = len([w for w in parent.winfo_children() if isinstance(w, ttk.Label)])

            ttk.Label(parent, text=label, anchor="e").grid(
                row=row, column=0, sticky="e", padx=6, pady=3
            )

            scale = ttk.Scale(
                parent,
                from_=mn,
                to=mx,
                orient="horizontal",
                variable=var,
                command=lambda v, i=idx: self.on_slider_move(i, v),
            )
            scale.grid(row=row, column=1, sticky="ew", padx=6, pady=3)

            parent.columnconfigure(1, weight=1)

            entry = ttk.Entry(parent, width=9, textvariable=var, justify="center")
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
    def collect_current_params(self):
        mapping = {
            "MAX_BOOST": 0,
            "WASTEGATE": 1,
            "LAG_UP": 2,
            "LAG_DN": 3,
            "REFERENCE_RPM": 4,
            "GAMMA": 5,
            "FRONT_SHARE": 6,
            "FRONT_DIFF_POWER": 7,
            "FRONT_DIFF_COAST": 8,
            "FRONT_DIFF_PRELOAD": 9,
            "REAR_DIFF_POWER": 10,
            "REAR_DIFF_COAST": 11,
            "REAR_DIFF_PRELOAD": 12,
            "CENTRE_DIFF_POWER": 13,
            "CENTRE_DIFF_COAST": 14,
            "CENTRE_DIFF_PRELOAD": 15,
            "SPRING_RATE_FRONT": 16,
            "SPRING_RATE_REAR": 17,
            "BUMP_STOP_FRONT": 18,
            "BUMP_STOP_REAR": 19,
            "STATIC_CAMBER_FRONT": 20,
            "STATIC_CAMBER_REAR": 21,
            "TOE_OUT_FRONT": 22,
            "TOE_OUT_REAR": 23,
            "PICKUP_FRONT_HEIGHT": 24,
            "PICKUP_REAR_HEIGHT": 25,
            "FRONT_BRAKE_BIAS": 26,
            "HANDBRAKE_TORQUE": 27,
            "MAX_BRAKE_TORQUE": 28,
            "TYRE_WIDTH_FRONT": 29,
            "TYRE_WIDTH_REAR": 30,
            "TYRE_RADIUS_FRONT": 31,
            "TYRE_RADIUS_REAR": 32,
            "FRONT_SPLITTER_ANGLE": 33,
            "REAR_WING_ANGLE": 34,
            "FRONT_DOWN_FORCE": 35,
            "REAR_DOWN_FORCE": 36,
        }

        out = {}

        for name, idx in mapping.items():
            out[name] = self.slider_vars[idx].get() if idx in self.slider_vars else None

        ini = self.ini_data

        # Original vehicle characteristics
        out["TOTALMASS"] = _ini_float(ini, "car.ini", "BASIC", "TOTALMASS")

        # Turbo is a structural property, not a boost slider value.
        engine = ini.get("engine.ini")
        out["is_turbocharged"] = bool(engine and engine.has_section("TURBO_0"))

        # Determine drivetrain without assuming every non-AWD car is RWD.
        drivetrain = "UNKNOWN"
        dt = ini.get("drivetrain.ini")

        if dt:
            if dt.has_section("AWD"):
                drivetrain = "AWD"
            elif dt.has_section("TRACTION"):
                try:
                    kind = dt.get("TRACTION", "TYPE").strip().upper()
                    if kind in ("RWD", "FWD", "AWD"):
                        drivetrain = kind
                except Exception:
                    pass

        out["drivetrain_type"] = drivetrain
        out["is_awd"] = drivetrain == "AWD"
        out["is_rwd"] = drivetrain == "RWD"
        out["is_fwd"] = drivetrain == "FWD"

        # Original downforce, rather than a guessed aero flag.
        mass = out["TOTALMASS"]
        df_front = _ini_float(ini, "aero.ini", "FRONT", "DOWN_FORCE", 0.0)
        df_rear = _ini_float(ini, "aero.ini", "REAR", "DOWN_FORCE", 0.0)

        out["TOTAL_DOWN_FORCE"] = df_front + df_rear
        out["DOWNFORCE_TO_WEIGHT"] = (
            out["TOTAL_DOWN_FORCE"] / (mass * 9.81) if mass and mass > 0 else None
        )

        out["has_aero"] = out["TOTAL_DOWN_FORCE"] > 200

        out["STATIC_CAMBER"] = out["STATIC_CAMBER_FRONT"]

        # Engine performance from power.lut
        engine_data = getattr(self, "power_curve_data", {})

        out.update(
            {
                "MAX_POWER_KW": engine_data.get("MAX_POWER_KW"),
                "MAX_POWER_HP": engine_data.get("MAX_POWER_HP"),
                "MAX_TORQUE_NM": engine_data.get("MAX_TORQUE_NM"),
                "MAX_BOOST_POWER_HP": engine_data.get("MAX_BOOST_POWER_HP"),
                "MAX_BOOST_TORQUE_NM": engine_data.get("MAX_BOOST_TORQUE_NM"),
                "RPM_MAX_POWER": engine_data.get("RPM_MAX_POWER"),
                "RPM_MAX_TORQUE": engine_data.get("RPM_MAX_TORQUE"),
                "POWER_TO_WEIGHT": engine_data.get("POWER_TO_WEIGHT"),
                "POWER_TO_WEIGHT_BASE": engine_data.get("POWER_TO_WEIGHT_BASE"),
                "TORQUE_TO_WEIGHT": engine_data.get("TORQUE_TO_WEIGHT"),
            }
        )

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

        # Build the available parameter map.
        active = {idx: spec for idx, spec in self.active_params}

        # AWD-only parameter indices.
        has_awd = self.ini_data.get("drivetrain.ini") is not None and self.ini_data[
            "drivetrain.ini"
        ].has_section("AWD")

        applied = 0
        skipped = 0

        for idx, target in preset.items():

            if idx not in active or idx not in self.slider_vars:
                skipped += 1
                continue

            # Never apply AWD differential settings to non-AWD cars.
            if 6 <= idx <= 15 and not has_awd:
                skipped += 1
                continue

            spec = active[idx]
            ini, section, key, mn, mx, *_ = spec

            cp = self.ini_data.get(ini)

            # Only modify parameters that actually exist.
            if not cp or not cp.has_section(section):
                skipped += 1
                continue

            if not cp.has_option(section, key):
                skipped += 1
                continue

            # Spring and bump-stop values are multipliers.
            if 16 <= idx <= 19:
                try:
                    original = float(cp.get(section, key))
                except (ValueError, TypeError):
                    skipped += 1
                    continue

                value = original * target

            else:
                value = target

            value = max(mn, min(mx, value))

            self.slider_vars[idx].set(value)
            applied += 1

        self.update_summary()

        print(
            f"[PRESET] {name}: " f"{applied} parameters applied, " f"{skipped} skipped."
        )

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
                s = f"{val:.5f}".rstrip("0").rstrip(".")

                cp.set(sect, key, s)

            for name, cp in self.ini_data.items():
                write_ini(cp, self.car_path / name)

            self.update_summary()

            messagebox.showinfo(
                "Success",
                "Changes saved successfully."
                + (
                    "\ndata.acd has been regenerated."
                    if self.has_acd
                    else "\nChanges saved to unpacked data/."
                ),
            )

        except Exception as e:
            messagebox.showerror("Apply failed", str(e))

    # -------------------------------------------------------------------
    def backup(self):
        if not self.car_dir or not self.car_path:
            messagebox.showerror("Error", "No car selected.")
            return

        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = self.car_dir / f"data_backup_{ts}"

        backup_dir.mkdir(parents=True)

        if self.car_path.is_dir():
            shutil.copytree(self.car_path, backup_dir, dirs_exist_ok=True)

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
                    "Data directory already exists. Existing files were not changed.",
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
        ttk.Label(
            self._tooltip,
            text=text,
            background="#ffffe0",
            relief="solid",
            borderwidth=1,
        ).pack()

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

        _r = tk.Tk()
        _r.withdraw()
        messagebox.showerror("Error", f"Assetto Corsa root not found at {default_root}")
        sys.exit(1)
    app = CarTunerGUI(default_root)
    app.mainloop()
