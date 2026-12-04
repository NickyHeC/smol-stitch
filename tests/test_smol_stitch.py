"""Run with:  python3 -m unittest discover tests"""

import http.client
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from smol_stitch import engine, pes, prep, wlan  # noqa: E402
import fake_machine  # noqa: E402

TEE = os.path.join(ROOT, "designs", "smol", "ready", "SMOL-TEE.pes")


def pes_bytes(stitch_block, colors=(20,)):
    """A minimal PES v1 with only a PEC section, around raw stitch bytes."""
    pec = bytearray(b"LA:TEST            \r" + b" " * 12 + b"\xff\x00\x06\x26" + b" " * 12)
    pec += bytes([len(colors) - 1, *colors])
    pec += b" " * (512 - len(pec))
    pec += b"\x00\x00" + b"\x00\x00\x00" + b"\x31\xff\xf0" + b"\x00" * 12
    pec += stitch_block
    return b"#PES0001" + (22).to_bytes(4, "little") + b"\x00" * 10 + bytes(pec)


class ReadPES(unittest.TestCase):
    def test_reads_the_smol_tee_file_as_the_size_it_was_made(self):
        d = pes.read(TEE)
        w, h = d.size_mm
        self.assertAlmostEqual(w, 76, delta=1.0)
        self.assertEqual(d.colors, [20])           # Black
        self.assertEqual(pes.problems(d), [])
        self.assertGreater(d.stitch_count, 1000)

    def test_decodes_short_long_jump_and_color_change(self):
        block = bytes([
            0x05, 0x7B,                # short: +5, -5
            0x90, 0x64, 0x90, 0x00,    # long jump: +100, 0
            0x0A, 0x00,                # short: +10, 0
            0xFE, 0xB0, 0x02,          # color change
            0x81, 0x2C, 0x0A,          # long +300 then short +10
            0xFF,
        ])
        d = pes.parse(pes_bytes(block, colors=(20, 5)))
        kinds = [k for _, _, k in d.stitches]
        self.assertEqual(kinds, ["stitch", "jump", "stitch", "color", "stitch", "end"])
        self.assertEqual(d.stitches[0][:2], (5, -5))
        self.assertEqual(d.stitches[1][:2], (105, -5))
        self.assertEqual(d.stitches[4][:2], (415, 5))
        self.assertEqual([n for _, n, _ in pes.thread_list(d)], ["Black", "Red"])

    def test_refuses_a_file_that_is_not_pes(self):
        with self.assertRaises(ValueError):
            pes.parse(b"NOT A PES FILE" + b"\x00" * 600)

    def test_flags_a_design_bigger_than_the_hoop(self):
        block = bytes([0x00, 0x00, 0x84, 0xB0, 0x00, 0xFF])   # +1200 (120 mm)
        d = pes.parse(pes_bytes(block))
        self.assertTrue(any("hoop" in p for p in pes.problems(d)))

    def test_white_thread_preview_is_drawn_on_dark_fabric(self):
        block = bytes([0x00, 0x00, 0x0A, 0x00, 0xFF])
        for colors, fabric in (((29,), pes.DARK_FABRIC), ((20,), pes.LIGHT_FABRIC)):
            with tempfile.TemporaryDirectory() as t:
                out = os.path.join(t, "p.png")
                pes.render_png(pes.parse(pes_bytes(block, colors=colors)), out)
                with open(out, "rb") as f:
                    png = f.read()
                start = png.index(b"IDAT") + 4
                corner = zlib.decompress(png[start:png.index(b"IEND") - 8])[1:4]
                self.assertEqual(tuple(corner), fabric, colors)

    def test_preview_is_a_png(self):
        with tempfile.TemporaryDirectory() as t:
            out = os.path.join(t, "p.png")
            pes.render_png(pes.read(TEE), out)
            with open(out, "rb") as f:
                self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")


