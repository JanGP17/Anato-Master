# Anato Motion v0.43 — Expressive Acting Engine

Optional procedural expressive acting on the native CC0 MakeHuman hierarchy. Five presets (neutral, joy, surprise, concern, doubt), interpolated on an eight-second track. Twelve expressive channels, independent wrist targets, bounded hand orientation, individual finger curl, deterministic blinking and small torso oscillations. Facial and body controls use the same pose clock, with adjustable intensity via sample and transforms. Fixed lower body. These are illustrative artistic expressions, not emotion detection, biomechanical simulation or validated FACS. No speech in the demo; no general contact or collision validation. Prior engines unchanged.

## Reproduction

Python, NumPy, SciPy, VTK, Pillow, FFmpeg and DejaVu fonts; eSpeak and OpenCV for inherited tests. Obtain the pinned CC0 MakeHuman source described in examples/full_human_rig/README.md.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=1
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_acting_engine.py -v
python scripts/preview_acting.py upstream demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package: 60 tests passed (56 inherited + four new), 193 sampled poses, wrist target residual below 1e-6 m, orthonormal transforms, fixed ankle positions tested at full surprise. Native FHD, 24 FPS, 192 frames, 8 seconds, H.264 CRF16, FXAA requested. Four 48-frame segments joined without re-encoding and fully decoded. No remote validation. No Anato Master modifications.
