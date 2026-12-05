# Anato Motion v0.34 — Secondary Motion & Dynamics

Opt-in procedural dynamics on the native MakeHuman rig: 96 Hz fixed-step damped spring signals from gesture velocities, tapered shirt/short hair offsets, thoracic breathing, lateral pelvis shift and two-link leg IK preserving the base ankle targets and segment lengths. The visual comparison uses the same gesture timeline, face and appearance on both sides. The right side adds dynamics. No independent garment pattern, individual hair strands, walking gait, friction, force balance, contact physics, audio, or simultaneous object grasp validation in this clip. The 24 local tests include 4 new and 20 inherited. Anato Master is unchanged.

## Reproduction
Use pinned upstream data from examples/full_human_rig/README.md.
```sh
ANATO_MAKEHUMAN_DATA=upstream OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_dynamics.py -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=2 LIBGL_ALWAYS_SOFTWARE=1 python scripts/preview_dynamics.py upstream demo.mp4
ffmpeg -v error -i demo.mp4 -f null -
```
VTK offscreen OpenGL, FFmpeg H.264 CRF 16, four-sample MSAA, 1920x1080 native pixels, 24 FPS, 288 frames, 12 seconds. Local delivery rendered three 96-frame chunks and concatenated without re-encoding. Future demos target minimum native Full HD, 24 FPS, good contrast, controlled camera, verified decoding and frame count. If environment constraints require reduced resolution, disclose it. No remote run for this version yet.
