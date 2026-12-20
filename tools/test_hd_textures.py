"""Run with: python -m unittest discover -s tools -p test_hd_textures.py"""
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

from hd_textures import Worker, decode_tmem, decode_framebuffer, write_png, read_png_rgba, preserve_alpha


def png(width, height):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress((b"\0" + b"\xff" * width * 4) * height)) + chunk(b"IEND", b""))


class DecoderTests(unittest.TestCase):
    def info(self, fmt, size, width=2, height=1, tlut="None"):
        return {"width": width, "height": height, "tlut": tlut,
                "tile": {"fmt": fmt, "siz": size, "line": 1, "tmem": 0, "palette": 0}}

    def test_intensity_alpha_and_odd_row_swizzle(self):
        data = bytearray(4096)
        data[0], data[12] = 0xF0, 0x8F
        width, height, pixels = decode_tmem(data, self.info(4, 0, height=2))
        self.assertEqual((width, height), (2, 2))
        self.assertEqual(pixels, bytes([255] * 4 + [0] * 4 + [136] * 4 + [255] * 4))

    def test_ci4_rgba16_palette(self):
        data = bytearray(4096)
        data[0] = 0x12
        data[2056:2058] = b"\xf8\x01"
        data[2064:2066] = b"\x07\xc1"
        self.assertEqual(decode_tmem(data, self.info(2, 0, tlut="RGBA16"))[2],
                         bytes([255, 0, 0, 255, 0, 255, 0, 255]))

    def test_rgba32_split_tmem(self):
        data = bytearray(4096)
        data[0:2], data[2048:2050] = b"\x01\x02", b"\x03\x04"
        self.assertEqual(decode_tmem(data, self.info(0, 3, width=1))[2], b"\x01\x02\x03\x04")

    def test_incomplete_memory_rejected(self):
        with self.assertRaises(ValueError):
            decode_tmem(bytes(10), self.info(4, 0))


class CPUFramebufferTests(unittest.TestCase):
    def test_rgba16_word_swapping_and_opaque_vi_alpha(self):
        info = {"width": 2, "height": 1, "size": 2}
        self.assertEqual(decode_framebuffer(bytes([0xC0, 0x07, 0x01, 0xF8]), info)[2], bytes([255, 0, 0, 255, 0, 255, 0, 255]))

    def test_rgba32_word_swapping(self):
        self.assertEqual(decode_framebuffer(bytes([4, 3, 2, 1]), {"width": 1, "height": 1, "size": 3})[2], bytes([1, 2, 3, 255]))

    def test_incomplete_screen_rejected(self):
        with self.assertRaises(ValueError):
            decode_framebuffer(bytes(2), {"width": 320, "height": 240, "size": 2})


