"""Incremental RT64 texture capture -> Upscayl -> live replacement pack (stdlib only)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import struct
import subprocess
import sys
import time
import zipfile
import zlib

NAME = re.compile(r"^([0-9a-f]{16})\.v5\.png$")


def process_running(pid):
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x100000, False, pid)
    if not handle:
        return False
    try:
        return kernel.WaitForSingleObject(handle, 0) == 258
    finally:
        kernel.CloseHandle(handle)


def decode_framebuffer(data, info):
    width, height, size = info["width"], info["height"], info["size"]
    if size not in (2, 3) or not (0 < width <= 1280 and 0 < height <= 1024):
        raise ValueError("Unsupported CPU framebuffer")
    stride = 2 if size == 2 else 4
    if len(data) < ((width * height * stride + 3) & ~3):
        raise ValueError("Incomplete CPU framebuffer")
    pixels = bytearray()
    for pixel in range(width * height):
        pos = pixel * stride
        if size == 2:
            value = data[pos ^ 3] << 8 | data[(pos + 1) ^ 3]
            channels = [(value >> shift) & 31 for shift in (11, 6, 1)]
            pixels.extend((c << 3) | (c >> 2) for c in channels)
        else:
            pixels.extend(data[(pos + i) ^ 3] for i in range(3))
        # VI framebuffer alpha stores coverage, not image transparency.
        pixels.append(255)
    return width, height, bytes(pixels)


def decode_tmem(data, info):
    """Match pinned RT64's TextureDecoder.hlsli, including odd-row TMEM swizzling."""
    width, height, tile = info["width"], info["height"], info["tile"]
    fmt, size, stride = tile["fmt"], tile["siz"], tile["line"] * 8
    tlut = info.get("tlut", "None")
    palette = tlut in ("RGBA16", "IA16")
    rgba32 = fmt == 0 and size == 3
    if len(data) != 4096 or not (0 < width <= 1024 and 0 < height <= 1024) or stride == 0 or fmt == 1:
        raise ValueError("Unsupported or incomplete TMEM texture")
    # RT64 cannot replace raw-TMEM fallback textures as ordinary decoded images.
    if stride * (height - 1) + (width << min(size, 2) >> 1) > (2048 if rgba32 or palette else 4096):
        raise ValueError("Raw-TMEM fallback texture cannot be upscaled")
    mask = 2047 if rgba32 or palette else 4095
    address = tile["tmem"] * 8

    def read(relative, y, upper=0):
        row = relative // stride * stride
        offset = relative - row
        location = address + (row + ((offset // 4 ^ 1) * 4) + (offset & 3) if y & 1 else relative)
        return data[((location & mask) | upper) & 4095]

    def rgba16(value):
        channels = [(value >> shift) & 31 for shift in (11, 6, 1)]
        return tuple((c << 3) | (c >> 2) for c in channels) + (255 if value & 1 else 0,)

    pixels = bytearray()
    for y in range(height):
        for x in range(width):
            relative = y * stride + (x << (2 if rgba32 else size) >> 1)
            first, second = read(relative, y), read(relative + 1, y)
            nibble = first >> (0 if x & 1 else 4) & 15
            if palette:
                index = (tile["palette"] * 16 + nibble) if size == 0 else first
                pos = 2048 + index * 8
                value = data[pos & 4095] << 8 | data[(pos + 1) & 4095]
                color = rgba16(value) if tlut == "RGBA16" else (value >> 8,) * 3 + (value & 255,)
            elif size == 0:
                if fmt == 3:
                    intensity = nibble & 14
                    intensity = intensity << 4 | intensity << 1 | intensity >> 2
                    color = (intensity,) * 3 + (255 if nibble & 1 else 0,)
                elif fmt == 2:
                    color = (tile["palette"] * 16 + nibble,) * 4
                else:
                    color = (nibble * 17,) * 4
            elif size == 1:
                color = ((first >> 4) * 17,) * 3 + ((first & 15) * 17,) if fmt == 3 else (first,) * 4
            elif size == 2:
                color = rgba16(first << 8 | second) if fmt == 0 else ((first,) * 3 + (second,) if fmt == 3 else (first, second, first, second))
            elif size == 3:
                third = read(relative if rgba32 else relative + 2, y, 2048 if rgba32 else 0)
                fourth = read(relative + 1 if rgba32 else relative + 3, y, 2048 if rgba32 else 0)
                color = (first, second, third, fourth) if rgba32 else ((first, second) * 2 if x & 1 else (third, fourth) * 2)
            else:
                raise ValueError("Unsupported TMEM pixel size")
            pixels.extend(color)
    return width, height, bytes(pixels)


def write_png(path, width, height, pixels):
    def chunk(kind, payload):
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload))
    rows = b"".join(b"\0" + pixels[y * width * 4:(y + 1) * width * 4] for y in range(height))
    content = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    temp = path.with_suffix(".png.tmp")
    temp.write_bytes(content)
    for attempt in range(20):
        try:
            temp.replace(path)
            break
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05)


