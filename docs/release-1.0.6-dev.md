# Rayman 2 HD Recomp 1.0.6 development build

- Optional animated, sprite-derived 3D Lum volumes retain native artwork, glow and animation, with shallow wing articulation and ordinary depth testing.
- Object Draw Distance offers Original, Extended (2x, default) and Far (3x) fades for loaded Lums, cages, actors and props.
- Small/distant and over-budget Lums retain their native rendering. No ray tracing or extra AI inference is required for the models.
- Graphics controls disable when their parent effect is off; unavailable HD guards remain off. Compound dependencies update together, and keyboard focus has a gold highlight.
- Native rectangle interpolation, UV orientation, material order and later HUD vertex ranges are preserved. The depth adapter accounts for per-level render scale.

This is a local development build. Read [collectible details and validation](collectibles.md) for the camera-facing model presentation, limits and tests. Final menu-interaction and fresh audio timing checks were interrupted when Computer Use was stopped. Existing saves, settings and the HD texture pack are retained when installing.

Superseded by the [1.0.6 release](release-1.0.6.md); final checks are documented in [release validation](validation-1.0.6.md).
