<p align="center"><img src="assets/rayman2-logo.png" width="420" alt="Rayman 2"></p>
<h1 align="center">HD RECOMP · 1.0</h1>
<p align="center"><b>SPACEFARER RETRO REMASTERS</b><br>A native PC adventure with automatic HD textures and living environments.</p>
<p align="center"><a href="https://github.com/spacefarergames/Rayman264RecompHD/releases/latest"><img alt="Download Windows" src="https://img.shields.io/badge/DOWNLOAD-Windows_x64-f2b535?style=for-the-badge"></a></p>

![HD menu artwork](assets/menu-background.png)

An unofficial, AI-assisted fork of [n64hub/rayman-2-recomp](https://github.com/n64hub/rayman-2-recomp), built on N64Recomp, N64ModernRuntime, RT64 and RecompFrontend. Game and characters © Ubisoft. Independent of Ubisoft and the upstream projects.

## Download and play

1. Get **Rayman264RecompHD-1.0.2-Windows-x64.zip** from [Releases](https://github.com/spacefarergames/Rayman264RecompHD/releases/latest).
2. Extract the entire folder into a writable location. Run **Rayman2Recompiled.exe**.
3. Select your own **Rayman 2: The Great Escape (USA)** ROM, then play.

No ROM or generated game texture cache is included. Supported image: big-endian `.z64`, 32 MiB, SHA-1 `50558356b059ad3fbaf5fe95380512b9dceaaf52`.

Upscayl **Lite 4x** is bundled. Seen textures are captured asynchronously, upscaled in the background, and loaded during play. First visits show original textures while the cache fills; later visits reuse completed textures. No separate Python or Upscayl installation is required. AI upscaling requires a Vulkan-capable GPU; rendering supports Direct3D 12 and Vulkan.

## Features

| Feature | Behavior |
|---|---|
| HD textures | Bounded capture queue, Lite worker, incremental replacements, original alpha masks |
| 2D assets | Text, HUD, logos and stable CPU-rendered boot screens |
| Grass | Texture colors, randomized curved blades, gentle wind, reactive bending and anchored roots |
| Foliage | Leaves on reviewed leafy surfaces; slow forest motes, including Fairy Glade |
| Lighting | Stable camera-relative lighting, player-following fill, bloom, contact shadows and AO |
| Water | Ripples, glints and view-dependent sky/canopy environment reflections |
| Presentation | HD artwork, animated launcher, blurred panels and 1.0 branding |
| Timing/audio | Native attract-demo pacing, continuous resampling and selectable buffering |

## Screenshots

Native Windows renderer exports. Texture coverage increases as you play.

![Reactive grass and water](docs/screenshots/woods.jpg)
![Fairy Glade foliage and atmosphere](docs/screenshots/fairy-glade.jpg)

## Settings

Defaults: **60 FPS**, **Balanced effects**, **2× MSAA**, **Background** upscaling. Graphics controls lighting, bloom, AO, shadows, water, grass, leaves, particles, capture and GPU budget. Sound offers Low, Balanced and Stable buffering.

- **Background:** small jobs with cooldowns; yields after missed frame deadlines or audio underruns. Completed textures appear during play. Large UI jobs wait for menus or after play. Default.
- **Fast:** more throughput and GPU contention.
- **After Play:** defer AI GPU work until the game closes.

For more headroom, choose Performance effects, lower grass density or resolution, or use After Play. Stable audio buffering adds latency to tolerate scheduling delays. Background throttling is best effort, not a hardware GPU limit.

## Scope and limitations

Lighting, AO and contact shadows use visible screen-space depth. Water approximates sky and canopy; it does not mirror offscreen objects or Rayman. Vegetation uses reviewed textures and suitable geometry. Whole-screen replacements accept stable CPU-rendered screens; 3D transitions remain live to prevent stale overlays. No complete start-to-finish playthrough has been performed. Include the level, GPU and settings in issue reports.

## Build

`git clone --recursive https://github.com/spacefarergames/Rayman264RecompHD.git`

See [upstream build guide](docs/upstream-readme.md), [runtime patches](runtime-patches/README.md) and [HD pipeline](docs/hd-textures.md). Requires a supported local ROM and upstream toolchains. CMake defaults to normal ROM import. Generated outputs and ROM files are ignored by Git.

## Credits

Thanks to [n64hub](https://github.com/n64hub/rayman-2-recomp), [N64Recomp](https://github.com/N64Recomp/N64Recomp), [N64ModernRuntime](https://github.com/N64Recomp/N64ModernRuntime), [RT64](https://github.com/rt64/rt64), [RecompFrontend](https://github.com/N64Recomp/RecompFrontend) and [Upscayl](https://github.com/upscayl/upscayl). This fork was developed with AI assistance. Upstream also documents AI-assisted development. No upstream endorsement is implied.

Code: [GPL-3.0](LICENSE). Dependencies retain their licenses; Upscayl's separate backend is AGPL-3.0. Release notices include source information. [Artwork/logo attribution](assets/branding-attribution.txt). Generated game textures stay on the player's machine.