def read_png_rgba(path):
    """Decode non-interlaced 8-bit RGB/RGBA output without a runtime dependency."""
    data = path.read_bytes()
    width, height = png_size(path)
    depth, kind, _, _, interlace = data[24:29]
    if depth != 8 or kind not in (2, 6) or interlace:
        raise ValueError("Expected non-interlaced 8-bit RGB/RGBA PNG")
    channels = 4 if kind == 6 else 3
    compressed = bytearray()
    offset = 8
    while offset + 12 <= len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        if data[offset + 4:offset + 8] == b"IDAT":
            compressed.extend(data[offset + 8:offset + 8 + length])
        offset += length + 12
    raw = zlib.decompress(compressed)
    stride = width * channels
    if len(raw) != height * (stride + 1):
        raise ValueError("Invalid PNG scanline size")
    previous = bytearray(stride)
    pixels = bytearray()
    for y in range(height):
        start = y * (stride + 1)
        mode, row = raw[start], bytearray(raw[start + 1:start + stride + 1])
        for x in range(stride):
            left = row[x - channels] if x >= channels else 0
            above = previous[x]
            corner = previous[x - channels] if x >= channels else 0
            if mode == 1: predictor = left
            elif mode == 2: predictor = above
            elif mode == 3: predictor = (left + above) // 2
            elif mode == 4:
                estimate = left + above - corner
                distances = (abs(estimate - left), abs(estimate - above), abs(estimate - corner))
                predictor = (left, above, corner)[distances.index(min(distances))]
            elif mode == 0: predictor = 0
            else: raise ValueError("Invalid PNG filter")
            row[x] = (row[x] + predictor) & 255
        if channels == 4:
            pixels.extend(row)
        else:
            for x in range(0, stride, 3):
                pixels.extend(row[x:x + 3]); pixels.append(255)
        previous = row
    return width, height, pixels


def soft_alpha_source(source):
    """Intensity/IA materials carry the fades used by glows, flame and hit sprites."""
    try:
        info=json.loads(source.with_suffix(".tile.json").read_text())
        return info.get("tile",{}).get("fmt") in (3,4) or info.get("tlut")=="IA16"
    except (OSError,ValueError):
        return False


