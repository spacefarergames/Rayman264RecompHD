# RecompLauncher integration

## What I added

The existing manifest had no game input or direct launch arguments, and listed installation/system config alternatives. It now uses the current named game input, `--game={input:game}`, the correct repository, graphics/settings controls, `{data}` save/config/log paths, and Open Mods Folder / HD Cache actions. It retains the existing settings and adds HD Rayman, planar shadows, vegetation, effects quality, compatibility and GPU-budget controls.

`RECOMPLAUNCHER_DATA` takes precedence over portable mode on every native platform. Under the launcher, saves/settings/logs use that data root; generated HD files use `cache/hd`, and RT64 data uses `cache/rt64`. The shipped pack stays read-only in `hd/pack`, and the worker skips duplicate AI jobs for its textures. `--game` imports through the existing native validator and starts directly. The same importer accepts any N64 byte order and bounded ZIPs containing one ROM, including through the ordinary picker. Without launcher arguments/environment, the usual standalone menu and portable path remain available.

The packaging tool always copies the manifest beside the executable. Default settings ship in `defaults/`, and initialize only missing files. Existing settings are not release payload files. The README badge opens the [Rayman 2 HD Recomp game page](https://recomplauncher.com/game/rayman264recomphd). The original integration checks below were performed for 1.0.3; 1.0.5 retains this setup and validates the updated manifest.

## What I checked, and how

Read ADD-SUPPORT.md and the complete DEVELOPERS.md, and validated the manifest against the repository's current JSON schema using Python jsonschema. Native Windows Direct3D 12 rendering, ordinary boot, model textures/visibility, and Auto/Full GPU paths were smoke tested. See [graphics validation](validation-1.0.3.md). Release packaging checks every manifest texture, includes Lite only, rejects private embedded-ROM executables, and rejects ROM/save/log/debug payload files.

Public-build tests passed for all three N64 byte orders and a ZIP with a Unicode filename, with the exact normalized copy and existing settings preserved. Invalid/ambiguous inputs return code 2; no-argument menu startup also passed. A native missing-setting bug was fixed so custom JSON parsers receive defaults instead of null.

The N64 input check uses `NY2E`, verified from the supported USA image's header and recorded here. The runtime still checks the exact supported ROM hash. No CRC32 `dumps` values were invented. No separate prepare step is needed. Source searches found no application self-update/check/download-and-replace path to disable. Automatic texture generation writes its cache, not application binaries; the runtime is bundled and never downloaded at first start.

Linux source paths were traced: the launcher data environment takes priority before platform/portable branches; runtime saves and config share that root; assets remain relative to the shipped executable/assets folder. No Linux/macOS build is published with this Windows release. Linux, Proton/Steam Deck, macOS and the actual RecompLauncher UI have not been tested. This is project integration, not a claim of launcher listing or certification.

The prior manifest's three saves entries were mutually exclusive portable/config/local alternatives. The published Windows portable save location was the first, which now maps to `{data}/saves`. The obsolete alternatives were removed rather than backing up nonexistent paths. Nonportable preview users need to restore their older backup manually; the release notes call this out.

## Things that would make the recomp better

- Recomp Achievements is not integrated: achievements, Beaten/Mastered and leaderboards would require a separate library/events or memory-rule integration (medium/large).
- Native Linux and macOS release builds, with unpacked AppImage/tarball validation and platform testing, remain future work (large).
- SDL3 input, automatic Big Picture fullscreen and controller-prompt selection from the launcher's environment remain future work (medium). SDL2/controller menus continue to work as before.
- The requested bundled game-derived texture pack is an intentional exception to the guide's asset-free distribution standard; the public executable itself contains no ROM. This should be disclosed if applying for a launcher listing.

## Anything I was unsure about

No community mod-store ID was verified, so none was guessed. Manual NRM mods have a folder button. A header ID identifies the USA game, not its exact revision; exact revision validation remains the runtime's job. Model deformation cages are conservative visual adapters; unknown variants retain native rendering.

## Make it yours on RecompLauncher

A free developer account at https://recomplauncher.com/dev uses GitHub to find your repositories. Claim the project there for its page/art, reports and the Verified developer review. Publishing this manifest on GitHub does not itself claim an account or submit a listing.

Guide: https://github.com/elripalda/RecompLauncher/blob/main/docs/ADD-SUPPORT.md
