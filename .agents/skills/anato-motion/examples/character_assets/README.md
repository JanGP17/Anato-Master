# Anato Motion 0.30 — Character Asset Engine (experimental)

Appearance and movement are separated: a triangulated external mesh with a mapped eight-segment limb rig can receive the v0.29 motion sequence using NumPy linear blend skinning. The core/head are static relative to the body. Each segment retains its rest length; weighted vertices follow the blended transforms. The current source motion is a fixed walk/turn/gesture timeline. Arbitrary body proportions are allowed, but exact foot anchors, axial twist, fingers, facial expressions, collision detection, textures and realistic lighting are not yet transferred.

## Interchange

`mesh.npz` (no pickle): vertices N×3, faces M×3 integer triangle indices, weights N×9 normalized, rest 8×2×3 connected head/tail endpoints, colors N×3 uint8. Axes X-right, Y-back, Z-up, origin near feet. Column order: core, left_upper_arm, left_forearm, right_upper_arm, right_forearm, left_thigh, left_shin, right_thigh, right_shin.

`asset.json`: format anato-motion-mesh-1, bones in the order above, axes X-right,Y-back,Z-up, nonempty source, author, license, SHA-256 of mesh.npz. Metadata records provenance but does not prove legal rights; review the actual license before publishing. Keep originals private unless redistribution is permitted.

## Optional Blender adapter

```sh
blender -b character.blend -P scripts/export_blender_asset.py -- mapping.json exported_character
```

The JSON requires mesh and armature object names, source/author/license, bones (canonical limb name to actual Blender bone name), groups (each nonzero vertex group to canonical name), optional origin, positive scale, preview_rgb. Mesh and armature must already align in world rest coordinates; selected connected bones must share endpoints. Only original triangulated mesh, rest bones and weight groups are exported, no modifiers, shape keys, UVs or PBR. The adapter is experimental and not runtime-tested here because Blender is unavailable. Do not open untrusted Blender projects or run embedded scripts.

## Validation

```sh
python -m unittest discover -s tests -p test_asset_engine.py -v
```

Four synthetic numerical tests passed locally, including 241 instants of movement. No licensed realistic mesh has yet been imported or visually approved. The feature does not replace the existing procedural character engine, nor does it claim realistic characters. The next acceptance milestone is an actual mapped, licensed human model and rendered animation. No dependencies on Anato Master for the NumPy engine.

## Render

```sh
python scripts/production_asset.py exported_character/mesh.npz exported_character/asset.json demo/imported --size 720
```

The renderer uses vertex RGB, VTK, and FFmpeg with verified transparent WebM (240 frames, 24 FPS). The local synthetic triangle fixture completed the full export; this validates the pipeline only, not the appearance or motion quality of a human model. Candidate for the first real integration: MPFB (https://extensions.blender.org/add-ons/mpfb/), with core assets under CC0 (https://www.makehumancommunity.org/about/license.html). Third-party clothing, hair and assets must be reviewed separately. The add-on is not yet installed or tested in this environment.
