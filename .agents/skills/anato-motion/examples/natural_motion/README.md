# Anato Motion v0.42 — Natural Human Motion Engine

Refinement of the v0.41 fixed action composition on the native CC0 MakeHuman rig. Continuous forward pelvis travel, counterrotation of torso and pelvis, lateral transfer, arm swing, clavicle motion, relaxed finger curl, anticipatory trunk inclination during seating and rising, small rest oscillations, and heel/toe rotation with a calibrated sole pivot. Original v0.41 remains unchanged and is selectable via enabled=False. Procedural kinematics, not measured biomechanics, dynamic balance or full-body physical contact. A mathematical ankle/sole anchor does not prove collision-free shoe surfaces. Stiffness and seat/foot intersections may remain. Silent demonstration.

## Reproduce

Use pinned upstream data from examples/full_human_rig/README.md. Python, NumPy, SciPy, VTK, Pillow, FFmpeg and DejaVu fonts; eSpeak and OpenCV for inherited tests.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=4 LIBGL_ALWAYS_SOFTWARE=1
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_natural_motion_engine.py -v
python scripts/preview_natural_motion.py upstream demo.mp4
ffmpeg -v error -xerror -i demo.mp4 -f null -
```

Local portable package validation: 56 tests passed (52 inherited and 4 new, named test_natural_motion.py in the package). Repository preserves its pre-existing test_natural_motion.py and uses test_natural_motion_engine.py for the new tests. 241 sampled poses, reachable ankle targets, 175 sampled sole-pivot instants; maximum joint displacement 0.11845 m/frame and IK residual below 1e-6 m. 240 frames, 10 seconds, native FHD, 24 FPS, H.264 CRF16, FXAA requested. Five 48-frame segments concatenated without re-encoding; full decode verified. Comparison uses v0.41 and v0.42 videos with two scaled 960x540 panels in a 1920x640 frame, 240 frames, verified decode. No remote CI validation claimed. No changes to Anato Master or previous models.
