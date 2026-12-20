import tempfile
import unittest
from pathlib import Path
from PIL import Image
from upscaler.images import Picture, plan, export, preview


class UpscalerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / "Drawing 01.png"
        image = Image.new("RGBA", (3, 2))
        image.putdata([(21, 3, 1, 0), (2, 7, 5, 10), (2, 8, 90, 255)] * 2)
        image.save(self.source)
        image.save(self.source.with_suffix(".webp"), lossless=True)
        image.convert("RGB").save(self.source.with_suffix(".jpg"))
        self.pic = Picture.read(self.source)

    def test_preview(self):
        for size, expected in [((800, 400), (360, 180)), ((400, 800), (140, 280)),
                               ((120, 80), (120, 80))]:
            Image.new("RGBA", size, (30, 60, 90, 128)).save(self.source)
            original = self.source.read_bytes()
            thumbnail = preview(self.source)
            self.assertEqual(thumbnail.size, expected)
            self.assertEqual(thumbnail.getpixel((0, 0))[3], 128)
            self.assertEqual(self.source.read_bytes(), original)

    def test_pixels(self):
        for suffix in [".png", ".jpg", ".webp"]:
            source = self.source.with_suffix(suffix)
            with Image.open(source) as image:
                rgba = image.convert("RGBA")
            for scale in range(2, 17):
                dest = self.folder / f"result-{scale}{suffix}.png"
                export(source, dest, scale)
                with Image.open(dest) as output:
                    self.assertEqual(output.size, (3*scale, 2*scale))
                    for y in range(output.height):
                        for x in range(output.width):
                            self.assertEqual(output.getpixel((x,y)), rgba.getpixel((x//scale,y//scale)))

    def test_overwrite(self):
        target = self.folder / "existing.png"
        target.write_bytes(b"old")
        with self.assertRaises(FileExistsError):
            export(self.source, target, 2)
        self.assertEqual(target.read_bytes(), b"old")
        export(self.source, target, 2, True)
        with Image.open(target) as result:
            self.assertEqual(result.size, (6,4))

    def test_names(self):
        self.assertEqual(self.pic.filename(16), "Drawing 01_SimpleUpscaler_16x.png")
        other = Picture.read(self.source.with_suffix(".jpg"))
        with self.assertRaises(ValueError):
            plan([self.pic, other], None, 3)
        for invalid in ["../name", "NUL", "Drawing 01.png", "bad:"]:
            self.pic.name = invalid
            with self.assertRaises(ValueError):
                plan([self.pic], None, 2)
        self.pic.name = "Edited.png"
        self.assertEqual(plan([self.pic], self.folder, 2)[0][1], self.folder / "Edited.png")


if __name__ == "__main__":
    unittest.main()
