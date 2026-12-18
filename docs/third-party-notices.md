THIRD-PARTY SOFTWARE AND ARTWORK

Project code: GPL-3.0, see LICENSE. Dependency notices: licenses/dependencies.
Upstream source: https://github.com/n64hub/rayman-2-recomp
HD fork source: https://github.com/spacefarergames/Rayman264RecompHD
RT64 / N64ModernRuntime / RecompFrontend source and exact revisions: .gitmodules
and the corresponding git submodule entries in the source release. Runtime changes
are supplied as patches in runtime-patches, applied by CMake.

Upscayl backend (separate process), AGPL-3.0:
Official release 20251207-174704, unmodified Windows binary.
https://github.com/upscayl/upscayl-ncnn/releases/tag/20251207-174704
Corresponding source: https://github.com/upscayl/upscayl-ncnn/tree/d02fa88e078e7109fd689932453362430144014d
https://github.com/upscayl/upscayl-ncnn/archive/d02fa88e078e7109fd689932453362430144014d.zip
Use git clone --recursive and checkout the tag with git submodule update --init --recursive.
Build instructions are in its README.md. The matching backend, ncnn and libwebp
source archives accompany this release as Upscayl-Corresponding-Source.zip.
Nested dependency source is available at each exact submodule revision in those repositories.

Upscayl Lite 4x model (only this model is bundled):
https://github.com/upscayl/upscayl/tree/a00d55fee90e0f9435d5eaa86e76700df8199af8/resources/models
The distributed .param and .bin files are unchanged and byte-identical to this revision.
Model files are their editable distribution form; license: licenses/upscayl-LICENSE.txt.
https://github.com/upscayl/upscayl/archive/a00d55fee90e0f9435d5eaa86e76700df8199af8.zip

Python 3.12.10 embeddable: python/LICENSE.txt, https://www.python.org/downloads/release/python-31210/
SDL2, DXC, FreeType, RmlUi and remaining dependencies: licenses/dependencies.
Artwork/logo credit: assets/branding-attribution.txt. Ubisoft owns Rayman and the game artwork.
No ROM, save file, game-derived replacement cache, account credentials or user logs
are included in this public distribution.
