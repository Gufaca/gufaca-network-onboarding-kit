import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

try:
    import zxingcpp
except ImportError:
    zxingcpp = None

ROOT = Path(__file__).resolve().parent
URL = "https://atelier.example/services"
LONG_URL = "https://atelier.example/campagne?utm_source=carte&utm_medium=qr&utm_campaign=" + "a" * 62
STYLES = ("clair", "nuit", "sauge")

def run(*args):
    return subprocess.run([sys.executable, str(ROOT / "generate_member_assets.py"), *args],
                          capture_output=True, text=True, timeout=30)

def decoded(path):
    with Image.open(path) as im:
        return [code.text for code in zxingcpp.read_barcodes(im.convert("RGB"))]

class TestMemberEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.photo = root / "abstract-photo.png"
        cls.logo = root / "test-logo.png"
        Image.new("RGB", (255, 250), "#99bffc").save(cls.photo)
        Image.new("RGB", (230, 170), "#1a405c").save(cls.logo)
        cls.full = root / "full"
        a = run("--member", "--name", "Sam Exemple", "--company", "Atelier Exemple",
                "--role", "Ébéniste", "--website", URL, "--email", "sam@atelier.example",
                "--subtitle", "Mobilier sur mesure", "--photo", str(cls.photo),
                "--logo", str(cls.logo), "--out-dir", str(cls.full))
        if a.returncode != 0:
            raise RuntimeError(a.stderr)
        cls.minimal = root / "minimal"
        # Old custom CLI spelling still selects member, never demo.
        b = run("--name", "Alex Test", "--company", "Studio Test", "--out-dir", str(cls.minimal))
        if b.returncode != 0:
            raise RuntimeError(b.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_all_dimensions_and_print_resolution(self):
        for case in (self.full, self.minimal):
            self.assertEqual(len(list(case.iterdir())), 19 if case == self.full else 18)
            for style in STYLES:
                for ext in ("png", "jpg"):
                    with Image.open(case / f"affiche-{style}.{ext}") as img:
                        self.assertEqual(img.size,(2400,2400))
                        self.assertAlmostEqual(img.info["dpi"][0],300,delta=1)
                for suffix,dims in (("HD",(1376,768)),("300x180",(300,180))):
                    with Image.open(case / f"banniere-{style}-{suffix}.jpg") as img:
                        self.assertEqual(img.size,dims)

    @unittest.skipUnless(zxingcpp, "Optional optical QR decoder not installed")
    def test_all_six_print_images_decode_the_public_url_exactly(self):
        for style in STYLES:
            for ext in ("png", "jpg"):
                with self.subTest(style=style, ext=ext):
                    self.assertEqual(decoded(self.full / f"affiche-{style}.{ext}"),[URL])
                    self.assertEqual(decoded(self.minimal / f"affiche-{style}.{ext}"),[])

    def test_standalone_qr_canvas_has_white_margin_and_print_resolution(self):
        self.assertFalse((self.minimal / "qr-site.png").exists())
        with Image.open(self.full / "qr-site.png") as image:
            self.assertEqual(image.size, (600, 600))
            self.assertAlmostEqual(image.info["dpi"][0], 300, delta=1)
            dark = image.convert("L").point(lambda pixel: 255 - pixel)
            left, top, right, bottom = dark.getbbox()
            self.assertGreaterEqual(min(left, top, 600 - right, 600 - bottom), 4)

    @unittest.skipUnless(zxingcpp, "Optional optical QR decoder not installed")
    def test_long_campaign_url_decodes_in_standalone_and_resized_posters(self):
        dest = Path(self.tmp.name) / "campaign"
        result = run("--member", "--name", "Sam Exemple", "--company", "Atelier Exemple",
                     "--website", LONG_URL, "--out-dir", str(dest))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(decoded(dest / "qr-site.png"), [LONG_URL])
        for style in STYLES:
            with self.subTest(style=style):
                with Image.open(dest / f"affiche-{style}.jpg") as image:
                    screen = image.resize((900, 900), Image.Resampling.LANCZOS)
                    self.assertEqual([code.text for code in zxingcpp.read_barcodes(screen)], [LONG_URL])

    def test_bilingual_text_lacks_historical_fallbacks_and_claims(self):
        for case, identity in ((self.full,"Sam Exemple"),(self.minimal,"Alex Test")):
            pages = list(case.glob("*.md"))
            self.assertEqual(len(pages),6)
            for path in pages:
                text = path.read_text(encoding="utf-8")
                self.assertIn(identity,text)
                for forbidden in ("GUFACA","gufaca.com","Alpha Oumar Sow","14 jours","14 business days","conformité","compliance"):
                    self.assertNotIn(forbidden,text)
                if case == self.minimal:
                    self.assertNotIn("https://",text)
                    self.assertNotIn("atelier.example",text)
                    self.assertNotIn("Ébéniste",text)
                else:
                    self.assertIn(URL,text)

    def test_supplied_logo_and_photo_pixels_and_no_unsupplied_portrait(self):
        for style in STYLES:
            with Image.open(self.full/f"affiche-{style}.png") as im:
                self.assertEqual(im.getpixel((2000,455)),(26,64,92)) # supplied logo
                self.assertEqual(im.getpixel((1965,1365)),(153,191,252)) # supplied portrait stand-in
            with Image.open(self.minimal/f"affiche-{style}.png") as im:
                self.assertNotEqual(im.getpixel((1965,1365)),(153,191,252))

    def test_demo_with_another_member_never_writes(self):
        out = Path(self.tmp.name)/"bad-demo"
        r = run("--demo","--name","Sam Exemple","--out-dir",str(out))
        self.assertEqual(2,r.returncode)
        self.assertIn("--member",r.stderr)
        self.assertFalse(out.exists())

    def test_incomplete_member_missing_media_or_invalid_url_does_not_write(self):
        root = Path(self.tmp.name)
        for i, opts in enumerate([
            [],
            ["--name","Sam Exemple"],
            ["--name","Sam Exemple","--company","Atelier Exemple","--website","atelier.example"],
            ["--name","Sam Exemple","--company","Atelier Exemple","--website","https://sam@atelier.example"],
            ["--name","Sam Exemple","--company","Atelier Exemple","--photo",str(root / "missing.png")],
        ]):
            with self.subTest(opts=opts):
                out = root / f"bad-member-{i}"
                r = run("--member",*opts,"--out-dir",str(out))
                self.assertEqual(2,r.returncode)
                self.assertFalse(out.exists())

    def test_refuses_to_mix_output_directories(self):
        old = (self.full / "profil_membre_fr.md").read_bytes()
        r = run("--member","--name","Autre Exemple","--company","Autre Atelier","--out-dir",str(self.full))
        self.assertEqual(2,r.returncode)
        self.assertEqual(old,(self.full / "profil_membre_fr.md").read_bytes())
        self.assertEqual(len(list(self.full.iterdir())), 19)

if __name__ == "__main__":
    unittest.main()