def preserve_alpha(source, output, soft=False):
    """Preserve cutout coverage; reconstruct native translucent fades at HD resolution."""
    sw, sh, original = read_png_rgba(source)
    width, height, pixels = read_png_rgba(output)
    if width != sw * 4 or height != sh * 4:
        raise ValueError("Invalid alpha replacement dimensions")
    alpha=original[3::4]
    if soft and any(0 < a < 255 for a in alpha):
        # Pixel-centered separable bilinear interpolation, with integer weights.
        # This runs on the background worker and never asks AI to invent alpha.
        xweights=[]
        for x in range(width):
            q=2*x-3;left=q//8
            xweights.append((max(0,min(sw-1,left)),max(0,min(sw-1,left+1)),q%8))
        rows={}
        def row(y):
            if y not in rows:
                src=alpha[y*sw:(y+1)*sw]
                rows[y]=[src[x0]*(8-w)+src[x1]*w for x0,x1,w in xweights]
            return rows[y]
        for y in range(height):
            q=2*y-3;top=q//8;wy=q%8
            r0=row(max(0,min(sh-1,top)));r1=row(max(0,min(sh-1,top+1)))
            pixels[(y*width)*4+3:((y+1)*width)*4:4]=bytes((a*(8-wy)+b*wy+32)//64 for a,b in zip(r0,r1))
            # At most the two source rows needed by the next output row.
            if len(rows)>3:
                rows={k:v for k,v in rows.items() if k>=top}
    else:
        for y in range(height):
            src=alpha[(y//4)*sw:(y//4+1)*sw]
            pixels[y*width*4+3:(y+1)*width*4:4]=bytes(a for a in src for _ in range(4))
    write_png(output, width, height, pixels)


def png_size(path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR" or data[-8:] != b"IEND\xaeB`\x82":
        raise ValueError(f"Incomplete PNG: {path}")
    return struct.unpack(">II", data[16:24])


def atomic_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2), encoding="utf-8")
    # Windows readers may briefly hold the manifest open without delete sharing.
    for attempt in range(20):
        try:
            temp.replace(path)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05)


class Worker:
    def __init__(self, root, binary, models, model):
        self.root, self.binary, self.models, self.model = root, binary, models, model
        self.dump, self.pack = root / "dump", root / "pack"
        self.dump.mkdir(parents=True, exist_ok=True)
        (self.pack / "textures").mkdir(parents=True, exist_ok=True)
        self.state_path = root / "state.json"
        self.state = json.loads(self.state_path.read_text()) if self.state_path.exists() else {}
        # A distributed/imported pack must survive first launch with no worker
        # state. Its entries remain visible while newly seen assets are generated.
        try:
            manifest=json.loads((self.pack/"rt64.json").read_text())
            for entry in manifest.get("textures",[]):
                key=entry.get("hashes",{}).get("rt64","")
                relative=entry.get("path","");path=Path(relative)
                if re.fullmatch(r"[0-9a-f]{16}",key) and not path.is_absolute() and ".." not in path.parts and (self.pack/path).is_file():
                    if self.state.get(key,{}).get("path") != relative:
                        # An upgraded pack is authoritative; stale worker state
                        # must not overwrite its larger images with old output.
                        self.state[key]={"path":relative,"prebuilt":True,"alphaPolicy":2}
        except (OSError,ValueError,TypeError):
            pass

        self.bundled_keys = set()
        if os.environ.get("RECOMPLAUNCHER_DATA"):
            baseline = Path(__file__).resolve().parents[1] / "hd" / "pack"
            try:
                for entry in json.loads((baseline / "rt64.json").read_text()).get("textures", []):
                    key = entry.get("hashes", {}).get("rt64", "")
                    relative = Path(entry.get("path", ""))
                    if re.fullmatch(r"[0-9a-f]{16}", key) and not relative.is_absolute() and ".." not in relative.parts and (baseline / relative).is_file():
                        self.bundled_keys.add(key)
            except (OSError, ValueError, TypeError):
                pass
        self.retry = {}
        self.fingerprints = {}
        self.playing = False
        # Invalidate cached outputs when the model or backend changes.
        digest = hashlib.sha256()
        for path in (binary, models / (model + ".param"), models / (model + ".bin")):
            digest.update(path.read_bytes())
        self.model_key = digest.hexdigest()
        self.publish()

    def publish(self):
        textures = [{"path": v["path"], "hashes": {"rt64": k}}
                    for k, v in sorted(self.state.items())
                    if (self.pack / v["path"]).is_file()]
        atomic_json(self.pack / "rt64.json", {
            "configuration": {"autoPath": "rt64", "configurationVersion": 3,
                              "hashVersion": 5, "defaultOperation": "stream", "defaultShift": "half"},
            "textures": textures})

    def settings(self):
        try:
            folder = Path(os.environ["RECOMPLAUNCHER_DATA"]) if os.environ.get("RECOMPLAUNCHER_DATA") else self.root.parent
            return json.loads((folder / "graphics.json").read_text())
        except (OSError, ValueError):
            return {}

    def budget(self):
        value = self.settings().get("hd_upscale_budget", "Background")
        return {"AfterPlay": 0, "Background": 1, "Fast": 2}.get(value, value if isinstance(value, int) else 1)

    def is_playing(self):
        if self.playing:
            return True
        for marker in self.root.glob("session-*.pid"):
            try:
                if process_running(int(marker.read_text())):
                    return True
                marker.unlink(missing_ok=True)
            except (OSError, ValueError):
                pass
        return False

    def performance(self):
        try:
            status=json.loads((self.root / "performance.json").read_text())
            return status if abs(time.time()*1000-status["updated_ms"])<3000 else {}
        except (OSError,ValueError,KeyError,TypeError):
            return {}

    def background_paused(self):
        return self.is_playing() and self.performance().get("cooldown_ms",0)>0

    def scan(self, force=False):
        if (self.is_playing() and self.budget() == 0) or self.background_paused():
            return False
        background=self.is_playing()
        gameplay=self.performance().get("gameplay",False)
        for meta in sorted(self.dump.glob("*.v5.frame.json")):
            base = meta.name[:-11]
            target = self.dump / (base + ".png")
            if target.exists() or time.monotonic() < self.retry.get(base, 0):
                continue
            try:
                info = json.loads(meta.read_text())
                write_png(target, *decode_framebuffer((self.dump / (base + ".frame.rdram")).read_bytes(), info))
            except (OSError, ValueError, KeyError) as error:
                print(f"HD CPU screen: {meta.name}: {error}", flush=True)
                self.retry[base] = time.monotonic() + 1
        # This project's RT64 pin dumps TMEM and tile metadata, but no decoded PNG.
        for meta in sorted(self.dump.glob("*.v5.tile.json")):
            base = meta.name[:-10]
            target = self.dump / (base + ".png")
            if target.exists() or time.monotonic() < self.retry.get(base, 0):
                continue
            if not force and time.time() - meta.stat().st_mtime < 0.15:
                continue
            try:
                info = json.loads(meta.read_text())
                write_png(target, *decode_tmem((self.dump / (base + ".tmem")).read_bytes(), info))
            except (OSError, ValueError, KeyError) as error:
                print(f"HD decode: {meta.name}: {error}", flush=True)
                self.retry[base] = time.monotonic() + 60
        cpu_images = {meta.name[:-11] + ".png" for meta in self.dump.glob("*.v5.frame.json")}
        pending = []
        for source in sorted(self.dump.glob("*.png")):
            match = NAME.fullmatch(source.name)
            if not match or (not force and time.time() - source.stat().st_mtime < 0.15):
                continue
            key = match[1]
            if key in self.bundled_keys:
                continue
            if time.monotonic() < self.retry.get(key, 0):
                continue
            try:
                stat=source.stat()
                signature=(stat.st_size,stat.st_mtime_ns)
                cached=self.fingerprints.get(key)
                if cached and cached[0]==signature:
                    _,width,height,fingerprint=cached
                else:
                    width, height = png_size(source)
                    fingerprint = hashlib.sha256(source.read_bytes() + self.model_key.encode()).hexdigest()
                    self.fingerprints[key]=(signature,width,height,fingerprint)
                previous = self.state.get(key, {})
                if previous.get("prebuilt") and (self.pack/previous["path"]).is_file():
                    continue
                if previous.get("fingerprint") == fingerprint and (self.pack / previous["path"]).exists():
                    if previous.get("alphaPolicy") != 2:
                        relative = f"textures/{key}.{fingerprint[:16]}.alpha2.png"
                        target = self.pack / relative
                        shutil.copyfile(self.pack / previous["path"], target)
                        preserve_alpha(source, target, soft=soft_alpha_source(source))
                        self.state[key] = {"fingerprint": fingerprint, "path": relative, "alphaPolicy": 2}
                        atomic_json(self.state_path, self.state)
                        self.publish()
                    continue
                # Large UI/framebuffer jobs are retained for menus or after play.
                # A single long dispatch can otherwise stall an integrated GPU.
                if background and gameplay and width*height>128*128:
                    continue
                pending.append((source, key, width, height, fingerprint))
            except (OSError, ValueError) as error:
                print(f"HD: {source.name}: {error}", flush=True)
                self.retry[key] = time.monotonic() + 60
        pending.sort(key=lambda item: (item[0].name not in cpu_images, item[0].name))
        changed = False
        # Amortize Vulkan/model startup across small batches while publishing during play.
        batch_size = 1 if self.is_playing() else 16
        for begin in range(0, len(pending), batch_size):
            if (self.is_playing() and self.budget() == 0) or self.background_paused():
                break
            batch_started=time.monotonic()
            batch = pending[begin:begin + batch_size]
            with tempfile.TemporaryDirectory(prefix="batch-", dir=self.root) as temp_dir:
                inputs, outputs = Path(temp_dir) / "input", Path(temp_dir) / "output"
                inputs.mkdir()
                outputs.mkdir()
                for source, *_ in batch:
                    shutil.copyfile(source, inputs / source.name)
                command = [str(self.binary), "-i", str(inputs), "-o", str(outputs),
                           "-m", str(self.models), "-n", self.model, "-s", "4", "-z", "4",
                           "-t", "32" if self.is_playing() else "128", "-j", "1:1:1", "-f", "png"]
                try:
                    with (self.root / "upscayl.log").open("a", encoding="utf-8") as log:
                        result = subprocess.run(command, stdout=log, stderr=log, timeout=300,
                                                creationflags=(subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS) if os.name == "nt" else 0)
                    if result.returncode:
                        raise RuntimeError("Upscayl batch failed; see upscayl.log")
                except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                    print(f"HD: {error}", flush=True)
                    for _, key, *_ in batch:
                        self.retry[key] = time.monotonic() + 60
                    continue
                for source, key, width, height, fingerprint in batch:
                    try:
                        temp = outputs / source.name
                        if png_size(temp) != (width * 4, height * 4):
                            raise ValueError("Upscayl returned the wrong dimensions")
                        preserve_alpha(source, temp, soft=soft_alpha_source(source))
                        relative = f"textures/{key}.{fingerprint[:16]}.alpha2.png"
                        temp.replace(self.pack / relative)
                        self.state[key] = {"fingerprint": fingerprint, "path": relative, "alphaPolicy": 2}
                        atomic_json(self.state_path, self.state)
                        self.publish()
                        changed = True
                        print(f"HD: {source.name} ({width * 4} x {height * 4})", flush=True)
                    except (OSError, ValueError) as error:
                        print(f"HD: {source.name}: {error}", flush=True)
                        self.retry[key] = time.monotonic() + 60
            if self.is_playing():
                # Fast is a shorter cooldown, never a monolithic in-game burst.
                minimum,multiplier=(4.0,8.0) if self.budget()==1 else (1.0,3.0)
                time.sleep(max(minimum,min(20.0,(time.monotonic()-batch_started)*multiplier)))
        return changed

    def bundle(self):
        manifest = json.loads((self.pack / "rt64.json").read_text())
        temp = self.root / "Rayman2-HD.tmp"
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.write(self.pack / "rt64.json", "rt64.json")
            for texture in manifest["textures"]:
                archive.write(self.pack / texture["path"], texture["path"])
        temp.replace(self.root / "Rayman2-HD.rtz")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--model", default="upscayl-lite-4x")
    parser.add_argument("--game", type=Path, help="Launch game and upscale until it exits")
    parser.add_argument("--watch-pid", type=int, help="Watch an already running Windows game")
    args, game_args = parser.parse_known_args()
    args.root = args.root.resolve()
    args.root.mkdir(parents=True, exist_ok=True)
    marker = None
    if args.watch_pid:
        # Register before waiting for the old writer: it pauses GPU work on quick restarts.
        marker = args.root / f"session-{args.watch_pid}.pid"
        marker.write_text(str(args.watch_pid))
    if args.watch_pid:
        sys.stdout = (args.root / "worker.log").open("a", encoding="utf-8", buffering=1)
        sys.stderr = sys.stdout
    # Exclusive lock prevents two launchers from writing the same manifest/output.
    lock = (args.root / "worker.lock").open("a+")
    try:
        if os.name == "nt":
            import msvcrt
            if os.fstat(lock.fileno()).st_size == 0:
                lock.write("0")
                lock.flush()
            lock.seek(0)
            while True:
                try:
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as error:
                    if error.errno != 13:
                        raise
                    # A recently closed game may still be finishing its last captures.
                    time.sleep(1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        worker = Worker(args.root, args.binary.resolve(), args.models.resolve(), args.model)
        if args.watch_pid:
            worker.playing = True
            if os.name != "nt":
                raise ValueError("--watch-pid is Windows-only")
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            kernel.WaitForSingleObject.restype = wintypes.DWORD
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            handle = kernel.OpenProcess(0x100000, False, args.watch_pid)
            if not handle:
                raise OSError(ctypes.get_last_error(), "Cannot watch the game process")
            try:
                while kernel.WaitForSingleObject(handle, 0) == 258:
                    worker.scan()
                    time.sleep(0.5)
                worker.playing = False
                worker.scan(force=True)
                worker.bundle()
                return 0
            finally:
                kernel.CloseHandle(handle)
        if args.game:
            worker.playing = True
            env = dict(os.environ, RAYMAN2_HD_ROOT=str(args.root))
            game = subprocess.Popen([str(args.game.resolve()), *game_args], cwd=args.game.resolve().parent, env=env)
            marker = args.root / f"session-{game.pid}.pid"
            marker.write_text(str(game.pid))
            while game.poll() is None:
                worker.scan()
                time.sleep(0.5)
            worker.playing = False
            worker.scan(force=True)
            worker.bundle()
            return game.returncode
        worker.scan(force=True)
        worker.bundle()
        return 0
    finally:
        lock.close()
        if marker:
            marker.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
