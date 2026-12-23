# Edge AI Salah Counter

A camera-based prayer-cycle counter for an ESP32-P4 vision product. The application converts face-box motion into a count of rak'ahs, with seated, mixed and automatic posture modes. The C++17 counting engine is accompanied by a Python desktop reference viewer and synthetic regression tests.

## How it works

The application uses a quantized SCRFD face detector and tracks changes in the detected face's position and size. The counting engine interprets movement sequences, confirms transitions across fresh detections and increments the count when a rak'ah is completed.

```mermaid
flowchart LR
    A[Webcam or ESP32 camera] --> B[SCRFD INT8 reference inference]
    B --> C[Face association and box geometry]
    C --> D[C++17 prayer state machine]
    D --> E[Count and current stage]
    C --> F[Landmark-based salam detection]
    F --> E
```

The desktop viewer evaluates the counting logic through a small C ABI and Python `ctypes` bridge. The supplied ESP-DL model export targets the ESP32-P4. A complete flashable ESP-IDF firmware project is outside the supplied source snapshot.

## Engineering highlights

- **Native counting engine:** tracks prayer stages with thresholds, fresh-frame confirmations, hysteresis and recovery behavior to reduce accidental increments.
- **Three modes:** seated, mixed standing/seated, and automatic selection based on the observed movement sequence.
- **Dropout handling:** pauses voting when detection is unavailable and stabilizes an associated face before resuming following a longer loss.
- **Salam completion:** a separate Python heuristic uses face landmarks to confirm opposite-direction turns and finish the session.
- **Live processing:** separate camera and inference workers exchange the most recent frame, allowing the viewer to remain responsive while inference runs.
- **Quantized models:** the supplied model files have SHA-256 checksums recorded with the quantization and reference verification metadata.

## Repository structure

| Path | Purpose |
|---|---|
| [`main/`](main/) | C++17 counting state machines, movement helpers and wire-format definitions |
| [`engine/`](engine/) | Native C ABI bridge and Python wrapper |
| [`scrfd_detector.py`](scrfd_detector.py) | SCRFD reference inference and bounding-box decoding |
| [`box_logic.py`](box_logic.py), [`combined_prayer.py`](combined_prayer.py), [`salam.py`](salam.py) | Face association, mode selection, dropout recovery and ending detection |
| [`viewer.py`](viewer.py), [`async_live.py`](async_live.py), [`run_esp32cam.py`](run_esp32cam.py) | Desktop viewer, live pipeline and network camera support |
| [`tests/`](tests/) | Synthetic regression checks for counting and motion-recognition behavior |
| [`models/`](models/) | Instructions for supplying the model artifacts |

## Run the counter checks

The model-free regression suite requires Python 3, NumPy and a C++17 compiler. macOS and Linux use `clang++` by default. Windows can use a MinGW-compatible `g++` compiler. Set `CXX` to override the compiler executable.

```bash
python -m pip install -r requirements.txt
python tests/check_salam.py
python tests/check_network_dropouts.py
python tests/check_combined.py
```

The first two checks exercise Python-side gesture and dropout handling. `check_combined.py` builds the native bridge and exercises synthetic position sequences. Additional `check_*.py` scripts cover rejected motion, deep-bow returns, threshold equality, standing recovery and duplicate-count prevention.

## Run the live reference viewer

Install the viewer dependencies and a compatible ESP-PPQ version supporting the supplied native graph. If ESP-PPQ is installed from a source checkout, set `ESP_PPQ_PATH` to its import root. Follow the [model setup instructions](models/README.md) and supply the authorized `main/qvga_rgb.bin` and `main/golden_outputs.bin` reference fixtures for the mandatory inference self-test.

```bash
python -m pip install -r requirements-viewer.txt
python viewer.py --mode combined --rakaas 4
```

With a network camera that supplies JPEG frames:

```bash
python run_esp32cam.py --camera-url http://CAMERA_IP/photo --mode combined --rakaas 4
```

| Key | Action |
|---|---|
| `1` | Seated mode |
| `2` | Combined mode |
| `3` | Mixed mode |
| `R` | Reset counter with countdown |
| `M` | Toggle mirroring and reset |
| `Q` | Quit |

The model and image-derived fixtures are excluded from Git pending redistribution and privacy clearance. A local copy of the original archive contains these artifacts.

## Validation and project status

Initial prototype testing achieved approximately 99% counting accuracy, as reported by the developer. A labeled evaluation dataset and measurement protocol are not included, so this percentage cannot be reproduced from the repository alone. The source archive also includes recorded quantization verification metadata.

During repository preparation, the two salam regression scripts and the network-dropout script passed, and all Python source modules were syntax-checked. Both original model artifact hashes matched their recorded checksums. The native C++ regression suite and end-to-end ESP32-P4 deployment remain to be verified with a suitable toolchain and device.

The counter is designed for integration into a device prototype. As the algorithm relies on face-box geometry, its behavior depends on camera placement, visibility, detection quality and the supported motion patterns.

## Contributing work

Omar Mostafa independently developed the motion-tracking and rak'ah-counting logic, integrating an existing SCRFD face-detection model for the device prototype. The companion hardware is an independently designed ESP32-P4 camera PCB with PWM-controlled infrared illumination.
