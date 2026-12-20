Rayman (Rayman 2 Promo Art), by SAB64

Source: https://sketchfab.com/3d-models/rayman-rayman-2-promo-art-c52bb82cfc9a4081996f84df290f575b
Author: https://sketchfab.com/shayebouffard5
License: Creative Commons Attribution 4.0 International
https://creativecommons.org/licenses/by/4.0/

The supplied GLB records the attribution and license in its metadata. Rayman and
the original character design belong to Ubisoft.

Changes for this project: coordinate conversion, native body-part fitting and
deformation bindings; source textures extracted without AI upscaling. The game
continues to supply the original animations, transforms and simulation.

Rebuild the prepared model:

    python tools/prepare_hd_rayman.py --glb assets/models/rayman-source.glb

The adapter uses the native render mesh as a deformation cage. Its binding data
does not contain animation clips, executable ROM bytes or game logic.


## Additional character models

All four additional source models are by [SAB64](https://sketchfab.com/shayebouffard5), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/):

- [Globox (Rayman Arena Promo Art)](https://sketchfab.com/3d-models/globox-rayman-arena-promo-art-ec10f55a7f144609bd66eedfd6d64c26): edited from the Rayman 3 model to match the classic design.
- [Henchman 800](https://sketchfab.com/3d-models/henchman-800-08de39a9f36b4858afaf757af52b0515): edited from Rayman Arena.
- [Admiral Razorbeard](https://sketchfab.com/3d-models/admiral-razorbeard-e77cfb69a5f44faf8b49731846dcb0b6): custom work with edited Rayman Arena parts.
- [Ly the Fairy](https://sketchfab.com/3d-models/ly-the-fairy-8ec83fa410dc4a21bfa422cc5f1f3e23): custom/edited parts, including Ashi from Samurai Jack: Battle Through Time (ripped by CherryBoyYT), and Rayman 2 textures, as credited by SAB64.

The original character designs belong to Ubisoft. No endorsement is implied.

Changes: skin evaluation in the supplied rest pose, part fitting, native animation cages, material conversion, shared atlas storage, omission of closed eyelid variants and adaptation to the original game’s body-part transforms. Native facial billboards, weapons and unrecognized parts remain where the adapter cannot replace them safely. NPC facial morphs are limited; the native simulation, timing and collisions remain unchanged.

The source GLBs and versioned binding metadata are included. To rebuild an actor, substitute its identifier (`globox`, `henchman`, `razorbeard`, or `ly`):

```powershell
python tools/prepare_hd_actor.py --glb assets/models/globox-source.glb --binding assets/models/globox-native-bindings.json --output assets/models/globox
```

Bindings record source SHA-256, stable native UV probes, native reference matrices and local quantization. They do not contain a ROM or executable game logic. The adapter retains original parts until the corresponding HD images are ready, and supported actors have Graphics toggles. The experimental HD Henchman guards are temporarily disabled in 1.0.4.

1.0.5 adaptations add source jaw-weight export, a recoloured red mouth-interior atlas, native facial material/UV binding for Ly, palette-driven Uglette colouring and bounded family-part association. These remain adapted versions of the credited source models.
