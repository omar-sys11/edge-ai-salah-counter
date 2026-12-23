# Face detection models

To use the live viewer, place the following authorized model files in this directory:

- `scrfd_500m_int8.native`
- `scrfd_500m_320_int8_p4.espdl`

The viewer checks their SHA-256 hashes against `../verification.json` and `../quantization.json`. It also needs the `main/qvga_rgb.bin` image fixture and `main/golden_outputs.bin` reference output for the inference self-test.

The model-free counting regression tests only need NumPy and a C++ compiler.
