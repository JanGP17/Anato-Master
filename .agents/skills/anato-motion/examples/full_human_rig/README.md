# Anato Motion v0.30.3 — Advanced Human Rig (experimental)

The optional native hierarchy retains all 163 MakeHuman bones and 139 source weight groups, using normalized sparse linear blend skinning. The preview drives selected spine, neck, head, clavicle, arm, wrist and individual finger joints, not all bones. The feet are stationary. A procedural 12-second gesture timeline is used, not motion capture or arbitrary scene composition. The hand close-ups compare identical body motion with and without finger control. Remaining defects include visible arm/wrist creases and imperfect pointing; the untextured mannequin is not a photorealistic clothed character. No contact physics.

Source revision: a8bc2d54ff0ac92e78ff71431b1023eda42bf482 (CC0). The dedicated source workflow retrieves all files, license and checksums. Prior reduced rigs remain available.

```sh
ANATO_MAKEHUMAN_DATA=upstream python -m unittest discover -s tests -p test_full_human_rig.py -v
OPENBLAS_NUM_THREADS=1 LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python scripts/preview_full_rig.py upstream demo.mp4
```

Local validation: four tests passed, 289 time samples including endpoints; 288 frames, 960x540, 24 FPS, 12 seconds, H.264, silent, full FFmpeg decode passed. No changes to Anato Master.
