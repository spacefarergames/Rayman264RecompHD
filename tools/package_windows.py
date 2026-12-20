"""Package a ROM-free Windows build with the supplied HD pack and Lite runtime.

Use an extracted official runtime as --runtime; this tool never downloads tools,
imports a player's data, or creates an installer. The output must be a new folder.
"""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(runtime, executable, pack, output, version="1.0.6-dev"):
    if output.exists():
        raise ValueError("Use a new output folder")
    for name in ['msvcp140.dll', 'msvcp140_atomic_wait.dll', 'vcruntime140.dll', 'vcruntime140_1.dll']:
        if not (runtime/name).is_file():
            raise ValueError(f"Runtime needs the official x64 app-local redistributable: {name}")
    if not (runtime / "upscayl/models/upscayl-lite-4x.bin").is_file():
        raise ValueError("Runtime is missing Upscayl Lite")
    if __import__('os').name == 'nt':
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.LoadLibraryExW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_uint]
        k.LoadLibraryExW.restype = ctypes.c_void_p
        k.FindResourceW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_void_p]
        k.FindResourceW.restype = ctypes.c_void_p
        k.FreeLibrary.argtypes = [ctypes.c_void_p]
        handle = k.LoadLibraryExW(str(executable.resolve()), None, 2)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        embedded = bool(k.FindResourceW(handle, 'RAYMAN2_ROM', ctypes.c_void_p(10)))
        k.FreeLibrary(handle)
        if embedded:
            raise ValueError("Refusing to package a private executable containing a ROM")
    manifest = json.loads((pack / "rt64.json").read_text())
    colour_count=sum(not e["path"].startswith("normals/") for e in manifest["textures"])
    normal_count=len(manifest["textures"])-colour_count
    for entry in manifest["textures"]:
        path = Path(entry["path"])
        if path.is_absolute() or ".." in path.parts or not (pack/path).is_file():
            raise ValueError("Invalid or missing bundled texture")
    output.mkdir(parents=True)
    destination = output / f"Rayman264RecompHD-{version}"
    shutil.copytree(runtime, destination)
    for name in ["saves", "recompdata", "mods", "hd"]:
        if (destination/name).exists():
            raise ValueError("The runtime must be a clean release, without player data")
    shutil.copy2(executable, destination / "Rayman2Recompiled.exe")
    shutil.copytree(ROOT/"assets", destination/"assets", dirs_exist_ok=True)
    shutil.copytree(ROOT/"docs", destination/"docs", dirs_exist_ok=True)
    shutil.copytree(ROOT/"runtime-patches", destination/"runtime-patches", dirs_exist_ok=True)
    bundled=destination/'hd/pack';bundled.mkdir(parents=True)
    shutil.copy2(pack/'rt64.json',bundled/'rt64.json')
    for entry in manifest['textures']:
        relative=Path(entry['path']);(bundled/relative).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(pack/relative,bundled/relative)
    with zipfile.ZipFile(destination/'hd/Rayman2-HD.rtz','w',zipfile.ZIP_STORED) as archive:
        archive.write(bundled/'rt64.json','rt64.json')
        for entry in manifest['textures']:archive.write(bundled/entry['path'],entry['path'])
    # Never ship mutable worker state; initialization seeds it from the pack and
    # preserves any newer captures already present on an existing installation.
    for source, target in [("README.md", "README.md"), ("recomplauncher.json", "recomplauncher.json"),
                           ("docs/hd-textures.md", "HD-README.md"), (f"docs/release-{version}.md", "RELEASE-NOTES.md"),
                           ("tools/hd_textures.py", "tools/hd_textures.py")]:
        shutil.copy2(ROOT/source, destination/target)
    defaults = destination/"defaults"
    defaults.mkdir(exist_ok=True)
    for name in ["graphics.json", "sound.json", "general.json"]:
        if (destination/name).exists():
            (destination/name).replace(defaults/name)
    sound = json.loads((defaults/"sound.json").read_text())
    sound["audio_buffer"] = "Stable"
    (defaults/"sound.json").write_text(json.dumps(sound, indent=2)+"\n")
    graphics = json.loads((defaults/"graphics.json").read_text())
    graphics.update(rr_option="Manual", rr_manual_value=60, hd_rayman_model=True, hd_lum_models=True, hd_collectible_distance="Extended", hd_compatibility="Auto", hd_upscale_budget="Background",
                    hd_planar_shadows=True, hd_planar_world=True, hd_planar_strength=35, hd_planar_softness=60,
                    hd_globox_model=True,hd_henchman_model=False,hd_razorbeard_model=True,hd_ly_model=True,hd_normal_maps=True,hd_normal_strength=25,hd_surface_shine=12,hd_water=True,hd_water_reactive=True,hd_water_strength=35,hd_water_motion=35,hd_texture_relief=25,hd_framebuffers=True)
    (defaults/"graphics.json").write_text(json.dumps(graphics, indent=2)+"\n")
    (destination/"Launch HD.cmd").write_text('@echo off\ncd /d "%~dp0"\n"%~dp0Rayman2Recompiled.exe" %*\n')
    (destination/"START HERE.txt").write_text(
        f"Rayman 2 HD Recomp {version} - Spacefarer Retro Remasters\n\n"
        "Extract the entire ZIP into a writable folder and run Rayman2Recompiled.exe.\n"
        "Import your own Rayman 2 USA revision 1.0 ROM (.z64, .n64, .v64 or ZIP).\n"
        f"No ROM is included. {colour_count:,} HD replacements and {normal_count:,} normal maps and Upscayl Lite are bundled.\n"
        "HD Rayman is on by default. Graphics includes a toggle and soft planar shadows.\n"
        "Background upscaling shows originals until new replacements finish.\n"
        "Auto GPU Compatibility and Balanced effects are the defaults; new AI jobs need Vulkan.\n\n"
        "Keep your saves/settings when updating. Defaults are installed only when missing.\n"
        "RecompLauncher stores data in recompdata and generated HD cache in recompdata/cache/hd.\n"
        "See RELEASE-NOTES.md, HD-README.md and THIRD-PARTY-NOTICES.txt.\n")
    notice = destination/"THIRD-PARTY-NOTICES.txt"
    text = notice.read_text().replace(
        "No ROM, save file, game-derived replacement cache, account credentials or user logs\nare included in this public distribution.",
        "The supplied game-derived HD texture pack is bundled. No ROM, save file,\naccount credentials or user logs are included in this public distribution.\n\n"
        "HD character models: SAB64, CC BY 4.0. See assets/models/ATTRIBUTION.md.\nSource mesh, prepared textures and deformation bindings are included.")
    notice.write_text(text)
    models = {p.name for p in (destination/"upscayl/models").iterdir() if p.is_file()}
    if models != {"upscayl-lite-4x.bin", "upscayl-lite-4x.param"}:
        raise ValueError(f"Unexpected models: {models}")
    checksums = {}
    for path in sorted(destination.rglob('*')):
        if not path.is_file():
            continue
        if path.suffix.lower() in {'.z64', '.n64', '.v64', '.pdb', '.log', '.dmp'} or path.name.lower() == 'vcomp140d.dll':
            raise ValueError(f"Unexpected private/debug file: {path}")
        if path.name != 'component-sha256.json':
            checksums[path.relative_to(destination).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    (destination/"component-sha256.json").write_text(json.dumps(checksums, indent=2)+"\n")
    archive = output/f"Rayman264RecompHD-{version}-Windows-x64.zip"
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zip_file:
        for path in sorted(destination.rglob('*')):
            if path.is_file():
                zip_file.write(path, path.relative_to(output))
    print(f"Packaged {colour_count} colour replacements / {normal_count} normal maps, Lite only: {archive}")
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['runtime', 'executable', 'pack', 'output']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument("--version",default="1.0.6-dev")
    args = parser.parse_args()
    package(args.runtime, args.executable, args.pack, args.output,args.version)
