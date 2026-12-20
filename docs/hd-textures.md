# Rayman 2: HD Recomp 1.0.3 (Windows)

Spacefarer Retro Remasters. The launcher includes the Rayman 2 logo, HD RECOMP tagline
and the application version. Logo attribution is in `assets/branding-attribution.txt`.

The Graphics tab includes Dynamic Lighting, Bloom, Real-time Contact Shadows, HD
Textures, Asynchronous Texture Capture, Capture Text/Logos/2D Assets, and Upscayl GPU Budget.
Lighting and shadows are depth-based screen-space effects: they respond to visible
geometry and do not trace objects outside the camera view. All three effect sliders
can be set to zero to restore the original presentation.

Build this checkout following README.md with your Rayman 2 USA ROM. The runtime patch
adds capture and automatic replacement loading. The bundled executable starts the
Upscayl Lite worker itself; Launch HD.cmd also provides a console with progress.
Run `powershell -ExecutionPolicy Bypass -File tools/make_hd_bundle.ps1 -GameDirectory <release-folder>`
to bundle the game, the installed Upscayl command-line backend and Upscayl Lite 4x model.
Omit GameDirectory to stage the HD tools before the game is built.

The public release uses normal ROM import, includes no ROM, and bundles 1,163 supplied HD replacements. The worker preserves prebuilt entries instead of wiping or recomputing the pack on first launch.
Optional private source builds may embed a validated local image through R2_EMBED_ROM;
such executables must remain private. Generated resources are ignored by Git.

During play, RT64 textures, including menu, HUD, and other 2D/UI textures,
go into `hd/dump` in the game's data folder as they are used; visit the screens and
menus you want captured. Memory snapshots are queued to a bounded background writer;
when the queue is full, capture retries on the texture's next use without waiting for disk.
Text and 2D capture are enabled by default, including palette and alpha textures.

**Background** is the default GPU budget: small throttled batches produce replacements
that become visible during play. CPU-drawn pre-menu screens are prioritized. **Fast**
finishes the queue sooner using larger batches, but competes more with rendering.
**After play** is available if GPU contention is a problem: existing HD textures stay
enabled, and new captures are processed after closing the game. Quick restarts pause
the previous session's pending GPU work in that mode.
Upscayl Lite runs in a separate process below normal priority. You need a Vulkan-capable GPU.

The renderer checks for completed replacements on a background thread every second and inserts them in bounded nonblocking batches. Live updates preserve the
active pack, do not clear its GPU textures, and defer if a renderer lock is busy.
Existing HD textures are available again at the next launch.

After exiting, `hd/Rayman2-HD.rtz` bundles the completed replacements. Only textures
encountered while playing are captured; this cannot produce a complete game pack
without visiting every level and scene. The worker decodes RT64's TMEM and tile
metadata to PNG, including palettes and alpha. Oversized raw-TMEM fallback textures
and YUV textures are skipped. Color is processed by Upscayl Lite; alpha is restored from the original texture at 4x, preserving cutouts, opacity and translucency. Existing cached outputs are repaired when their source is available; tiled art may need manual cleanup.
CPU-drawn boot screens such as Expansion Pak notices are captured separately from TMEM before the first display list,
decoded from word-swapped RGBA16/RGBA32, and replaced as complete images once ready.
The original image stays visible while processing; subsequent visits can use the cache. Whole-screen capture/replacement stops permanently when rendering starts, so gameplay framebuffer copies, fades and transitions remain live.
Failures are reported in `hd/worker.log` (direct executable launch), the console
(Launch HD.cmd), and `hd/upscayl.log`, with retries after a minute.
Captured and generated game assets are ignored by Git.

The worker processes two textures per invocation in Background mode and up to 16
after play or in Fast mode, avoiding a Vulkan/model restart for each tiny image.
The decoder follows the pinned RT64
shader's TMEM addressing, odd-row word swap, split RGBA32 channels and TLUT palettes.

The staging script includes the official Python 3.12.10 embedded Windows runtime
(downloaded once into build/python-runtime), so no separate Python installation is needed.
The game executable must be built from this modified checkout; an upstream release
does not include the capture/live-loading patch. Builds without the bundled tools
retain normal upstream behavior. User-selected texture mods take priority over generated HD.

