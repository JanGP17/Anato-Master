# Anato Motion 0.28 — General-purpose rig (experimental)

Motion is an independent module, with Anato Master as an optional consumer. Anatomical development is preserved, not extended here. `rig_engine.py` is a renderer-independent 3D two-link IK solver; it uses fixed segment lengths, a preferred bend direction, reachable-target clamping with reported residual, and quintic interpolation of independent wrist tracks. A pose adapter connects it to the existing procedural VTK character. The six-second demonstration is an in-place presentation gesture, not a complete animation system. There is no deformable skeleton/skin weighting, foot contact physics, external rig retargeting, or phonetic lip sync. Existing character geometry remains stylized. The pole fallback is deterministic, not a guarantee of continuous elbow rotation across singularities.

```sh
ANATO_TEST_VTK=1 xvfb-run -a python -m unittest discover -s tests -p test_rig_engine.py -v
xvfb-run -a python scripts/production_rig.py demo/rig --size 480
```

The expected result is a 144-frame silent 24 FPS WebM with alpha checked for every frame. Higher native square resolutions 720 and 1080 are opt-in. Preserve original source and manifest. Integrate into Anato Master only through the existing verified bridge and an open revision, if desired. No client assets are published.

## Roadmap

- 0.29: action composition, trajectory continuity and locomotion.
- 0.30–0.32: character assets, facial expression/gaze, speech and visemes.
- 0.33–0.34: hands, object manipulation, appearance/wardrobe/hair.
- 0.35–0.37: modular worlds, contacts, multiple actors.
- 0.38–0.40: lighting/materials, cinematic rendering, declarative scene composition.

Version numbers are provisional; validate milestones before moving forward. Prefer interoperable licensed assets and proven rendering/animation tools over rebuilding every primitive. Full render, visual naturalness and production integration remain separate acceptance checks.
