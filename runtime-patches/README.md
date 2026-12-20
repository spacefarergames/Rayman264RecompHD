# runtime-patches

This game's own changes to the submodules, applied on top of N64Recomp-browser's patches, in order of name, by
`apply.cmake` here when `CMakeLists.txt` configures and when `tools/build_n64recomp.sh` runs. A new change is a new
file per submodule, `<submodule>-<n>-<what>.patch`, numbered after that submodule's highest, with a line here.

- `RecompFrontend-1-automatic-hd-textures.patch`: when the HD launcher sets
  `RAYMAN2_HD_ROOT`, capture RT64 textures there and reload the generated replacement
  database every five seconds when it changes, with explicit texture mods taking priority.
- `RecompFrontend-2-hd-load-status.patch`: report the number of replacement hashes
  resolved by RT64 when the generated HD pack loads, to verify pack activation.
- `RecompFrontend-3-hd-v1-settings-and-branding.patch`: branded launcher and asynchronous
  preparation of incremental HD replacement updates.
- `rt64-4-hd-v1-effects-and-streaming.patch`: bounded background texture capture,
  nonblocking incremental replacement insertion, adjustable bloom, depth-based dynamic
  relighting and screen-space contact shadows with MSAA-compatible depth snapshots,
  camera/projection metadata passed through workload packets, reviewed-turf reactive
  grass geometry and forest motes. Windows paths with spaces use explicit shader
  include dependencies because DXC emits unescaped depfile paths.

- `N64ModernRuntime-1-sp-done-after-display-list.patch`: ultramodern tells the game a graphics task's RSP work is
  done once RT64 has read its display list, not as the task starts. The game changes what a list reads as soon as
  the RSP is done, so with the early message a slow renderer (lavapipe, a page on a busy host) read a list being
  rewritten: RT64 crashed reading it, or found no GBI for the task.
- `rt64-1-cpu-writes-into-a-shown-framebuffer.patch`: what the CPU writes into the framebuffer the VI shows reaches
  the screen. A present carrying those writes shows that framebuffer, not the frames RT64 interpolated from the list that
  drew it, which don't hold them: with MSAA (2x by default) every frame shown at the display's rate came from those. And
  a present dropped for a newer one still writes its changes into the framebuffer: each is RAM's difference from the
  one before, so a dropped one was lost for good. And a framebuffer at the VI's address that isn't as wide as the VI's or
  of its pixel size is shown from RAM, as when RT64 has none there: the VI gives it none of the CPU's changes, and it
  held a picture from before. The scene transition, which blacks out the last frame from the CPU, showed that frame
  still and cut to black, or stopped its blotches partway; and the title screen, at the address of the 3D frames at
  another width, showed the last 3D frame until the next level's transition cut it to black.
- `rt64-3-a-body-whose-translation-jumped-is-drawn-whole.patch`: under RT64's automatic interpolation, a transform
  whose translation isn't interpolated (it moved too far, or turned back) isn't rotated halfway either, but drawn where
  it is. Its rotation was always interpolated, so in the Woods of Light's opening shake, where every world matrix turns
  back and forth each frame, the level's mesh, its origin far from its ground, swung about that origin in the frames
  between and most of the ground left the picture.

- `N64ModernRuntime-2-embedded-local-rom.patch`: accepts caller-owned immutable ROM
  bytes after validating the registered game's hash. Stored-ROM checks and loading
  use that image directly without extraction. The optional Windows RCDATA resource
  is generated locally by R2_EMBED_ROM and contains no bytes in the source patch.

- `rt64-5-vegetation-effects-compatibility.patch`: reviewed HD material palettes,
  curved grass, folded broad leaves, ferns, and a reduced post-processing pipeline
  selected automatically for integrated/shared-memory and low-memory devices.
- `rt64-6-hd-rayman-actor.patch`: optional promo-art actor replacement driven by
  native render transforms/deformation cages; asynchronous PNG uploads, ordered
  texture ranges and safe original-part fallback.

`rt64-7-soft-planar-shadows.patch` adds bounded ground-clipped raster silhouettes with feathered coverage, settings and conservative native decal suppression. No ray tracing.

`RecompFrontend-4-recomplauncher-data.patch` honors the shared data root and loads the shipped texture pack read-only beneath generated replacements. `N64ModernRuntime-3-zipped-rom-import.patch` adds bounded single-ROM ZIP import through the existing byte-order normalization and validation.

`N64ModernRuntime-4-missing-config-defaults.patch` supplies option defaults before invoking custom parsers for missing native JSON keys, allowing launcher-created partial settings.


- `rt64-8-animated-face-performance.patch`: native Rayman eye/mouth animation surfaces, repeating model UVs, cached terrain chunks and reduced actor CPU overhead.
- `rt64-9-water-materials-face.patch`: raster water waves/environment reflections, opaque level texture relief, broader quality-dependent AO, fitted eye UVs and the HD mouth interior atlas.
- `rt64-10-hd-character-actors.patch`: independently toggleable NPC adapters, material namespaces, per-actor framebuffer generation masks, native-part matching and ordered replacement draws. Shared head/beard fitting lives in the preparation tool.

The patch applier uses natural numeric ordering so patch 10 follows patch 9. Closed eyelid variants in the source models are omitted from neutral NPC rendering; original rendering remains the fallback for unknown parts.

`rt64-11-release-104-faces-water.patch` adds facial deformation and material support on HD surfaces, boot-image redraws, reactive raster water and bounded level shadow coverage. Apply in numeric order after patch 10.

`rt64-12-face-variants-texture-edges.patch` adds referenced-vertex facial binding, ordered material reuse, jaw/phoneme support, native eye materials, palette variants, family-part scale checks, continuous HD sampling and conservative shadow assembly. Apply after patch 11. The final-boss script query fix is a game hook in `us.toml`.

`rt64-13-normal-maps-raster-materials.patch` adds a separate hash namespace for generated normal maps, asynchronous texture-cache loads, viewport-aware view reconstruction, tangent-space raster shading and bounded surface shine. Opaque 3D surfaces only; native material constants and framebuffer transitions retain their original path.

`rt64-14-collectibles-visibility-and-models.patch` adds bounded native Lum identity records and sprite-derived volume geometry, preserving UVs, depth, material tiles, opacity and rectangle interpolation. It keeps source raw vertex counts separate from replacement geometry.