class SendOverWiFi(unittest.TestCase):
    def setUp(self):
        self.srv = fake_machine.start()
        self.old_port = wlan.PORT
        wlan.PORT = self.srv.server_port

    def tearDown(self):
        wlan.PORT = self.old_port
        self.srv.shutdown()
        self.srv.server_close()

    def test_python_default_tls_cannot_talk_to_a_static_rsa_machine(self):
        # Why wlan relaxes its TLS settings: machines reported by other
        # projects offer only static-RSA ciphers, which Python's defaults
        # leave out. (SE700 firmware 1.72 takes ECDHE, which they allow.)
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        c = http.client.HTTPSConnection("127.0.0.1", self.srv.server_port, context=ctx, timeout=5)
        with self.assertRaises((ssl.SSLError, ConnectionResetError)):
            c.request("GET", "/info")

    def test_info_and_status(self):
        i = wlan.info("127.0.0.1")
        self.assertTrue(wlan.takes_designs(i))
        self.assertEqual(wlan.field_mm(i), (100.0, 100.0))
        s = wlan.status("127.0.0.1")
        self.assertEqual(s["free"], 900000)
        self.assertEqual(s["files"], ["32770.PES"])

    def test_send_delivers_the_file_byte_for_byte(self):
        wlan.send("127.0.0.1", TEE)
        name, data = self.srv.uploads[-1]
        self.assertEqual(name, "SMOL-TEE.pes")
        with open(TEE, "rb") as f:
            self.assertEqual(data, f.read())

    def test_send_refuses_when_the_pocket_is_full(self):
        self.srv.free = 100
        with self.assertRaises(wlan.MachineError):
            wlan.send("127.0.0.1", TEE)
        self.assertEqual(self.srv.uploads, [])

    def test_send_refuses_formats_the_machine_cannot_read(self):
        with tempfile.NamedTemporaryFile(suffix=".jef") as f:
            with self.assertRaises(wlan.MachineError):
                wlan.send("127.0.0.1", f.name)

    def test_wake_returns_once_the_machine_answers(self):
        self.assertTrue(wlan.wake("127.0.0.1", seconds=5))

    def test_wake_gives_up_at_once_where_nothing_listens(self):
        # A refused connection means an awake device that isn't a machine:
        # no point knocking for 35 seconds.
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            wlan.PORT = s.getsockname()[1]
        start = time.monotonic()
        self.assertFalse(wlan.wake("127.0.0.1", seconds=10))
        self.assertLess(time.monotonic() - start, 2)

    def test_wake_and_ask_waits_out_a_machine_that_hangs_up_while_waking(self):
        # Seen on a real SE700: the port opens, then the first requests
        # drop (Python's and curl's both) before the web server answers.
        self.srv.groggy = 4   # two per request: Python, then curl
        with self.assertRaises(wlan.Unreachable):
            wlan.info("127.0.0.1")
        i = wlan.wake_and_ask("127.0.0.1", seconds=10)
        self.assertEqual(i["name"], "Test SE700")

    def test_wake_and_ask_returns_none_where_nothing_listens(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            wlan.PORT = s.getsockname()[1]
        self.assertIsNone(wlan.wake_and_ask("127.0.0.1", seconds=5))

    def test_curl_fallback_speaks_to_the_machine(self):
        code, body = wlan._curl_request("127.0.0.1", "GET", "/info", None,
                                        {"User-Agent": wlan.UA}, 10)
        self.assertEqual(code, 200)
        self.assertIn(b"pedxml", body)


SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">
<defs><style>.bg{fill:#fff}</style></defs>
<rect class="bg" width="100" height="50"/>
<rect x="10" y="10" width="30" height="30"/>
<circle cx="70" cy="25" r="15" style="fill:#ff0000"/>
<path d="M0 0 L5 5" fill="white" stroke="black"/>
</svg>"""


class PrepSVG(unittest.TestCase):
    def run_prep(self, **kw):
        with tempfile.TemporaryDirectory() as t:
            src, dst = os.path.join(t, "a.svg"), os.path.join(t, "b.svg")
            with open(src, "w") as f:
                f.write(SVG)
            counts = prep.prep_svg(src, dst, 80, **kw)
            return counts, ET.parse(dst).getroot()

    def shapes(self, root):
        return [el for el in root.iter() if el.tag.split("}")[-1] in prep.SHAPES]

    def test_takes_out_white_background_and_keeps_stroked_shapes(self):
        (removed, kept), root = self.run_prep()
        self.assertEqual((removed, kept), (1, 3))
        self.assertEqual(root.get("width"), "80.00mm")
        self.assertEqual(root.get("height"), "40.00mm")

    def test_keep_white_keeps_everything(self):
        (removed, _), _ = self.run_prep(keep_white=True)
        self.assertEqual(removed, 0)

    def test_thread_recolors_every_shape(self):
        _, root = self.run_prep(thread="#ffffff")
        self.assertTrue(all(el.get("fill") == "#ffffff" for el in self.shapes(root)))

    def test_satin_puts_the_design_in_a_satin_group(self):
        _, root = self.run_prep(satin=True)
        groups = [el for el in root if el.tag.endswith("g")]
        self.assertEqual(groups[0].get("id"), "design satin")


@unittest.skipUnless(engine.find(), "ZigZag isn't installed (smol-stitch setup)")
class MakeEndToEnd(unittest.TestCase):
    def test_make_turns_the_smol_logo_into_a_76mm_tee_file(self):
        out = tempfile.mkdtemp()
        try:
            res = subprocess.run([sys.executable, os.path.join(ROOT, "smol-stitch"), "make",
                                  os.path.join(ROOT, "designs/smol/source/smol-logo.svg"),
                                  "--for", "tshirt", "-o", out],
                                 capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
            d = pes.read(os.path.join(out, "SMOL_LOGO.pes"))
            self.assertAlmostEqual(d.size_mm[0], 76, delta=76 * 0.03)
            self.assertEqual(pes.problems(d), [])
            self.assertTrue(os.path.exists(os.path.join(out, "SMOL_LOGO-steps.md")))
        finally:
            shutil.rmtree(out)


if __name__ == "__main__":
    unittest.main()
