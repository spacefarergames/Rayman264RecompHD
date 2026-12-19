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