With `portable.txt` beside the game, settings, saves, the ROM selected through the
launcher, and `hd/` stay in that folder. Otherwise direct launch uses the game's
normal per-user data folder. Launch HD.cmd always uses `hd/` beside the executable.
After closing the game, allow the worker to finish its remaining captures and export
the pack before moving the folder. Upscayl Lite is the only bundled model.

The Upscayl backend and model are copied from your installed Upscayl for this personal
bundle. Before redistributing a bundle, include the applicable upstream licenses,
notices and corresponding source as required by their licenses:
https://github.com/upscayl/upscayl-ncnn and https://github.com/upscayl/upscayl.
The staging command does not publish or upload any files.

The launcher uses the supplied Rayman artwork with a slow background drift, gold and teal
buttons, Chiaro lettering and animated panel entrances. Menu panels use a preblurred
version of the artwork so the blur does not add a full-screen GPU pass during play.

Reactive Grass and Forest Particles are enabled by default, with independent density
controls in Graphics. The turf profiles are documented in assets/grass-surfaces.json.
Placement uses reviewed texture identities and walkable turf triangles. Roots are
clipped barycentrically in the original mesh coordinates and reuse the terrain
transform, including RT64 camera interpolation. A quantized density scale prevents
fixed-point camera rounding from moving the local lattice. No blades are placed based on
screen color. Green walls, water and props are excluded. Blade geometry is depth-tested,
wind-animated, bent near the camera's tracked Rayman position and released with spring-like
recovery. Grass samples the original turf palette and interpolated surface shade, with independently
varied blade height and width. Nearby roots receive priority; grass smoothly shrinks
out at its geometry budget or between 20 and 30 world units. Geometry and mote budgets
bound the work. Forest motes stay near the same accepted terrain, fade near the camera,
and drift slowly before drawing beneath HUD and transition overlays. Other grass textures need review before
being added to the whitelist.

Dynamic Lighting reconstructs surface normals from the color framebuffer's
paired depth image and projection. Each rendered color frame, including each
interpolated/MSAA result, retains its own depth snapshot. Presentation never reads
the shared live depth buffer after another frame can overwrite it. During gameplay the held native camera converts
these positions to world space, keeping the animated light consistent when the camera
turns. The renderer's 32-to-1 camera scale is derived from its projection. It uses the shorter neighbor difference at edges,
rather than amplifying raw depth quantization. Bloom extracts bright linear color with
a soft knee and uses a two-dimensional weighted disk kernel. These remain screen-space
effects: hidden geometry and off-screen lights cannot be included.

Attract demos retain the recorded input stream's own millisecond timesteps. Playback
cooperatively yields until that recorded time has elapsed in real time, while audio
and other emulated threads can run. Normal gameplay is not rate-limited by this fix;
slow frames and playback restarts reset the pacing deadline without a fast catch-up burst.
The native timing regression test is tools/test_demo_timing.cpp, linked with
src/game/demo_timing.cpp and a test-only cooperative-yield stub.

## Environment and performance controls

Balanced uses eight bloom samples and four contact-shadow samples. Performance uses
four and two. AO reuses the normal reconstruction samples. Water preserves native
alpha/depth blending and adds waves and an approximate sky/canopy reflection.
Grass uses curved, leaning blades with varied dimensions and simpler distant geometry.
Reviewed leafy walls receive folded leaves. Motes spawn on foliage independently of grass.

Sound buffering: Low 32 ms, Balanced 50 ms, Stable 80 ms. Continuous resampling retains
filter history across packets. Startup and recovery prime the queue before unpausing.
Background Lite jobs process one image with small tiles, below-normal priority, and
cooldowns proportional to job duration. Fast increases GPU contention.

Framebuffer replacement accepts stable CPU-rendered screens, including boot screens;
live 3D buffers and transitions are excluded to prevent frozen overlays.

## 1.0.1 stability update

Camera reads wait for the small publication copy instead of treating contention as
missing camera data. Immutable terrain lattice samples are cached with a bounded
capacity; wind, color, reaction and source-matrix ownership remain live.

