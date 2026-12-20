from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
from tkinter import filedialog, messagebox
import customtkinter as ct
from tkinterdnd2 import COPY, DND_FILES, REFUSE_DROP, TkinterDnD
from .images import EXTENSIONS, Picture, export, plan, preview

INK, MUTED, PAPER = "#282541", "#605F75", "#FAF9FE"
LILAC, MINT, PURPLE = "#EBE6FF", "#CCF4E6", "#6251B6"


def shorten(value, limit=48):
    return value if len(value) <= limit else value[:17] + "…" + value[18-limit:]


class App:
    def __init__(self, root):
        self.root = root
        root.title("Simple Upscaler")
        root.configure(bg=PAPER)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.pictures = []
        self.index = 0
        self.scale = 2
        self.folder = None
        self.busy = False
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.controls = []

        # The two frames occupy adjacent columns in the same grid row.
        self.build_preview(root)
        self.build_settings(root)
        self.refresh()

        # Accept drops anywhere in the window, including over the preview.
        root.drop_target_register(DND_FILES)
        root.dnd_bind("<<DropEnter>>", self.enter)
        root.dnd_bind("<<DropLeave>>", self.leave)
        root.dnd_bind("<<Drop>>", self.receive)

    def build_preview(self, root):
        panel = ct.CTkFrame(root, fg_color="white", corner_radius=20)
        panel.grid(row=0, column=0, padx=(20, 8), pady=20, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        self.caption = self.label(panel, "Image preview", 15, True)
        self.caption.grid(row=0, padx=18, pady=(12, 6), sticky="w")
        self.drop = self.button(panel, "Select or drop images", self.pick, 396, LILAC, 336)
        self.drop.grid(row=1, padx=16, sticky="nsew")
        self.drop.configure(compound="top", font=("Segoe UI", 15, "bold"),
                            hover_color="#E1DAFF")
        self.details = self.label(panel, "PNG   ·   JPG   ·   WebP   ·   BMP")
        self.details.grid(row=2, pady=(6, 10))

    def build_settings(self, root):
        body = ct.CTkFrame(root, fg_color=PAPER, corner_radius=0)
        body.grid(row=0, column=1, padx=(14, 24), pady=24, sticky="nsew")
        body.grid_columnconfigure(0, minsize=400)
        body.grid_rowconfigure(3, weight=1)
        self.label(body, "Simple Upscaler", 26, True).grid(row=0, sticky="w")
        self.label(body, "Exact pixel scaling   /   PNG output", 13).grid(row=1, sticky="w")
        row = self.row(body, 4)
        self.label(row, "Scale", 15, True).pack(side="left")
        self.plus = self.button(row, "+", lambda: self.change(1), 42)
        self.plus.pack(side="right")
        self.value = self.label(row, "2×", 17, True)
        self.value.configure(width=65)
        self.value.pack(side="right")
        self.minus = self.button(row, "−", lambda: self.change(-1), 42)
        self.minus.pack(side="right")

        row = self.row(body, 5)
        self.label(row, "File name", 14, True).pack(side="left")
        self.next = self.button(row, "›", lambda: self.move(1), 34, LILAC, 28)
        self.next.pack(side="right")
        self.count = self.label(row, "0 / 0")
        self.count.pack(side="right", padx=10)
        self.prev = self.button(row, "‹", lambda: self.move(-1), 34, LILAC, 28)
        self.prev.pack(side="right")
        row = self.row(body, 6, 4)
        self.entry = ct.CTkEntry(row, placeholder_text="Select an image first",
                                height=40, fg_color="white", text_color=INK,
                                border_color="#DDD8EB", placeholder_text_color=MUTED,
                                corner_radius=11, border_width=1)
        self.entry.pack(side="left", fill="x", expand=True)
        self.label(row, ".png").pack(side="right", padx=9)
        self.label(body, "Save to", 14, True).grid(row=7, sticky="w", pady=(14, 3))
        row = self.row(body, 8, 0)
        self.location = self.label(row, "Same folder as each original")
        self.location.pack(side="left")
        self.button(row, "Browse…", self.browse, 90, MINT).pack(side="right")
        self.button(row, "Reset", self.reset, 62, LILAC).pack(side="right", padx=6)
        self.run = self.button(body, "Upscale", self.start, 400, PURPLE, 46)
        self.run.configure(text_color="white", hover_color="#51429E",
                           text_color_disabled="#F9F7FF")
        self.run.grid(row=9, sticky="ew", pady=(22, 4))
        self.status = self.label(body, "Choose images to get started.")
        self.status.grid(row=10)

    def show_preview(self):
        # Only load a thumbnail when the current file changes.
        picture = self.pictures[self.index]
        self.caption.configure(text=shorten(picture.path.name, 36))
        try:
            thumbnail = preview(picture.path)
            image = ct.CTkImage(light_image=thumbnail, size=thumbnail.size)
            self.drop.configure(image=image)
        except (OSError, ValueError, Image.DecompressionBombError):
            self.drop.configure(image=None)
            self.caption.configure(text="Preview unavailable")

    def label(self, parent, text, size=13, bold=False):
        return ct.CTkLabel(parent, text=text, text_color=INK if bold else MUTED,
                           font=("Segoe UI", size, "bold" if bold else "normal"))

    def row(self, body, index, pad=12):
        frame = ct.CTkFrame(body, fg_color="transparent")
        frame.grid(row=index, sticky="ew", pady=(pad, 0))
        return frame

    def button(self, parent, text, command, width, color=LILAC, height=36):
        button = ct.CTkButton(parent, text=text, command=command, width=width,
                              height=height, fg_color=color, hover_color="#DCD5FA",
                              corner_radius=13, text_color=INK,
                              font=("Segoe UI", 14, "bold"))
        self.controls.append(button)
        return button

    def enter(self, event):
        if self.busy:
            return REFUSE_DROP
        self.drop.configure(text="Drop to select the image", fg_color=MINT, hover_color=MINT)
        return COPY

    def leave(self, event):
        self.drop.configure(fg_color=LILAC, hover_color="#E1DAFF")
        self.refresh()
        return COPY

    def receive(self, event):
        if self.busy:
            return REFUSE_DROP
        self.leave(event)
        paths = self.root.tk.splitlist(event.data)
        self.root.after_idle(lambda: self.select(paths))
        return COPY

    def pick(self):
        paths = filedialog.askopenfilenames(
            title="Select images", filetypes=[("Images", " ".join("*"+s for s in EXTENSIONS))])
        if paths:
            self.select(paths)

    def select(self, paths):
        if self.busy:
            return
        items, errors = [], []
        for path in dict.fromkeys(map(Path, paths)):
            try:
                items.append(Picture.read(path))
            except Exception as error:
                errors.append(f"{path.name} — {error}")
        if items:
            self.pictures, self.index = items, 0
            self.load_picture()
        if errors:
            messagebox.showwarning("Some files could not be opened", "\n".join(errors))

    def browse(self):
        folder = filedialog.askdirectory(title="Choose output folder", mustexist=True)
        if folder:
            self.folder = Path(folder)
            self.location.configure(text=shorten(folder, 31))

    def reset(self):
        self.folder = None
        self.location.configure(text="Same folder as each original")

    def remember(self):
        if self.pictures:
            self.pictures[self.index].name = self.entry.get()

    def load_picture(self):
        self.show_preview()
        self.root.focus_set()
        self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        name = self.pictures[self.index].name
        if name:
            self.entry.insert(0, name)
        self.status.configure(text="Ready to upscale.")
        self.refresh()

    def move(self, delta):
        # Each image keeps its own custom name when navigating the batch.
        self.remember()
        self.index += delta
        self.load_picture()

    def change(self, delta):
        self.scale = max(2, min(16, self.scale + delta))
        self.root.focus_set()
        self.refresh()

    def refresh(self):
        n = len(self.pictures)
        if not n:
            self.drop.configure(fg_color=LILAC, text="Select or drop images")
        self.value.configure(text=f"{self.scale}×")
        self.count.configure(text=f"{self.index+1 if n else 0} / {n}")
        for button in self.controls:
            button.configure(state="disabled" if self.busy else "normal")
        for control, condition in [(self.minus, self.scale == 2), (self.plus, self.scale == 16),
                                   (self.prev, not self.index), (self.next, self.index+1 >= n),
                                   (self.entry, not n), (self.run, not n)]:
            control.configure(state="disabled" if self.busy or condition else "normal")
        self.run.configure(text=f"Upscale all ({n})" if n > 1 else "Upscale")
        if n:
            pic = self.pictures[self.index]
            self.drop.configure(text="Click or drop to replace selection")
            w, h = pic.width, pic.height
            self.details.configure(text=f"{w} × {h}    →    {w*self.scale} × {h*self.scale} px")
            if not self.busy:
                self.entry.configure(placeholder_text=pic.default(self.scale))

    def start(self):
        self.remember()
        try:
            jobs = plan(self.pictures, self.folder, self.scale)
        except (ValueError, OSError) as error:
            messagebox.showerror("Check output settings", str(error))
            return
        approved = []
        for source, target in jobs:
            exists = target.exists()
            if exists:
                answer = messagebox.askyesnocancel(
                    "Overwrite image?", f"An image with this name already exists.\n\n{target}"
                    "\n\nOverwrite it? Choose No to skip or Cancel to stop the entire batch.",
                    default="no")
                if answer is None:
                    self.status.configure(text="Cancelled. No images saved.")
                    return
                if not answer:
                    continue
            approved.append((source, target, exists))
        self.pending = iter(approved)
        self.total = len(approved)
        self.done = 0
        self.errors = []
        self.busy = True
        self.root.focus_set()
        self.refresh()
        self.advance()

    def advance(self):
        job = next(self.pending, None)
        if job is None:
            self.busy = False
            self.refresh()
            skipped = len(self.pictures) - self.total
            self.status.configure(text=f"Saved {self.done-len(self.errors)}   ·   "
                                       f"Skipped {skipped}   ·   Failed {len(self.errors)}")
            if self.errors:
                messagebox.showerror("Export errors", "\n".join(self.errors))
            return
        source, target, overwrite = job
        self.status.configure(text=f"Upscaling {self.done+1} of {self.total}…")
        # Export one file at a time on a worker. Only the main thread updates Tk.
        self.future = self.pool.submit(export, source, target, self.scale, overwrite)
        self.poll()

    def poll(self):
        if not self.future.done():
            self.root.after(80, self.poll)
            return
        try:
            self.future.result()
        except Exception as error:
            self.errors.append(str(error) or type(error).__name__)
        self.done += 1
        self.root.after_idle(self.advance)

    def close(self):
        if self.busy:
            messagebox.showinfo("Export in progress", "Please wait until the export finishes.")
            return
        self.pool.shutdown(wait=False)
        self.root.destroy()


def main():
    ct.set_appearance_mode("light")
    root = TkinterDnD.Tk()
    app = App(root)
    root.mainloop()
