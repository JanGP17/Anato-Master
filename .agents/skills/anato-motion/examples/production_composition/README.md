# Anato Motion 0.29 — Motion Composition Engine (experimental)

Opt-in continuation of v0.28, independent of anatomical features and Anato Master. The renderer-independent controller composes a fixed demonstration: five walking steps, a pause, a 55-degree turn using two alternating steps, a two-arm gesture, then rest. Quintic target interpolation and the v0.28 IK solver keep ankle anchors stationary during stance and limb lengths constant. The root follows the midpoint of the feet; this is not a balance simulation. Shoes follow ankle position but sole orientation and collision physics are not validated. Turn and action boundaries are programmed rather than inferred from instructions. Character geometry remains stylized.

```sh
ANATO_TEST_VTK=1 xvfb-run -a python -m unittest discover -s tests -p test_composition_engine.py -v
xvfb-run -a python scripts/production_composition.py demo/composition --size 480
```

Expected output: silent 10-second 240-frame 24 FPS WebM with alpha verified frame by frame, sampled PNGs and manifest. Native square resolutions 720/1080 are optional. Keep the original transparent clip and sources; integrate only through the existing bridge and a new reviewed Anato Master revision if needed. Local targeted checks: four tests passed and eight frames rendered. Full render and visual naturalness remain separate acceptance checks. Earlier engines remain intact.
