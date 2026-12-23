# Edge AI Salah Counter

I built this project to count rak'ahs during Salah using face detection and motion tracking. The idea is to run the counter on an ESP32-P4 without needing a full-body pose estimation model.

I wrote the counting logic in C++ and built a Python viewer to test it with a webcam or a network camera before integrating it into the embedded system.

## How it works

I use a quantized SCRFD face detector to get the position and size of a person's face. The counter tracks changes in the face bounding box, detects sequences of movement, and keeps track of the current prayer stage. I added confirmation thresholds, hysteresis and recovery logic to reduce incorrect counts when the camera loses sight of the face or the detection moves around.

```mermaid
flowchart LR
    Camera --> Detector[SCRFD face detector]
    Detector --> Geometry[Face-box tracking]
    Geometry --> Counter[C++ prayer state machine]
    Counter --> Output[Rak'ah count]
    Geometry --> Salam[Salam detection]
    Salam --> Output
```

The main challenge was making the counter handle seated and standing prayer as well as brief detection dropouts. I also added salam detection using facial landmarks to recognize the final head turns.

## Features

- Seated, mixed and automatically selected counting modes.
- Native C++17 state machine with a Python validation interface.
- Face tracking, dropout recovery and duplicate-count prevention.
- Real-time webcam or ESP32 camera input with separate capture and inference workers.
- SCRFD INT8 model metadata for the ESP32-P4 target.

## Testing the logic

The counting and motion tests can run without a face-detection model. Install NumPy and have a C++17 compiler available (`clang++` on macOS/Linux or MinGW `g++` on Windows). Set `CXX` if you use a different compiler.

```bash
python -m pip install -r requirements.txt
python tests/check_salam.py
python tests/check_network_dropouts.py
python tests/check_combined.py
```

The [tests](tests/) cover scenarios such as missed detections, incorrect motion, recovery after a deep bow, standing transitions and duplicate counts. The two salam checks and the network-dropout check have been verified on the current repository. The native suite requires a C++ toolchain for execution.

## Live viewer

The [viewer](viewer.py) uses OpenCV, PyTorch and a compatible ESP-PPQ installation. The model weights and inference test fixtures need to be provided separately, as described in [models/README.md](models/README.md).

```bash
python -m pip install -r requirements-viewer.txt
python viewer.py --mode combined --rakaas 4
```

For an ESP32 network camera, specify its JPEG endpoint:

```bash
python run_esp32cam.py --camera-url http://CAMERA_IP/photo --mode combined --rakaas 4
```

Press `1`, `2` or `3` to switch between seated, combined and mixed modes. `R` resets the count, `M` toggles mirroring and `Q` quits.

## Project status

My initial prototype achieved approximately 99% counting accuracy. This is a preliminary result, and the evaluation dataset and protocol are not included in this repository. The code here contains the counting engine and desktop validation tools for the ESP32-P4 project. The complete device firmware is not included.

I also designed the [ESP32-P4 camera and IR illumination PCB](https://github.com/omar-sys11/esp32-p4-ir-vision-pcb) that goes with this project.
