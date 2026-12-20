from dataclasses import dataclass
from pathlib import Path
import os
import tempfile
from PIL import Image

EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def preview(path, bounds=(360, 280)):
    """Fit a copy inside the preview panel without cropping the original."""
    with Image.open(path) as image:
        # Only the display copy is reduced. Export reopens the full-size file.
        image.thumbnail(bounds, Image.Resampling.LANCZOS)
        return image.convert("RGBA")


@dataclass
class Picture:
    """Store dimensions and the editable name without holding a whole batch in RAM."""
    path: Path
    width: int
    height: int
    name: str = ""

    @classmethod
    def read(cls, path):
        if path.suffix.lower() not in EXTENSIONS:
            raise ValueError("Unsupported file type.")
        with Image.open(path) as source:
            if getattr(source, "is_animated", False):
                raise ValueError("Please choose a still image.")
            return cls(path, *source.size)

    def default(self, scale):
        return f"{self.path.stem}_SimpleUpscaler_{scale}x"

    def filename(self, scale):
        stem = self.name.strip() or self.default(scale)
        if stem.lower().endswith(".png"):
            stem = stem[:-4]
        reserved = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
        reserved.update(f"{key}{i}" for key in ("COM", "LPT") for i in "123456789¹²³")
        if (not stem or stem.endswith((" ", ".")) or
                any(c in '<>:"/\\|?*' or ord(c) < 32 for c in stem) or
                stem.split(".")[0].rstrip().upper() in reserved):
            raise ValueError(f"Choose a valid file name for {self.path.name}.")
        return stem + ".png"


def plan(pictures, folder, scale):
    # Validate the entire batch before writing any files.
    if type(scale) is not int or not 2 <= scale <= 16:
        raise ValueError("Choose a whole number from 2 to 16.")
    originals = {str(p.path.resolve()).casefold() for p in pictures}
    seen = set()
    jobs = []
    for picture in pictures:
        target = (folder or picture.path.parent) / picture.filename(scale)
        key = str(target.resolve()).casefold()
        if key in originals:
            raise ValueError(f"Keep the original file. Rename {target.name}.")
        if key in seen:
            raise ValueError(f"Two images would use {target.name}. Rename one of them.")
        if target.is_symlink() or (target.exists() and not target.is_file()):
            raise ValueError(f"Choose another name for {target.name}.")
        seen.add(key)
        jobs.append((picture.path, target))
    return jobs


def export(source, target, scale, replace=False):
    # Encode before replacing a confirmed existing file.
    temp = None
    try:
        with Image.open(source) as image:
            size = (image.width * scale, image.height * scale)
            with image.convert("RGBA") as rgba:
                # Nearest neighbor copies each pixel into a square of identical pixels.
                with rgba.resize(size, Image.Resampling.NEAREST) as result:
                    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                        temp = Path(stream.name)
                        result.save(stream, format="PNG")
        if not replace:
            # Reserve the destination exclusively, even if another app created it meanwhile.
            target.touch(exist_ok=False)
        try:
            os.replace(temp, target)
        except OSError:
            if not replace:
                target.unlink(missing_ok=True)
            raise
    finally:
        if temp:
            temp.unlink(missing_ok=True)