The worker reads performance.json written by a separate low-frequency monitor.
Background pauses after missed present deadlines or an audio underrun and resumes
when pressure clears. Status older than three seconds is ignored. While gameplay
is active, source images larger than 128x128 wait for menus or after play. Background
uses 32-pixel tiles and longer cooldowns. Unchanged PNG fingerprints are cached.

Framebuffer stability now gates selecting replacements, as well as dumping them.

## 1.0.2 composition and lighting

Vegetation follows the complete world scene for its camera, before foreground UI
and framebuffer effects. Blades are 20% taller. Depth selection favors the primary
native depth-writing scene rather than later UI or effect passes.

Rayman 2 embeds its camera in model-view matrices. Lighting now follows the dominant
scene transform's interpolation as well as projection/aspect interpolation. Its
positions are camera-relative, and normals use continuous surface differences over
several native pixels. A fixed world key light and soft player-following fill replace
the time-based light sweep. These remain screen-space enhancements.

CPU-only boot notices can follow an early 2D list. Whole-image replacement is latched
off after the first depth-writing perspective scene, so gameplay transitions cannot
reactivate it. Normal text/HUD/logo texture replacement remains enabled.

Development input scripts support `seconds hdset lightingPercent vegetationFlag`
for unattended rendering comparisons. This changes runtime values only.


## 1.0.3 pack, foliage and model

The bundled pack is available immediately in `hd/pack`; the worker seeds its state from that manifest and
marks existing entries as prebuilt. Mutable worker state is not shipped. Newly seen textures still use the bounded
asynchronous capture/worker path. Alpha policy 2 reconstructs fractional native
intensity/IA fades with pixel-centered bilinear interpolation and keeps binary
cutout masks exact. The supplied pack includes 313 upgraded soft-alpha images.

`assets/hd-vegetation.json` records 25 reviewed material profiles with sampled HD
RGBA palettes. UV sampling excludes cutout holes, brown branches and stone. Ferns
and folded broad leaves use different shapes; grass has wider arching ribbons,
varied sizes and fixed terrain roots. Compatibility mode reduces distant detail.

Graphics > HD Rayman Model controls the attributed promo-art replacement. Its
part transforms and deformation cages come from the original rendered actor, so
movement, attacks, collision and animation clocks stay native. Stable vertex
loads avoid material-cache reorder deformation. Unrecognized mesh variants retain
the original rendering. Source-model hidden surfaces respect material alpha.

GPU Compatibility defaults to Auto. The reduced shader path keeps lighting,
bloom, AO and contact shadows using fixed small sample counts and an ordinary
32-bit framebuffer on integrated/shared-memory or low-memory hardware. Shader
creation failure also selects that path. This does not add support for GPUs that
cannot run RT64 itself, nor a CPU inference backend for Upscayl.

HD Rayman defaults to enabled. Soft Planar Shadows projects bounded compact native meshes along a stable key-light direction onto visible ground triangles. Projected hulls are clipped at real triangle boundaries; an outer coverage ring feathers their edges. Receiver-local coordinates keep decals attached as the camera moves. Object and Geometry Shadows includes nearby compact opaque meshes, not an entire global shadow map. Budgets and distance fades limit work. Unrecognized native shadow decals stay as a fallback.

Under RecompLauncher, `RECOMPLAUNCHER_DATA` takes priority over portable mode. Saves/settings/logs use that directory; new texture jobs use its `cache/hd`, and the installed `hd/pack` remains a read-only baseline below generated replacements and explicit mods. The worker skips AI jobs already covered by that baseline. Standalone uses its existing HD cache location.

## Normal maps (1.0.5)

The bundle contains 1,451 colour textures and 1,451 generated normal maps. Normal Maps, Normal Depth and Surface Shine are in Graphics. Defaults are on, 25% depth and 12% shine. Opaque 3D surfaces receive bounded tangent-space shading; menus, logos, text, translucent effects and framebuffer transitions are excluded. Maps are luminance-derived approximations, capped at 256 pixels and asynchronously cached. New Upscayl Lite outputs receive maps automatically; no extra AI model or ray tracing is needed. Disable Normal Maps to use the previous relief path.
