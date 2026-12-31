# Orami Multiview 3D — local geometry workflow

A geometry-first, image-to-mesh workflow for ChatGPT Work / Codex and Blender. This repository contains original helper scripts and a Blender add-on. It **does not** contain proprietary Tripo models, personal photographs, API credentials, or paid-service automation.

## What is actually tested

- Official MIT-licensed **TripoSR** was run locally with CPU PyTorch, not on the Tripo website. A prepared bust reference produced a watertight 256-grid GLB: **69,111 vertices / 138,214 triangles**; inference took 23.9 s and surface extraction 43.4 s on the tested cloud CPU. A separate bare-head study at 160-grid produced 17,231 vertices / 34,452 faces; that mesh was not fully watertight. These are measured runs, not speed guarantees.
- A second local 320-grid neural reconstruction produced 109,989 vertices / 219,954 triangles and a watertight mesh. The output was upright-normalized, and a self-contained GLB-derived HTML passed an Android-sized Chromium WebGL2 test without external network requests. This does not establish exact facial identity.
- Eight-view calibrated visual-hull reconstruction was tested at a 192-grid: **113,200 vertices / 226,396 triangles**, watertight, with seven of eight silhouette votes. Visual hulls recover exterior volume, not fine facial concavities.
- A synthetic analytic bust test (not a user's likeness) at 104-grid and strict eight-view intersection produced **19,402 vertices / 38,800 triangles**, watertight. See [synthetic-turnaround.svg](demo/synthetic-turnaround.svg) and [result.json](demo/result.json).
- Blender 4.3.2 add-on registered successfully, created eight orthographic cameras, inspected mesh topology, and restored separated objects.

## Why these methods are different

The public [TripoSR source](https://github.com/VAST-AI-Research/TripoSR) uses a DINO-style image encoder, latent tokens and a transformer to predict a **triplane** representation. A NeRF-style decoder queries density in 3D; marching cubes converts its density isosurface to triangles, optionally predicting vertex colours. This is not the same as placing the input image on a flat plane or wrapping it onto a generic shape.

TripoSR is a **single-image research model** from 2024, not the proprietary multi-view system used by modern Tripo Studio. [Tripo's official multi-view guide](https://www.tripo3d.ai/product-doc/studio/model-generation/multi-view-to-3d) recommends matched views; [Wonder3D](https://arxiv.org/abs/2310.15008) explores consistent multiview colour and normals. A visual hull instead intersects orthographic silhouettes; multiple consistent reference angles improve the global shape, but do not reveal occluded surface detail.

## Recommended geometry-first pipeline

1. Preserve the original input. Produce consistent front, 45°, profile, rear and opposite views, with the same pose, focal length, scale, lighting and identity. Four good images are better than 100 inconsistent ones. For complex characters use eight calibrated views plus bare-head and component studies.
2. Separate reference studies for face, eyes, eyebrows, nose, mouth, ears, hair, glasses, clothing and jewellery. Generated views are **hypotheses**, not observations of unseen real geometry.
3. Split contact sheets with `prepare_refs.py`. Inspect masks and align optical centres before reconstruction.
4. Run `multiview_hull.py` for an exterior silhouette constraint, and `triposr_cpu.py` when a locally downloaded official single-image model is available. Compare actual 3D geometry with all reference views.
5. Independently sculpt or refine anatomical features and accessory meshes. Keep head, eyes, hair, glasses, clothing and accessories as separately named objects in the same dimensional coordinate system. Do not claim a watertight silhouette is an identity match.
6. Import GLB in Blender. Create eight review cameras using the included add-on. Inspect clay, shaded and wireframe views; check intersections and open edges; correct errors before textures and final lighting.
7. Export GLB / Blender source and an interactive browser viewer. Mobile previews may need explicit LOD reductions on strand counts, not a change to face proportions.

## Local setup (Python 3.12, CPU test configuration)

Use a dedicated virtual environment on a computer you control. Do not install on a user's device without authorization.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-cpu.txt
git clone --depth 1 https://github.com/VAST-AI-Research/TripoSR.git vendor/TripoSR
python -c "from huggingface_hub import hf_hub_download; [hf_hub_download('stabilityai/TripoSR',f,local_dir='weights') for f in ['config.yaml','model.ckpt']]"
```

The original model checkpoint is approximately 1.6 GB; the first run also fetches the public DINO model configuration. Obtain model files only from the official repository. The adapter restricts checkpoint loading to tensors. It uses scikit-image marching cubes on CPU rather than requiring a CUDA extension. The adapter expects **an already prepared image** on a neutral grey background; no image is uploaded to an external inference service.

```bash
python triposr_cpu.py prepared.png --repo-dir vendor/TripoSR --weights-dir weights --resolution 256 --color --output bust.glb
python multiview_hull.py --views front.png right.png back.png left.png --angles 0 90 180 270 --resolution 144 --output silhouette.glb
python synthetic_demo.py
```

An optional `normalize_mesh.py` tool performs a checked axis permutation, physical scale normalization and volume-preserving Taubin smoothing. It was tested on the synthetic bust and retained the watertight topology.

For multi-view hulls, use transparent PNGs or inspect the inferred foreground masks. Calibrate optical centres, camera yaw, object scale, and crop before carving. A watertight hull may still have inaccurate concavity; refine and compare. TripoSR outputs a triplane-derived mesh in its own coordinates; the test model was upright after permuting axes from raw (X-depth, Y-lateral, Z-up) to glTF (Y, Z, X). Always inspect orientation, do not hard-code for other models.

## Blender add-on

Install `blender_addon.py` via Blender Preferences > Add-ons > Install from Disk (or install the ZIP). In the 3D viewport sidebar, **Orami 3D** can import a local GLB/OBJ, generate eight orthographic cameras, validate topology and explode/restore the named objects. It never runs remote inference or modifies unrelated files.

## Licensing and scope

Original helper scripts and synthetic reference illustration: MIT. TripoSR code and weights are available separately under the [official MIT license](https://github.com/VAST-AI-Research/TripoSR/blob/main/LICENSE). The model itself is not bundled. Review the licenses of any other input or dependency; don't publish a user's private artwork or generated likeness without permission.
