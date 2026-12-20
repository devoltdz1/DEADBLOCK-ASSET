# DEADBLOCK — GLB Starter Asset Pack v1.0

Original, procedural, post-apocalyptic model kit for browser-based 3D games. Each asset is a standalone binary glTF 2.0 file. No Minecraft assets or copied commercial game meshes.

## Inspect the assets
1. Extract the complete ZIP to a folder.
2. Run **START_PREVIEW_WINDOWS.bat** (Windows with Python installed), or open a terminal in this folder and run `python3 -m http.server 8080`.
3. Open **http://localhost:8080/preview/** in a WebGL2-capable browser.
4. Pick an asset, orbit/zoom, toggle wireframe, and select a clip for the infected. Download any individual GLB using the preview button.

The preview includes Three.js r170 and its MIT license. No CDN, network account, or installation of JavaScript packages is needed. Do not open index.html directly as a file: browsers typically prohibit local module/fetch access.

## Model inventory
- Architecture: 4 m solid, door and window concrete modules; 3.6 m raised roller shutter.
- Props: concrete road barrier, timber barricade, supply crate, fuel drum, portable generator, sedan exterior, street lamp.
- Weapon visual models: fictional carbine, shotgun, sidearm. These are external appearance only; no functional internals or shooting mechanics.
- Infected: one skinned worker character with 5 in-place clips: Idle, Walk, Run, Attack, Fall. Use animation mixer and gameplay movement separately. Fall is a one-shot clip.

## Integration
glTF axes: right-handed, Y up, +X along long weapon axis; architecture width on X and thickness on Z. Original Blender assets use meters and are exported in glTF orientation. Static scene geometry is consolidated by material. Preserve the GLTF scene hierarchy, not just the first Mesh. Weapon pivots can be defined on a parent Group at runtime. Check `manifest.json` for exact per-file counts.

```js
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const loader = new GLTFLoader();
const { scene: prop } = await loader.loadAsync('models/props/portable_generator.glb');
scene.add(prop);

const infected = await loader.loadAsync('models/infected/worker_infected.glb');
scene.add(infected.scene);
const mixer = new THREE.AnimationMixer(infected.scene);
mixer.clipAction(THREE.AnimationClip.findByName(infected.animations, 'Walk')).play();
// in your render/update loop: mixer.update(deltaSeconds);
```

Retain the original scale (1 unit = 1 meter). Add physics bodies, colliders, interaction points, damage states, navigation obstacles, lights, audio, AI and gameplay controllers in your game. For multiple animated infected, use SkeletonUtils.clone and a separate AnimationMixer per character.

## Technical details and limitations
- Embedded base-color textures (256×256); metallic and roughness are material factors, not separate texture maps.
- Original beveled low-poly/procedural forms. Not photogrammetry, AAA hero art, a true damaged-city scan, or photorealistic character art.
- The infected is a segmented, rigid-weighted skeletal prototype, not a continuous sculpt with high-quality deformation. Replace it with a more advanced character for final production. Animations are procedural keyframes; not motion captured.
- No first-person hands, animation markers, collider meshes, LOD variants, fracture meshes, weapon reloads or runtime physics are included.
- The models are intentionally modest triangle counts; no Draco or Meshopt compression. No performance guarantee is implied without profiling in your game.
- Exterior sedan windows are opaque; shutter and door apertures are modeled as openings.
- `validation.json` contains Khronos glTF Validator results; `browser-test.json` records preview loads. Draw-call estimates are mesh primitive counts, not whole-scene render timing.

## Rebuilding
`source/build_assets.py` recreates the original models and textures using Blender 4.3+ and its bundled NumPy. Run from this extracted folder:
```
blender -b -P source/build_assets.py
```
The script recreates the manifest; validation is a separate step. The original meshes and procedural texture generation are included for editing. Three.js is third-party MIT-licensed software; see preview/vendor/LICENSE.
