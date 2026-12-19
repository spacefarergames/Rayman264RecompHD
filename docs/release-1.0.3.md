# Rayman 2 HD Recomp 1.0.3

The Windows download includes 1,163 HD texture replacements and Upscayl Lite 4x. Extract the whole ZIP into a writable folder and run Rayman2Recompiled.exe. Import your own supported USA ROM on first launch. Existing players should keep their saves and settings.

- HD Rayman is enabled by default. The optional model is adapted from SAB64’s promo-art model to the original animated body parts and deformation cages. Toggle it in Graphics. Original rendering remains available for unrecognized variants; gameplay and collision use the original simulation.
- Soft raster planar shadows for animated character parts and nearby compact opaque objects/level meshes. Ground-triangle clipping and feathered edges need no ray-tracing path. Native blobs are removed conservatively only when recognized and replaced. Large combined level meshes use the existing contact-shadow path.
- RecompLauncher direct ROM setup, shared data root, HD graphics settings, save backups and folder actions. Any N64 byte order and a ZIP containing one ROM share the native importer.
- Correct model material opacity, native lighting and fog composition; preserve the original mesh for renderer interpolation and object matching.
- 25 reviewed vegetation profiles: texture-matched curved grass, broad leaves and ferns, with fixed roots and slower forest motes.
- 313 upgraded soft-alpha textures for translucent effects. Binary cutouts retain their original coverage. Prebuilt pack entries survive background capture and repair scans.
- Auto GPU Compatibility selects a simpler effects path for integrated/shared-memory and low-memory GPUs. Lighting, bloom, AO and contact shadows remain available. Enhanced shader creation failures fall back to Compatibility.

Background upscaling is enabled by default. Original textures remain visible until new replacements finish; the included pack is ready immediately. New AI jobs require Vulkan. Fast mode increases throughput and GPU contention; Background or After Play is recommended while playing.

Known limits: screen-space lighting/AO/contact shadows depend on visible depth; water uses approximate environment reflections. The HD model uses native deformation cages, with conservative fallback, rather than a new animation system. No complete playthrough or testing of every GPU has been performed. A GPU/driver supported by RT64 is required.

Credits and licenses are included in THIRD-PARTY-NOTICES.txt and assets/models/ATTRIBUTION.md. The public download contains no ROM or save data.

RecompLauncher data now uses `recompdata` (including saves/settings/logs) and `recompdata/cache/hd` for new captures. The previous manifest listed three alternative save roots; the actual Windows portable save folder was its first entry, which now maps to `recompdata/saves`. Nonportable preview users should restore their previous save backup manually into that folder. Standalone saves/settings stay in their existing place. Release defaults are now kept in `defaults/` and copied only when settings are missing.

The HD face uses the original animated eye/mouth materials and UVs, fitted to the HD facial surfaces with proportion-scaled deformation. Both hair pieces use the source model’s repeating texture sampler. Live upscaling now yields to frame/audio pressure even in Fast mode. New installations use a 60 FPS cap, Background upscaling and the Stable audio buffer.

The HD eye mapping insets the native texture’s outer skin border so it does not wrap around the eye globe as a side lid. The original vertical UV orientation, horizontal blink seam and animated material changes are retained. Native close-up captures verify open and closed eyes; no UV rotation is applied.
