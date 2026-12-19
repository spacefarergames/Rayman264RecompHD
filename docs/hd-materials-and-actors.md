# Raster materials and character adapters

The water pass runs in the ordinary raster material shader. Three low-frequency wave layers perturb the mesh’s original UVs, with view-angle Fresnel response, environment tint and moving highlights. Original alpha, coverage, depth and native fog blending remain in control. It uses an approximate sky/canopy environment, not reflected off-screen actors or a ray-tracing path.

Level Texture Depth adds bounded, texture-derived shading to opaque level meshes. It changes perceived relief rather than displacing collision or geometry. The existing AO pass gains a fixed larger sample ring at Balanced/High quality; Performance and Compatibility reuse the four nearby depth samples. Raster planar shadows remain available for characters and nearby compact geometry. Screen-space shading cannot include hidden geometry.

Graphics contains Water Motion, Water Reflections, Level Texture Depth, Ambient Occlusion and the existing shadow controls. Zero strengths restore original materials. Reviewed water hashes limit the material pass to known water; live framebuffer copies, UI rectangles and generated actor meshes are excluded from level relief.

The Rayman mouth cavity, teeth and tongue retain their source atlas, driven by the original mouth deformation surface. Eye UVs keep their orientation and tracking while excluding the native skin/ink border.

Globox, Henchman 800, Razorbeard and Ly have separate model toggles. The game supplies the original part transforms; the adapter replaces visual geometry only. NPC parts preserve their source shape, transferring common motion without exaggerating low-poly facial morphs. Native facial billboards and unrecognized variants remain available; complete NPC expression retargeting is not claimed. Razorbeard replaces only the hat. His body, face, animations and chair remain native.

Identical material images share one GPU atlas. Model images upload through RT64’s existing queue; the original model remains visible until textures are ready. Actor draws retain their source order before later overlays, and sprite ranges account for multiple inserted materials. Shared material batches retain unsupported triangles instead of discarding the supported HD parts. Character association distances come from the native part bounds, including room for animated extremities.

See [model credits and reproduction commands](../assets/models/ATTRIBUTION.md). New features are development changes after the published 1.0.3 package; that release has not been replaced by this work.

The optional pack preparation tool doubles the existing HD PNGs with Upscayl Lite, restores alpha from the original HD pack, verifies exact output dimensions and rebuilds the RTZ. A backup precedes installation. Doubling both axes increases uncompressed texture storage by approximately four times.

## Development captures

![Globox with native animation](screenshots/globox-hd.jpg)

![Razorbeard with only the HD hat enabled](screenshots/razorbeard-hd-hat.jpg)

![Raster water shading in the Woods of Light](screenshots/raster-water.jpg)

[Validation and limits](validation-materials-and-actors.md).
