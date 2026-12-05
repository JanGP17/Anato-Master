# Anato Motion v0.31 — Facial Expression Engine

Opt-in facial controls on the native MakeHuman rig and v0.30.4 appearance. Eight channels: smile, concern, surprise, focus, jaw, gaze_x, gaze_z, blink. Original eyelid bones close the lids around the eyes; eye actors inherit native bone rotation; smile/brow motion uses weighted facial bones. Both comparison views share identical body motion, camera, light and materials. The right view adds facial controls. Oral material is a procedural tint, not teeth or tongue geometry.

Dependencies: Python, NumPy, VTK, Pillow, FFmpeg, Xvfb, DejaVu fonts. Fetch pinned MakeHuman CC0 source files as documented in examples/full_human_rig/README.md, revision a8bc2d54ff0ac92e78ff71431b1023eda42bf482.

```sh
ANATO_MAKEHUMAN_DATA="$PWD/upstream" OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_facial_engine.py -v
OPENBLAS_NUM_THREADS=1 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python scripts/preview_face.py upstream demo.mp4
ffmpeg -v error -i demo.mp4 -f null -
```

Local evidence: 12 tests passed (4 facial, 4 appearance, 4 native rig). Full 12 s 288-frame 960x540 H.264 at 24 FPS, silent, decoded without error. Five asymmetrically timed blinks; 289 facial motion samples. Vertices below 1.30 m unchanged in tested samples; shared mandibular weights produce submillimeter neck movement below 1.40 m. Not photorealistic; lip/mouth interior and expressions remain stylized, no teeth/tongue model or phonetic timing. No changes to Anato Master. No client assets used.
