# Anato Motion 0.30.2 — secondary articulation prototype

Optional experimental extension of v0.30.1, not the complete 139-group rig. Adds continuous head, torso, wrist and ankle movements to the reduced nine-group imported MakeHuman asset using geometric masks. It preserves the baseline animation when disabled, and returns to baseline at the endpoints.

Local validation: three tests passed, including the imported human mesh at 193 time samples. An eight-second, 192-frame, 960x540, 24 FPS side-by-side VTK comparison was rendered locally and decoded successfully. The preview compares the same source motion and camera with the secondary controls disabled/enabled.

Remaining limits: no original full-weight skeleton in the local artifact, no finger articulation or facial animation, and visible limb deformation artifacts. A neutral untextured human mesh is used. Do not consider this a production-ready rig. The full rig milestone remains pending.

Anato Master and earlier branches remain unchanged.
