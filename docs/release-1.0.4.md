# Rayman 2 HD Recomp 1.0.4

Version 1.0.4 adds character fixes, reactive raster water, broader level shadows and HD boot-screen presentation. The Windows download bundles 1,169 active texture replacements, including the upgraded 2x HD pack, Upscayl Lite and the Microsoft C++ runtime. Import your own supported USA ROM; no ROM is distributed.

- **Rayman:** the outer face keeps its source skin atlas, avoiding the dark chin patch from native mouth-texture projection. The cavity/teeth/tongue atlas is retained. Jaw-region bindings follow the native facial surface. Both hair pieces and native eye/eyelid animation remain supported.
- **Globox:** native head/jaw deformation transferred to the HD face, a stable torso anchor, original eye layers and a body signature independent of eye/blink UVs.
- **Ship guards:** HD guards are temporarily disabled, including for existing profiles. Ship guards use the original game models while the replacement is corrected.
- **Razorbeard:** only the HD hat is replaced; his original body and face remain intact. Ly keeps the corrected association bounds and deforming-tail matching.
- **Water:** layered animated normals, filtered GGX-style highlights, Fresnel sky/canopy response and actor-reactive ripples near reviewed water surfaces. More reviewed water formats/textures are recognized. Reactive Water Ripples has its own Graphics/RecompLauncher switch.
- **Shadows:** soft projected shadows now include bounded vertical clusters from large level meshes. Wider contact shadows, local AO and texture depth supplement the native lighting. Ray tracing is not required.
- **Boot/title:** static Expansion Pak, Rayman 2 title and Ubisoft images redraw when their prebuilt HD replacements become ready. Loading replacements works with capture disabled; reviewed boot images also remain eligible after gameplay. Live gameplay and transition framebuffers retain their current contents.
- **Distribution:** the upgraded pack and regenerated RTZ are bundled. RecompLauncher settings, model credits, README and additional screenshots are included. Existing screenshots remain.

Extract the entire Windows ZIP to a writable folder and run **Rayman2Recompiled.exe**. Keep saves/settings when updating; defaults are seeded only when missing. HD Rayman, Globox, Ly and the Razorbeard hat are enabled on new installations; HD guards remain disabled. Background upscaling, a 60 FPS cap, Balanced effects and Stable audio buffering remain the defaults.

The reflections use a lightweight environment approximation; they do not trace off-screen objects. Projected shadows use visible nearby geometry, with fixed budgets. This is not a full fluid simulator or a complete replacement for offline/global shadow maps. Rendering requires an RT64-supported Direct3D 12 or Vulkan driver; new AI inference requires Vulkan.

See [validation](validation-1.0.4.md), [feature details](hd-materials-and-actors.md), [RecompLauncher support](recomplauncher-support.md), and [SAB64 model credits / CC BY 4.0](../assets/models/ATTRIBUTION.md).
