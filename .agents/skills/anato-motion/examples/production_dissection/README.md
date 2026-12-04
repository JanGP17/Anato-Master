# Anato Motion 0.27.0-dev — progressive exploded teaching view

Opt-in continuation of v0.26. A dynamic ellipsoidal window grows from 65% to 100% of its nominal aperture. Skin, subcutaneous and fascia shells separate laterally; deep muscles, connective structures and bone remain registered in the moving joint and can appear simultaneously. The original garment is restored at the end.

```sh
ANATO_TEST_VTK=1 xvfb-run -a python -m unittest discover -s tests -p test_dissection_engine.py -v
python scripts/production_dissection.py demo/dissection
python scripts/production_dissection.py demo/dissection_fhd --fhd --opacity bone=0.7
```

16 seconds, 384 frames, 24 FPS, silent MP4 FHD. Default native 720p, --fhd native FHD. Preserve all older engines. This is a schematic exploded view, not surgical incision, physical dissection, segmented anatomy or clinically validated geometry. There is no collision checking or deformation of actual cut tissues; displaced shells can overlap in projection. The variable cut applies to the garment patch, not deep tissue meshes. Inspect the complete video and validate anatomy before integrating into a new client scene. Keep source, manifest, sampled frames and video.
