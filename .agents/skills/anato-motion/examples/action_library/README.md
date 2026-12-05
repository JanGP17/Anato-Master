# Anato Motion v0.41 — Advanced Action Library

Prototype of a fixed seven-phase action sequence on the native CC0 MakeHuman rig. Alternating foot targets, two-step turning, greeting, seating, seated hold and standing. Leg and arm two-link IK, world-space ankle targets, smooth trajectory interpolation. This is a first action composition, not a general action graph or arbitrary locomotion planner. The seat is a calibrated target, not a physically simulated body/chair contact. Stylized motion, no running, speech, facial animation or full-body collision solving in this demonstration. Prior modes remain separate and unchanged.

## Reproduction

Python, NumPy, SciPy, VTK, Pillow, FFmpeg and DejaVu fonts; eSpeak and OpenCV for inherited tests. Obtain pinned CC0 source as documented in examples/full_human_rig/README.md.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=1
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_action_library.py -v
python scripts/preview_actions.py upstream demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package validation: 52 tests passed, four new. 241 sampled instants for planted ankle targets and continuity; 240 frames, 10 s, native 1920x1080, 24 FPS, H.264 CRF16, FXAA requested. Five 48-frame segments joined without re-encoding; full decode verified. No remote CI validation.
