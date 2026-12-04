# Anato Motion 0.25.0-dev — layered knee reveal

Experimental opt-in continuation of v0.24. The existing local-reveal renderer and earlier profiles are unchanged.

```sh
python scripts/production_layer_reveal.py demo/layer_reveal
python scripts/production_layer_reveal.py demo/layer_custom --fhd --opacity bone=0.5 --opacity muscle=0.35
python -m unittest discover -s tests -p test_layer_reveal.py -v
ANATO_TEST_VTK=1 python -m unittest discover -s tests -p test_layer_reveal.py -v
```

The 12-second timeline opens the anterior garment window, crossfades between five independent groups (schematic skin, schematic subcutaneous tissue, distal quadriceps/fibres, tendons/ligaments/menisci, bone), then reverses and restores the original garment. Motion and camera reuse v0.24 at half speed. Each override is a finite opacity from 0 to 1, gated by the moving window; invalid values are rejected. Bone, muscle and connective groups use the existing qualitative functional model; the superficial proxies follow the clipped moving garment and are **not** segmented skin/adipose meshes or measured tissue thickness. This is visibility-based illustration, not physical dissection. No certified anatomy, biomechanical simulation, collision detection or patient-specific geometry.

Outputs (when render completes): silent MP4 FHD/24, 288 frames, sampled PNGs and manifest with SHA-256, timeline, layer settings, native/export size and limitations. Default native 1280×720; --fhd selects native FHD. Preserve all source dependencies, validate visually and anatomically, and integrate only into a new Anato Master revision after QA. The earlier v0.24 clip and the main branch are untouched. CI or code-level checks alone do not certify the final clip.
