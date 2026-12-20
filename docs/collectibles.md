# Lum models and object visibility

The 1.0.6 development build adds **Animated 3D Lums** and **Object Draw Distance** to Graphics and the RecompLauncher manifest.

- **Animated 3D Lums:** on by default. Subdivided front/back surfaces give the original Lum artwork depth, with shallow articulated wings. Textures, colours, native animation frames, glow, position and collection remain tied to the original world object. The model retains the native camera-facing presentation. It is a sprite-derived volume, with detail supplied by the original artwork and available HD replacements.
- **Object Draw Distance:** Extended (2x) by default. Original restores the native near/far fade distances; Far requests 3x. Limits are scaled together to fit the engine's byte range without collapsing the fade interval. This affects loaded actors and props, including Lums and cages. Sector streaming and camera clipping remain active.

Only world Lums are replaced: native object identity, rectangle bounds and primitive depth identify each draw. HUD icons, menu cursors, unrelated particles and framebuffer images retain their existing rendering. The model reuses both native Lum texture tiles, rather than assuming a single texture. Small sprites and over-budget draws keep their native appearance. Performance quality uses fewer subdivisions and a smaller per-frame model budget.

The sprite projector uses world units; scene projection matrices can use a 32x or 64x render scale. The volume converts between them before changing depth. Native rectangle interpolation and material ordering are retained. Source triangle counts are tracked separately so additional model vertices cannot shift later HUD/rectangle draws. Two translucent surfaces share the original opacity through the relation `(1 - surface_alpha)^2 = 1 - original_alpha`.

Graphics-menu polish disables dependent controls when a parent feature is off, handles compound normal-map/texture conditions together, and keeps unavailable HD guards disabled and displayed as off. Menu focus uses a consistent gold highlight.

## Validation

Nine C++ checks passed, including collectible fade limits, Original mode, identity isolation, UV orientation/bounds, native-to-render scale invariance, 3D depth, wing articulation, alpha composition and invalid-input fallback. The existing 67 Python checks and compiled null-object query regression passed. Eight post-processing shader permutations and the modified native raster shader variants compiled. Runtime patches reproduced 65 files byte-for-byte; RecompLauncher schema validation passed.

Native captures exercised Woods of Light and Fairy Glade with camera movement, transitions and the existing effects. Diagnostics confirmed the two-texture Lum material and generated 3D volumes. The final development build also launched and was observed during manual play. Desktop testing was stopped with the physical Escape key, so the final menu-toggle roundtrip and a fresh WASAPI/audio timing run were not completed. Full-game and additional-GPU coverage is not claimed.

No new GitHub release is published by this development update. The existing 1.0.5 release and texture pack remain available.
