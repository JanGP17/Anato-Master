# Anato Motion 0.30.1 — MakeHuman integration (experimental)

This is an optional direct importer of the official CC0 MakeHuman hm08 mesh and default rig, with no Blender runtime requirement. It preserves the v0.30 external asset contract and v0.29 motion timeline. Upstream is pinned to `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`.

Upstream inspected data: 19,158 total OBJ vertices; body group 13,380 vertices and 26,756 triangulated faces, zero unweighted body vertices and zero degenerate body triangles. 139 source weight groups collapse into nine existing engine groups through bone ancestry. The converter uses actual joint-marker centroids, shared endpoints and normalized source weights, not invented human geometry. The old engine names left/right identify negative/positive X, so MakeHuman R/L map to legacy left/right respectively; no reflection is applied. Source files are not committed; the dedicated CI downloads the pinned files and CC0 license, generates the NPZ and manifest, tests the real model and renders the full 240-frame preview.

```sh
python scripts/import_makehuman.py DATA/base.obj DATA/default.mhskel DATA/default_weights.mhw demo/human_asset
ANATO_MAKEHUMAN_DATA=DATA python -m unittest discover -s tests -p test_makehuman_import.py -v
python scripts/production_asset.py demo/human_asset/mesh.npz demo/human_asset/asset.json demo/human_render --size 720
```

Source: https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data

License: https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/LICENSE.ASSETS.md

Limitations: bare base body topology with uniform opaque training-model color, not separate garments, skin textures, hair, eyes or photorealism. Only eight limb segments plus core deform. The collapsed rig cannot reproduce finger, spine, facial or ankle articulation faithfully; direction transfer does not guarantee exact foot contact. No claim of rendered visual acceptance until the actual preview is inspected. Keep prior procedural engines and Anato Master unchanged. This is a real human-shaped 3D model, not a real person's likeness.
