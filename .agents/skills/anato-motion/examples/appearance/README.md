# Anato Motion v0.30.4 — Human Appearance Engine

Opt-in procedural appearance module on the native MakeHuman rig from v0.30.3. Five surface layers (skin, shirt, trousers, shoes, hair) with separate rest-space masks, tapered offsets, interpolated clipping, vertex RGB, collar/cuff bands, painted eyebrow/lip detail and bone-attached eye/iris/pupil geometry. Two colour presets, same base character geometry. The demo uses studio; warm changes colours, not identity or body proportions. The neutral baseline uses the same coverage and motion with uniform materials. No changes to the motion engine or Anato Master.

Dependencies: Python, NumPy, VTK, Pillow, FFmpeg, xvfb and DejaVu system fonts. Fetch the pinned MakeHuman data as documented in examples/full_human_rig/README.md (revision a8bc2d54ff0ac92e78ff71431b1023eda42bf482; CC0).

```sh
ANATO_MAKEHUMAN_DATA="$PWD/upstream" OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -p test_appearance.py -v
OPENBLAS_NUM_THREADS=1 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python scripts/preview_appearance.py upstream demo.mp4 --profile studio
```

12 s, 960x540, 24 FPS, H.264, silent. Local full decode and frame count verified. Four appearance tests and four previous native rig tests passed. Garments and hair are procedural offsets from body geometry, not independent garment patterns or strand hair; no cloth physics, scanned textures, realistic skin shader, blinking or facial expressions. Visible plasticity, residual limb deformation and possible local surface intersections remain. Do not use as a claim of photorealism.
