# Anato Motion v0.35 — Environment & Scene Engine

Optional room-scene prototype with 78 declarative objects, 15 color material presets, three lights, approximate contact shadows, and continuous perspective camera. Reuses the MakeHuman CC0 character and v0.34 dynamics without changing prior models. The separate room_scene_engine module preserves the existing environment_engine file.

Use the pinned upstream MakeHuman data described in examples/full_human_rig/README.md. Dependencies: NumPy, SciPy, VTK, Pillow, FFmpeg, DejaVu fonts.

```sh
OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_environment.py -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=2 LIBGL_ALWAYS_SOFTWARE=1 python scripts/preview_environment.py upstream demo.mp4
ffmpeg -v error -i demo.mp4 -f null -
```

Local verification: 28 accumulated tests passed, including four scene tests; 288 frames, 12 seconds, 1920x1080 native, 24 FPS, H.264 CRF 16, MSAA requested at four samples, full decode successful. Rendered in six segments and concatenated without re-encoding. The window is opaque stylized scenery; materials are procedural colors, not photorealistic textures. Ground shadows are approximations, not physical light transport. No collision solver, simultaneous object manipulation or speech in this silent scene. No remote validation of this addition yet.
