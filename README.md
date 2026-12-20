<p align="center"><img src="assets/rayman2-logo.png" width="420" alt="Rayman 2"></p>
<h1 align="center">HD RECOMP Ã‚Â· 1.0.6</h1>
<p align="center"><a href="https://recomplauncher.com/game/rayman264recomphd"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a></p>
<p align="center"><b>SPACEFARER RETRO REMASTERS</b><br>A native PC adventure with automatic HD textures and living environments.</p>
<p align="center"><a href="https://github.com/spacefarergames/Rayman264RecompHD/releases/latest"><img alt="Download Windows" src="https://img.shields.io/badge/DOWNLOAD-Windows_x64-f2b535?style=for-the-badge"></a></p>

![HD menu artwork](assets/menu-background.png)

An unofficial, AI-assisted fork of [n64hub/rayman-2-recomp](https://github.com/n64hub/rayman-2-recomp), built on N64Recomp, N64ModernRuntime, RT64 and RecompFrontend. Game and characters Ã‚Â© Ubisoft. Independent of Ubisoft and the upstream projects.

## New in 1.0.6

**Animated 3D Lums Ã‚Â· extended object visibility Ã‚Â· polished Graphics controls**

Lums gain sprite-derived 3D depth and gently articulated wings while retaining the original artwork, glow and animation frames. **Graphics Ã¢â€ â€™ Animated 3D Lums** switches the effect on or off. Small or over-budget Lums retain their original rendering; the models keep the game's camera-facing presentation.

**Object Draw Distance** offers Original, Extended (2x, default) and Far (3x). Loaded Lums, cages, actors and props fade farther away, within the engine's limits. Sector streaming and camera clipping remain active. Graphics controls now disable together when their parent effect is off, with clearer keyboard focus and unavailable HD guards shown as off.

The Windows download bundles **1,451 HD textures, 1,451 normal maps, the RTZ and Upscayl Lite**. No extra download is needed for the texture pack. The public build imports your own supported ROM.

[Release notes](docs/release-1.0.6.md) Ã‚Â· [Validation and limits](docs/validation-1.0.6.md) Ã‚Â· [Lum details](docs/collectibles.md) Ã‚Â· [RecompLauncher](https://recomplauncher.com/game/rayman264recomphd)

![HD Rayman, Lums and Fairy Glade vegetation](docs/screenshots/fairy-glade-lums-106.jpg)
![HD Rayman in the Woods of Light, 1.0.6](docs/screenshots/woods-hd-rayman-106.jpg)
![Animated Lums and object draw distance in Graphics](docs/screenshots/graphics-lums-106.png)

## Retained from 1.0.5

**1,451 HD textures + 1,451 normal maps Ã‚Â· 282 added end-game textures Ã‚Â· softer edges**

Rayman's talking mouth uses the HD jaw rig and a separate red interior. Ly follows the native blinking material, and Uglette retains her pink colours. Facial parts are matched across native material batches; nearby Globox-family characters are checked against their own scale.

The final-boss attack fix handles a missing script object without discarding the evaluator's continuation. Rayman's part shadows combine into one silhouette, and oversized level-shadow clusters are rejected. Transparent texture borders receive colour padding and a one-texel coverage treatment; replacement sampling is continuous while framebuffer COPY operations retain their original rules.

Generated normal maps add subtle surface depth and restrained shine without ray tracing. **Graphics Ã¢â€ â€™ Normal Maps, Normal Depth and Surface Shine** control the effect. Maps load asynchronously, fade with distance and apply to opaque 3D surfaces; menus, text, logos and framebuffer transitions remain flat. Generated depth estimates are artistic approximations rather than authored geometry.

[Release notes](docs/release-1.0.5.md) Ã‚Â· [Validation and limits](docs/validation-1.0.5.md) Ã‚Â· [Open in RecompLauncher](https://recomplauncher.com/game/rayman264recomphd)

![Fairy Glade with HD textures, normal maps and vegetation](docs/screenshots/fairy-glade-normal-maps-105.jpg)
![Pink Uglette in the ending](docs/screenshots/uglette-pink-105.jpg)

## Download and play

1. Get **Rayman264RecompHD-1.0.6-Windows-x64.zip** from [Releases](https://github.com/spacefarergames/Rayman264RecompHD/releases/latest).
2. Extract the entire folder into a writable location. Run **Rayman2Recompiled.exe**.
3. Select your own **Rayman 2: The Great Escape (USA)** ROM, then play.

The Windows ZIP includes **1,451 ready-to-use HD textures and 1,451 normal maps**, enabled on first launch. No ROM is included. Supported USA revision 1.0: `.z64`, `.n64` or `.v64` (any byte order), or a ZIP with one ROM. The normalized image is 32 MiB, SHA-1 `50558356b059ad3fbaf5fe95380512b9dceaaf52`.

Upscayl **Lite 4x** is bundled. Seen textures are captured asynchronously, upscaled in the background, and loaded during play. Bundled replacements are available immediately. Newly encountered textures use their originals while the background cache fills, then switch during play. The Microsoft C++ app-local runtime is included. No separate Python or Upscayl installation is required. AI upscaling requires a Vulkan-capable GPU; rendering supports Direct3D 12 and Vulkan.

## Features

| Feature | Behavior |
|---|---|
| HD textures | Bundled pack, bounded capture queue, Lite worker and incremental replacements |
| Translucent effects | Preserved soft fades, padded transparent colours and gently antialiased cutout edges |
| HD characters | HD Rayman, Globox and Ly follow native animation. HD guards are temporarily disabled. Razorbeard replaces only his hat. Individual Graphics toggles |
| Lums and visibility | Optional animated 3D Lum volumes and Original / Extended / Far loaded-object fades |
| 2D assets | Text, HUD, logos and stable CPU-rendered boot screens |
| Grass | Texture colors, randomized curved blades, gentle wind, reactive bending and anchored roots |
| Foliage | 25 reviewed turf, broadleaf and fern profiles sampled from the supplied HD pack; slow forest motes |
| Raster shadows | Soft character/object silhouettes and nearby level geometry, broader contact shadows and AO without ray tracing |
| Normal maps | Generated surface normals, restrained roughness/shine, distance filtering and separate Graphics controls |
| Lighting | Stable camera-relative lighting, player-following fill, bloom, contact shadows and AO |
| Water | Layered waves, actor-reactive ripples, filtered highlights and Fresnel environment reflections; no ray tracing |
| Presentation | HD artwork, animated launcher, blurred panels and Spacefarer branding |
| Timing/audio | Native attract-demo pacing, continuous resampling and selectable buffering |

## Screenshots

Native Windows renderer exports. The bundled pack covers captured textures; new areas can extend it during play.

![Reactive grass and water](docs/screenshots/woods.jpg)
![Fairy Glade foliage and atmosphere](docs/screenshots/fairy-glade.jpg)

New in 1.0.3: HD Rayman, enabled by default, with the bundled pack and reviewed vegetation.

![HD Rayman in the Woods introduction](docs/screenshots/hd-rayman.jpg)
![HD Rayman, reactive grass and water](docs/screenshots/woods-hd-rayman.jpg)
![HD Rayman in Fairy Glade](docs/screenshots/fairy-glade-hd-rayman.jpg)

Native facial animation fitted to the HD eyes and mouth, including upper eyelids and blinks:

![HD facial expression](docs/screenshots/hd-rayman-face.jpg)
![HD Rayman blink](docs/screenshots/hd-rayman-blink.jpg)

Soft planar shadows, with grass hidden here to show their ground silhouette:

![HD Rayman and soft planar shadows](docs/screenshots/soft-planar-shadows.jpg)

## Settings

Defaults: **60 FPS**, **Balanced effects**, **2x MSAA**, **Background** upscaling and **Auto GPU Compatibility**. Graphics controls lighting, bloom, AO, shadows, water, grass, leaves, particles, capture and GPU budget. Sound defaults to Stable buffering; Low and Balanced are also available.

- **Background:** small jobs with cooldowns; yields after missed frame deadlines or audio underruns. Completed textures appear during play. Large UI jobs wait for menus or after play. Default.
- **Fast:** more throughput and GPU contention.
- **After Play:** defer AI GPU work until the game closes.

Auto GPU Compatibility chooses a simpler 32-bit path on integrated/shared-memory or low-memory GPUs. Compatibility retains lighting, bloom, AO and contact shadows with fewer samples; Full uses the selected effects quality. Enhanced shader creation failures fall back to Compatibility. A GPU and driver supported by RT64 are still required. Upscayl inference itself needs Vulkan; the bundled pack works without running new AI jobs.

For more headroom, choose Performance effects, lower grass density or resolution, or use After Play. Stable audio buffering adds latency to tolerate scheduling delays. Background throttling is best effort, not a hardware GPU limit.

## Scope and limitations

Lighting, AO and contact shadows use visible screen-space depth. Water approximates sky and canopy; it does not mirror offscreen objects or Rayman. Vegetation uses reviewed textures and suitable geometry. The optional HD character uses native deformation cages, with original rendering retained for unrecognized mesh variants; it does not replace gameplay code or collision. Whole-screen replacements accept stable CPU-rendered screens; 3D transitions remain live to prevent stale overlays. No complete start-to-finish playthrough has been performed. Include the level, GPU and settings in issue reports.

## RecompLauncher

The release includes a schema-validated `recomplauncher.json` for direct ROM setup, graphics settings, save backups and folder buttons. Under the launcher, saves/settings/logs use `recompdata`; generated texture caches use `recompdata/cache/hd`. The bundled pack remains read-only in the install folder. Regular standalone launch keeps its existing portable behavior. See [integration and validation report](docs/recomplauncher-support.md). Windows is tested; Linux/Proton, macOS and the live RecompLauncher UI are untested.

## Build

`git clone --recursive https://github.com/spacefarergames/Rayman264RecompHD.git`

See [upstream build guide](docs/upstream-readme.md), [runtime patches](runtime-patches/README.md) and [HD pipeline](docs/hd-textures.md). Requires a supported local ROM and upstream toolchains. CMake defaults to normal ROM import. Generated outputs and ROM files are ignored by Git.

## Credits

Thanks to [n64hub](https://github.com/n64hub/rayman-2-recomp), [N64Recomp](https://github.com/N64Recomp/N64Recomp), [N64ModernRuntime](https://github.com/N64Recomp/N64ModernRuntime), [RT64](https://github.com/rt64/rt64), [RecompFrontend](https://github.com/N64Recomp/RecompFrontend) and [Upscayl](https://github.com/upscayl/upscayl). This fork was developed with AI assistance. Upstream also documents AI-assisted development. No upstream endorsement is implied.

Code: [GPL-3.0](LICENSE). Dependencies retain their licenses; Upscayl's separate backend is AGPL-3.0. Release notices include source information. [Artwork/logo attribution](assets/branding-attribution.txt). The release includes the supplied game-derived texture pack. Additional captures stay on the player's machine. [HD model attribution and CC BY 4.0 license](assets/models/ATTRIBUTION.md).

The HD face uses the original animated eye materials and native facial deformation, fitted to the HD surfaces. The outer face keeps its skin atlas while a separately textured red cavity follows the source jaw hinge. Both hair pieces use the source model's repeating texture sampler. Live upscaling now yields to frame/audio pressure even in Fast mode. New installations use a 60 FPS cap, Background upscaling and the Stable audio buffer.

## 1.0.4 feature history

Talking-face fixes, the original guard models, HD boot logos, reactive water and broader raster shadows join the larger HD texture pack. See [release notes](docs/release-1.0.4.md), [validation](docs/validation-1.0.4.md) and [feature limits](docs/hd-materials-and-actors.md). Earlier screenshots above remain available.

### Additional 1.0.4 captures

HD Rayman with fitted eyelids and the source skin atlas restored around the mouth:

![HD Rayman face in 1.0.4](docs/screenshots/rayman-face-104.jpg)

Globox during the original conversation, with native eye layers and head/jaw deformation:

![HD Globox conversation](docs/screenshots/globox-face-104.jpg)

Fairy Glade with HD Rayman, animated water materials and soft raster shadows:

![Fairy Glade raster effects](docs/screenshots/fairy-glade-water-104.jpg)
