# Model files

The desktop viewer loads a quantized SCRFD reference graph and verifies the companion ESP-DL export against their recorded checksums.

Place the following authorized artifacts in this directory when running the face detector:

- `scrfd_500m_int8.native`
- `scrfd_500m_320_int8_p4.espdl`

The original archive included both artifacts, and they are available in the local working copy. They are excluded from version control pending confirmation of redistribution rights. The expected SHA-256 hashes are recorded in `../verification.json` and `../quantization.json`. The model-free state-machine regression suite does not require these files.
