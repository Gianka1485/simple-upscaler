# Simple Upscaler

## Windows

Extract the entire ZIP to a writable folder. Install Python 3.10 or later with Tk support.
Double-click Start.bat. The first launch needs internet access to install the dependencies
in a local .venv. Images are processed locally.

Alternatively, from the folder containing simple_upscaler.py run

    python -m pip install -r requirements.txt
    python simple_upscaler.py

## Layout

The left panel previews the selected image. Click it to select files or drop files on the window.
The right panel controls scale, batch navigation, names and export. The arrows update both
the preview and the current name. The dimensions under the preview show the original and
the planned PNG size. Only the thumbnail is reduced to fit the panel.

## Workflow

1. Drop one or more still images onto the window, or click the selection area. A new selection replaces the previous batch.
2. Use − and + to select 2× through 16×. The factor applies to all selected images.
3. Leave the name empty for the suggested name, or type your own. Use ‹ and › to review individual names in a batch. The .png extension is automatic.
4. Choose Browse for a common output folder. Reset returns to each source folder.
5. Click Upscale. For existing files, Yes replaces the file, No skips it and Cancel stops the batch before any writes.

PNG, JPG/JPEG, WebP and BMP inputs are decoded to 8-bit RGBA, then enlarged by nearest neighbor.
PNG output preserves decoded pixel values, including alpha. Generation metadata is not explicitly copied.
Large factors can use substantial RAM. A 1024 × 1024 image at 16× needs about 1 GiB for the output buffer alone.

## Project

- simple_upscaler.py starts the application.
- upscaler/ui.py handles the window, file selection and background processing.
- upscaler/images.py handles file names, safety checks and PNG export.
- Run python -m unittest -v to test image processing and file handling.
