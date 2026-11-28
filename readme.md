# Assetto Corsa Car Tuner
![Image 1](assets/picture1.png)
![Image 1](assets/picture2.png)

## Features

- **Dynamic parameter controls** – Adjust engine, drivetrain, suspension, brakes, tyres, and aerodynamics.
- **Drivetrain-aware tuning** – Supports AWD, RWD, and FWD configurations.
- **Driving style analysis** – Estimates the car's characteristics and suggests a suitable driving category.
- **Setup recommendations** – Highlights potential handling and configuration issues.
- **Presets** – Load predefined setups for different driving styles.
- **ACD support** – Unpack `data.acd` into an editable `data/` directory and repack it afterward.
- **Automatic backups** – Back up the original car data before applying changes.

## Presets

| Preset | Intended use |
|---|---|
| Touge | Mountain roads and technical driving |
| Track | General track-day driving |
| Circuit | High-performance circuit racing |
| Rally | Loose surfaces and rough terrain |
| Drift | Controlled oversteer and drifting |

Presets provide starting points rather than guaranteed optimal configurations. Adjust them according to the car's actual physics and handling characteristics.

## Requirements

- Python 3.10+
- Assetto Corsa installation
- Required Python dependencies:
  - `tkinter`
  - `configparser`
  - `pathlib`
  - `shutil`
  - `acd` (ACD archive handling module)

Standard Python library modules are included with Python. The ACD module must be available in your Python environment.

## Usage

1. Edit `AC_ROOT` in the `tuner_gui.py` > Launch the application.
2. Select a car from the car selector.
3. If the car only contains `data.acd`, confirm the unpack operation.
4. Adjust parameters using the sliders or numerical entries.
5. Select and load a preset if desired.
6. Review the driving style analysis and recommendations.
7. Click **Backup** to create a separate backup.
8. Click **Apply changes** to save the modified INI files.

### ACD Management

- **Unpack ACD** – Extracts `data.acd` into `data/`.
- **Repack ACD** – Creates a new `data.acd` from the unpacked data directory.
- **Backup** – Copies the unpacked data and existing ACD archive into a timestamped backup directory.

## Safety Notes

- Always keep a backup before modifying vehicle physics.
- Do not edit the same car's data files externally while the tuner is running.
- Do not delete the unpacked `data/` directory before repacking if you want to preserve your changes.
- Avoid repacking while another application is modifying the same files.
- Verify the car in-game after applying changes.
- Do not assume every parameter exists in every car's configuration. Missing parameters may use fallback values in the interface.

## Disclaimer

EXPERIMENTAL