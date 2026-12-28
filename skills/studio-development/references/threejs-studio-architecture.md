# Three.js Open-World & Game-Feel Architecture Playbook

Hard-won engineering, world-gen, control, and mobile UX patterns for real-time 3D web/mobile games.

## 1. Engine Choice & World Scale

- **Commit to True 3D Early**: If the game needs elevation, hills/craters, free camera orbiting, or aerial vehicles, start directly on **Vite + TypeScript + Three.js** rather than 2.5D/isometric canvas workarounds.
- **Mobile-Safe Huge Worlds**: A `128×128` heightfield grid scaled by `WORLD_SCALE = 6.0` gives a massive `768×768` Fortnite-scale arena (~16k vertices) that holds 60 FPS on Android WebView.
- **Seamless Endless Horizon (Zero Map Seam)**: Build ONE continuous terrain mesh (`GRID_N + TERRAIN_EXT * 2`). The inner `GRID_N×GRID_N` is the playable physics grid; outer rings stretch exponentially to `±1,800u+` with procedural hills, matching world-space UVs, and `FogExp2` matched to the sky dome's horizon color.
- **Player-Centered Shadow Camera**: Reposition `sunLight.target` and `sunLight.position` around the player each frame so a 2048×2048 shadow map stays sharp anywhere on a huge map.

## 2. Structured Procedural World Generation

Random noise alone feels empty. Structure maps with gameplay intent:
- **Named POIs / Cities**: Place 3–5 themed settlements (center + quadrants) with flattened plateaus, inner/outer building rings, connecting roads (`roadMask` giving a movement speed bonus), and **Region Entry Banners** (`ENTERING ...`).
- **Dense Cover & Restrained Cratering**: Cluster boulders and forests around roads and city edges so players have real ambush/hiding cover. Keep explosion craters modest (`depth 0.65–1.5`, `radius 2.6–4.6`) with dark scorch decals so battles scar terrain without destroying cities or roads.
- **Battle-Royale Pacing**: Combine **tiered Loot Boxes** (`Common/Rare/Epic/Legendary` vertical beacons + enemy death drops gating special weapon ammo) with a **shrinking 3D Storm Ring** (translucent glowing cylinder + radar circle) to drive movement and climactic finales.

## 3. Controls, Vehicles & Game Feel

- **Arcade Camera-Relative Movement**: Project `WASD` / virtual joystick input onto the camera's horizontal forward/right vectors ("move where you point") — feels natural on both mouse+keyboard and mobile twin-stick.
- **Ballistic Power + Live Arc**: Let `Mouse Wheel` (desktop) and a vertical slider (mobile) tune shot power with a real-time 3D dotted trajectory preview + impact ring.
- **Multi-Vehicle Support**: Ground vehicles align to terrain surface normals (`makeBasis(right, up, fwd)`); flying craft (starfighters/aircraft) use aerial altitude (`E/Q` climb/dive), aerodynamic banking roll (`rotation.z`), and ignore rivers/ground obstacles. Offer a hot-swap (`V` / mobile button) for instant fun.
- **Selective Hit Feedback (Never Over-Shake)**:
  - **When the player is hit**: brief punchy camera shake + red edge vignette + directional damage arc pointing at the attacker.
  - **When the player hits an enemy**: ZERO camera shake — use diagonal X hitmarkers (gold hit / red kill), floating damage numbers, crisp audio ticks, and streak callouts.
- **Fair Counterplay & AI Pity**: Never let lock-on missiles or bots feel oppressive. Add incoming lock warnings, **Countermeasure Flares** (`G`), Nitro Boost lock-break, and AI accuracy spread/pity systems.

## 4. WebView, Mobile Touch & QA Pitfalls

- **Pointer Lock Safety**: `canvas.requestPointerLock()` returns a Promise in Chromium and throws `WrongDocumentError` in embedded webviews — always wrap in `void Promise.resolve(canvas.requestPointerLock?.()).catch(() => {});` with hover-look fallback.
- **Multi-Touch Separation**: Track touch `identifier`s independently for the left virtual joystick and right swipe-look pad. Keep the right look zone's `bottom` above the bottom weapon bar (e.g., `bottom: 96px`) so it never swallows weapon taps.
- **Responsive Top Bar**: Wrap utility buttons (`flex-wrap: wrap`) and hide desktop-only pills in `body.mobile-mode` when dedicated touch buttons exist, preventing right-edge clipping on narrow screens.
- **Iterative Council Review Loop**: After reaching playable MVP, dispatch parallel specialist research subagents (World/Mechanics, Combat/Addiction, UX/Polish) to critique the live build and vote on the highest-leverage features for the next sprint.