class AlphaTests(unittest.TestCase):
    def test_source_coverage_replaces_ai_alpha(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output = Path(folder)/"source.png", Path(folder)/"out.png"
            write_png(source, 3, 1, bytes([10,20,30,0, 10,20,30,128, 10,20,30,255]))
            write_png(output, 12, 4, bytes([50,60,70,17])*48)
            preserve_alpha(source, output)
            _, _, rgba = read_png_rgba(output)
            self.assertEqual(list(rgba[3::4]), ([0]*4+[128]*4+[255]*4)*4)
            self.assertEqual(rgba[:3], bytes([50,60,70]))

    def test_soft_effect_alpha_is_smooth_and_does_not_invent_coverage(self):
        with tempfile.TemporaryDirectory() as folder:
            source, output=Path(folder)/"source.png",Path(folder)/"out.png"
            write_png(source,2,1,bytes([20,30,40,0, 20,30,40,128]))
            write_png(output,8,4,bytes([90,100,110,255])*32)
            preserve_alpha(source,output,soft=True)
            _,_,rgba=read_png_rgba(output)
            self.assertEqual(list(rgba[3:32:4]),[0,0,16,48,80,112,128,128])
            self.assertEqual(list(rgba[0:32:4]),[90]*8)
    def test_binary_leaf_and_font_masks_remain_exact(self):
        with tempfile.TemporaryDirectory() as folder:
            source,output=Path(folder)/"source.png",Path(folder)/"out.png"
            write_png(source,2,1,bytes([1,2,3,0,1,2,3,255]))
            write_png(output,8,4,bytes([9,8,7,17])*32)
            preserve_alpha(source,output,soft=True)
            self.assertEqual(list(read_png_rgba(output)[2][3:32:4]),[0]*4+[255]*4)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "hd"
        self.root.mkdir()
        self.binary = self.root / "upscayl.exe"
        self.binary.write_bytes(b"test-backend")
        for ext in ("bin", "param"):
            (self.root / f"test.{ext}").write_bytes(b"test-model")
        self.worker = Worker(self.root, self.binary, self.root, "test")
        self.source = self.worker.dump / "0123456789abcdef.v5.png"
        self.source.write_bytes(png(2, 3))

    def upscale(self, command, **kwargs):
        output = Path(command[command.index("-o") + 1])
        for source in Path(command[command.index("-i") + 1]).glob("*.png"):
            from hd_textures import png_size
            width,height=png_size(source)
            (output / source.name).write_bytes(png(width*4,height*4))
        return type("Result", (), {"returncode": 0})()

    def test_legacy_output_is_repaired_without_gpu(self):
        with patch("hd_textures.subprocess.run", side_effect=self.upscale):
            self.worker.scan(force=True)
        key = "0123456789abcdef"
        original_path = self.worker.state[key]["path"]
        del self.worker.state[key]["alphaPolicy"]
        legacy_path = original_path.replace(".alpha2", "")
        (self.worker.pack/original_path).rename(self.worker.pack/legacy_path)
        self.worker.state[key]["path"] = legacy_path
        with patch("hd_textures.subprocess.run") as gpu:
            self.worker.scan(force=True)
            gpu.assert_not_called()
        self.assertEqual(self.worker.state[key]["alphaPolicy"], 2)
        self.assertNotEqual(self.worker.state[key]["path"], legacy_path)

    def test_bundled_pack_survives_first_worker_launch_without_state(self):
        key="0123456789abcdef";relative="textures/bundled.png"
        (self.worker.pack/relative).write_bytes(png(8,12))
        (self.worker.pack/"rt64.json").write_text(json.dumps({"textures":[{"path":relative,"hashes":{"rt64":key}}]}))
        worker=Worker(self.root,self.binary,self.root,"test")
        self.assertTrue(worker.state[key]["prebuilt"])
        with patch("hd_textures.subprocess.run") as gpu:
            self.assertTrue(worker.scan(force=True));gpu.assert_not_called()
            self.assertFalse(worker.scan(force=True))
        db=json.loads((worker.pack/"rt64.json").read_text())
        self.assertEqual(db["textures"][0]["path"],relative)

    def test_upgrade_manifest_replaces_stale_worker_path_without_downgrade(self):
        key="0123456789abcdef";relative="textures/upgraded.alpha2.png"
        upgraded=png(16,24)
        (self.worker.pack/relative).write_bytes(upgraded)
        (self.worker.pack/"rt64.json").write_text(json.dumps({"textures":[{"path":relative,"hashes":{"rt64":key}}]}))
        self.worker.state_path.write_text(json.dumps({key:{"path":"textures/old.png","alphaPolicy":1},"fedcba9876543210":{"path":"textures/user.png"}}))
        worker=Worker(self.root,self.binary,self.root,"test")
        self.assertTrue(worker.state[key]["prebuilt"])
        self.assertIn("fedcba9876543210",worker.state)
        with patch("hd_textures.subprocess.run") as gpu:
            worker.scan(force=True);gpu.assert_not_called()
        self.assertEqual((worker.pack/relative).read_bytes(),upgraded)
        self.assertEqual(worker.state[key]["path"],relative)

    def test_incremental_and_archive(self):
        with patch("hd_textures.subprocess.run", side_effect=self.upscale) as gpu:
            self.assertTrue(self.worker.scan(force=True))
            self.assertFalse(self.worker.scan(force=True))
            self.assertEqual(gpu.call_count, 1)
        self.worker.bundle()
        with zipfile.ZipFile(self.root / "Rayman2-HD.rtz") as archive:
            db = json.loads(archive.read("rt64.json"))
            self.assertEqual(db["configuration"]["hashVersion"], 5)
            self.assertEqual(db["textures"][0]["hashes"]["rt64"], "0123456789abcdef")
            self.assertIn(db["textures"][0]["path"], archive.namelist())

    def test_failure_keeps_previous_pack(self):
        with patch("hd_textures.subprocess.run", side_effect=self.upscale):
            self.worker.scan(force=True)
        before = (self.worker.pack / "rt64.json").read_bytes()
        self.source.write_bytes(png(3, 3))
        with patch("hd_textures.subprocess.run", return_value=type("Result", (), {"returncode": 1})()):
            self.assertFalse(self.worker.scan(force=True))
        self.assertEqual(before, (self.worker.pack / "rt64.json").read_bytes())

    def test_incomplete_and_unsupported_dump_skipped(self):
        self.source.write_bytes(png(2, 3)[:-5])
        (self.worker.dump / "fedcba9876543210.v4.png").write_bytes(png(2, 3))
        with patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan(force=True))
            gpu.assert_not_called()

    def test_changed_model_reprocessed(self):
        with patch("hd_textures.subprocess.run", side_effect=self.upscale):
            self.worker.scan(force=True)
        (self.root / "test.bin").write_bytes(b"new model")
        updated = Worker(self.root, self.binary, self.root, "test")
        with patch("hd_textures.subprocess.run", side_effect=self.upscale) as gpu:
            self.assertTrue(updated.scan(force=True))
            gpu.assert_called_once()

    def test_after_play_does_not_start_gpu_while_game_runs(self):
        (self.root.parent / "graphics.json").write_text(json.dumps({"hd_upscale_budget": "AfterPlay"}))
        self.worker.playing = True
        with patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan())
            gpu.assert_not_called()

    def test_background_uses_small_batches(self):
        self.worker.playing = True
        for key in ("1111111111111111", "2222222222222222"):
            (self.worker.dump / (key + ".v5.png")).write_bytes(png(2, 3))
        with patch.object(self.worker, "budget", return_value=1), patch("hd_textures.time.sleep"), patch("hd_textures.subprocess.run", side_effect=self.upscale) as gpu:
            self.assertTrue(self.worker.scan(force=True))
            self.assertEqual(gpu.call_count, 3)
        self.assertEqual(sum(not e["path"].startswith("normals/") for e in self.worker.state.values()), 3)
        self.assertEqual(sum(e["path"].startswith("normals/") for e in self.worker.state.values()), 3)

    def test_background_is_default(self):
        self.assertEqual(self.worker.budget(), 1)

    def test_cpu_screen_enters_the_upscale_and_pack_pipeline(self):
        self.source.unlink()
        base = "1111111111111111.v5"
        (self.worker.dump / (base + ".frame.rdram")).write_bytes(bytes(12))
        (self.worker.dump / (base + ".frame.json")).write_text(json.dumps({"width": 2, "height": 3, "size": 2}))
        with patch("hd_textures.subprocess.run", side_effect=self.upscale):
            self.assertTrue(self.worker.scan(force=True))
        self.assertTrue((self.worker.dump / (base + ".png")).is_file())
        self.assertIn("1111111111111111", self.worker.state)

    def test_budget_setting_names_and_values(self):
        settings = self.root.parent / "graphics.json"
        for value, expected in [("AfterPlay", 0), ("Background", 1), ("Fast", 2), (1, 1)]:
            settings.write_text(json.dumps({"hd_upscale_budget": value}))
            self.assertEqual(self.worker.budget(), expected)

    def test_quick_restart_pauses_previous_sessions_gpu_queue(self):
        (self.root.parent / "graphics.json").write_text(json.dumps({"hd_upscale_budget": "AfterPlay"}))
        marker = self.root / f"session-{os.getpid()}.pid"
        marker.write_text(str(os.getpid()))
        with patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan(force=True))
            gpu.assert_not_called()
        marker.unlink()
        with patch("hd_textures.subprocess.run", side_effect=self.upscale):
            self.assertTrue(self.worker.scan(force=True))


    def test_background_yields_under_render_pressure(self):
        self.worker.playing=True
        with patch.object(self.worker,"performance",return_value={"cooldown_ms":3000}), patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan(force=True))
            gpu.assert_not_called()

    def test_background_resumes_when_pressure_clears(self):
        self.worker.playing=True
        with patch.object(self.worker,"performance",return_value={"cooldown_ms":0}), patch("hd_textures.time.sleep"), patch("hd_textures.subprocess.run",side_effect=self.upscale) as gpu:
            self.assertTrue(self.worker.scan(force=True))
            gpu.assert_called_once()

    def test_large_images_deferred_during_gameplay(self):
        self.worker.playing=True
        self.source.write_bytes(png(256,128))
        with patch.object(self.worker,"performance",return_value={"gameplay":True,"cooldown_ms":0}), patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan(force=True));gpu.assert_not_called()
        self.worker.playing=False
        with patch("hd_textures.subprocess.run",side_effect=self.upscale) as gpu:
            self.assertTrue(self.worker.scan(force=True));gpu.assert_called_once()

    def test_stale_pressure_does_not_block_worker(self):
        (self.root / "performance.json").write_text(json.dumps({"updated_ms":0,"cooldown_ms":999999}))
        self.worker.playing=True
        self.assertFalse(self.worker.background_paused())

    def test_fast_mode_also_yields_to_frame_and_audio_pressure(self):
        self.worker.playing=True
        (self.root.parent / "graphics.json").write_text(json.dumps({"hd_upscale_budget":"Fast"}))
        with patch.object(self.worker,"performance",return_value={"cooldown_ms":5000}), patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan(force=True));gpu.assert_not_called()

    def test_fast_mode_uses_one_small_job_during_play(self):
        self.worker.playing=True
        (self.root.parent / "graphics.json").write_text(json.dumps({"hd_upscale_budget":"Fast"}))
        (self.worker.dump / "abcdef0123456789.v5.png").write_bytes(png(2,3))
        with patch.object(self.worker,"performance",return_value={"cooldown_ms":0}), patch("hd_textures.time.sleep"), patch("hd_textures.subprocess.run",side_effect=self.upscale) as gpu:
            self.assertTrue(self.worker.scan(force=True));self.assertEqual(gpu.call_count,2)
            for call in gpu.call_args_list:
                command=call.args[0];self.assertEqual(command[command.index('-t')+1],'32')

    def test_launcher_cache_reads_shared_data_settings(self):
        data = self.root.parent / "managed"
        data.mkdir()
        (data / "graphics.json").write_text(json.dumps({"hd_upscale_budget": "AfterPlay"}))
        with patch.dict(os.environ, {"RECOMPLAUNCHER_DATA": str(data)}):
            self.assertEqual(self.worker.budget(), 0)

    def test_bundled_launcher_textures_do_not_schedule_duplicate_ai(self):
        self.worker.bundled_keys.add("0123456789abcdef")
        with patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan(force=True))
            gpu.assert_not_called()

    def test_unchanged_sources_are_not_reread(self):
        with patch("hd_textures.subprocess.run",side_effect=self.upscale):
            self.assertTrue(self.worker.scan(force=True))
        with patch("hd_textures.png_size",side_effect=AssertionError("Unchanged PNG reread")), patch("hd_textures.subprocess.run") as gpu:
            self.assertFalse(self.worker.scan(force=True));gpu.assert_not_called()


if __name__ == "__main__":
    unittest.main()
