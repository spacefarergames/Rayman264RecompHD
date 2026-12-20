# Rayman 2 HD Recomp 1.0.5

The Windows ZIP includes the current end-game cache: **1,451 active texture replacements**, 282 more than 1.0.4, plus **1,451 generated normal maps** and a regenerated RTZ. Upscayl Lite and the Microsoft C++ runtime are bundled. Extract the entire ZIP and import your own supported USA ROM. No ROM is distributed.

- **Talking Rayman:** source jaw weights and hinge motion follow the native facial pose. The cavity, teeth and tongue have their own interior atlas. The face skin is not painted with the native mouth texture, preventing the dark chin patch.
- **Facial batching:** six/nine-vertex face surfaces are matched from referenced native vertices, including shared material batches. Facial replacements stay beside their original material loads so textures and palettes remain ordered correctly.
- **Ly:** structural head matching ignores animated facial probes, and the HD eyes follow native material/UV state. Static duplicate pupil meshes are omitted. The head uses its primary structural draw rather than a blink overlay's state.
- **Uglette:** native palette/material colours distinguish the pink character from blue Globox. Associated HD parts retain the variant, with scale checks to reject mismatched parts on nearby family members.
- **Final boss:** a null script-object query no longer reads NULL+4. Its continuation, output object and callee registers are preserved. The fix follows the supplied 1.0.4 crash report.
- **Normal maps without ray tracing:** optional tangent-space normal maps add modest depth and shine on opaque 3D surfaces. Graphics has Normal Maps, Normal Depth (25%) and Surface Shine (12%). Maps are capped at 256 pixels on the longest side, loaded through the asynchronous cache, and filtered with distance. UI, text, logos, translucent effects and framebuffer copies are excluded. Luminance-derived normals approximate relief; they do not change collision or geometry. Newly upscaled textures receive maps automatically.
- **Texture edges:** all active replacements were checked. Transparent RGB borders are padded; binary masks receive a symmetric one-HD-texel edge treatment. Opaque artwork and existing translucent fades remain intact. Continuous HD sampling softens point-filtered replacement edges; native/COPY sampling stays unchanged.
- **Shadows:** Rayman's animated parts cast one combined silhouette, avoiding stacked dark shadows. Actor geometry is excluded from ground receivers; oversized level clusters are rejected and level-shadow opacity is reduced.
- **Presentation:** updated README, additional screenshots, validation notes and the direct [RecompLauncher game link](https://recomplauncher.com/game/rayman264recomphd). Older screenshots and releases remain available.

HD guards remain disabled. Razorbeard still replaces only his hat. Gameplay movement, attacks and collision remain native. Keep saves/settings when updating; defaults initialize only missing files.

The separate RTZ download is optional: the Windows ZIP already contains the pack and RTZ. `SHA256SUMS.txt` verifies the downloads. New AI jobs require Vulkan; the bundled pack is available immediately. Reflections and shadows remain raster approximations, without ray tracing.

See [validation](validation-1.0.5.md) and [model credits](../assets/models/ATTRIBUTION.md).
