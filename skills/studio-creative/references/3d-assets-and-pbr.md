# 3D Art, PBR Textures & Studio Audio Playbook

Battle-tested rules for taking browser/mobile 3D games beyond programmer-art primitives to a cohesive studio look while keeping mobile WebGL at 60 FPS.

## 1. Three-Tier 3D Asset Pipeline

Primitive boxes, spheres, and flat colors immediately read as prototype art. Combine three sources by role:

1. **Photogrammetry PBR Terrain & Surfaces (Poly Haven CC0 1K)**
   - Use real diffuse (`*_diff.jpg`), OpenGL normal (`*_nor_gl.jpg`), and roughness (`*_rough.jpg`) maps for biomes (grass, sand, snow, basalt, cliff rock, cobblestone roads).
   - Set `texture.colorSpace = THREE.SRGBColorSpace` on diffuse maps; leave normal and roughness maps linear.
   - Use **world-space UVs** (`wx / tileSize, wz / tileSize`) with `RepeatWrapping` and anisotropy (`Math.min(8, maxAnisotropy)`) so texture density stays uniform from foreground treads to the horizon.
   - Blend cliff rock by slope (`1.0 - abs(normal.y)`) and roads/scorch marks via vertex attributes injected in `material.onBeforeCompile`.

2. **Articulated Hero Models via Headless Blender (`blender --background --python`)**
   - When a hero vehicle/character needs independent animation (e.g., hull steering, turret yaw, barrel pitch/recoil, custom projectile silhouettes), generate multi-part `.glb` meshes in headless Blender with explicit named nodes (`Hull`, `Turret`, `Barrel`) and named material slots (`Armor`, `Accent`, `Glow`, `Gunmetal`).
   - Re-tint material slots at runtime by faction palette so one sculpted chassis serves all teams cleanly.

3. **Curated Uncompressed CC0 `.glb` Packs (Quaternius / Kenney)**
   - Use uncompressed `.glb` models for buildings, castles, villages, trees, rocks, and hero craft (e.g., spaceships, mechs) — they load natively in `GLTFLoader` with zero extra decoder weight.
   - Avoid `*-transformed.glb` Draco-compressed assets unless bundling `DRACOLoader` + WASM decoder.
   - **Auto-normalize every imported `.glb`**: compute `new THREE.Box3().setFromObject(clone)`, scale to the exact target gameplay height/wingspan, center XZ, and seat the mesh bottom cleanly at `y = 0` (`-box.min.y * scale`).

## 2. Atmosphere, Water & Post-Processing

- **HDR Bloom (`UnrealBloomPass`)**: Pair `ACESFilmicToneMapping` with high-threshold bloom (`threshold ~0.86`, `strength ~0.35–0.42`). Only HDR emissives (`emissiveIntensity >= 1.8`: muzzle flashes, thrusters, explosions, loot beacons, storm walls) bloom; terrain and UI stay crisp.
- **Real Water**: Use Three.js `Water.js` (`waternormals.jpg`) for animated 3D waves and planar reflections, tinted per biome (alpine blue, volcanic lava, cyber cyan).
- **Volumetric Sky Dome**: Render clouds in a back-side `ShaderMaterial` sky sphere using animated multi-octave fBm noise + sun silver-lining instead of geometry spheres/blobs.

## 3. Procedural WebAudio Soundscape (`SoundEngine`)

- Synthesize layered SFX and ambience with WebAudio (`AudioContext`, unlocked on the first user gesture) for zero-latency playback across desktop and Android WebView:
  - **Combat clarity**: distinct punchy shot profiles, distance-attenuated remote shots, crisp hitmarker/kill confirmation ticks, and a mechanical reload-ready clunk.
  - **Living world**: continuous low-volume engine/thruster hum (pitched up during boost/flight) + wind/water ambience.
- Keep peak SFX around `-3 dBFS` and ambience around `-12 dBFS` so explosions punch without clipping.
