"""Prepare the web images of the project page from the manuscript figures.

Run from anywhere:  python3 MIDL2027/Website/tools/make_assets.py
Needs Pillow, pdftocairo (poppler) and cwebp. Nothing is redrawn: the figure
PDFs of the Overleaf draft are rasterized, and the k-space views of the
step-through are copied from the assets of the paper's Figure 1. The
reconstructions of the step-through come from tools/make_recon_frames.py.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image

SITE = Path(__file__).resolve().parents[1]
STOPPING = SITE.parent / 'stopping'
OVERLEAF_FIGS = STOPPING / 'overleaf' / 'figures'
KSPACE = STOPPING / 'figures' / 'headlinefigure' / 'assets'
OUT = SITE / 'assets' / 'figures'
DEMO = SITE / 'assets' / 'demo'
FRAMES = SITE.parents[1] / 'data' / 'website_walkthrough' / 'frames.npz'


def webp(image, path, width=None, quality=90, lossless=False):
    if width and image.width > width:
        image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / 'in.png'
        image.save(png)
        args = ['cwebp', '-quiet', '-m', '6']
        args += ['-lossless'] if lossless else ['-q', str(quality), '-sharp_yuv']
        subprocess.run(args + [str(png), '-o', str(path)], check=True)
    print(f'{path.relative_to(SITE)}  {image.width}x{image.height}  {path.stat().st_size // 1024} kB')


def rasterize(pdf, dpi=300):
    with tempfile.TemporaryDirectory() as tmp:
        stem = Path(tmp) / 'page'
        subprocess.run(['pdftocairo', '-png', '-r', str(dpi), '-singlefile', str(pdf), str(stem)], check=True)
        return Image.open(f'{stem}.png').convert('RGB')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    DEMO.mkdir(parents=True, exist_ok=True)
    webp(rasterize(OVERLEAF_FIGS / 'fig_qualitative.pdf'), OUT / 'qualitative.webp', width=2000, quality=90)
    webp(rasterize(OVERLEAF_FIGS / 'fig_cost_risk.pdf', dpi=330), OUT / 'cost-risk.webp', lossless=True)
    # k-space views of the step-through slice at every acquisition level
    for name in ('16', '8', '6', '4', '3', '2', '1p5', '1'):
        shutil.copyfile(KSPACE / f'fastmri_kspace_R{name}.png', DEMO / f'kspace-R{name}.png')
    recon_frames()


def recon_frames():
    """Reconstruction of the step-through slice at every level: magnitude of the two-sample mean, one window for all."""
    import numpy as np
    if not FRAMES.exists():
        print(f'skipped the reconstructions: {FRAMES} is missing (run tools/make_recon_frames.py run)')
        return
    frames = np.load(FRAMES)
    peak = float(np.percentile(np.abs(frames['reference']), 99.5))     # the display window of every level
    for level, mean in zip(frames['levels'], frames['mean']):
        name = f'{level:g}'.replace('.', 'p')
        pixels = np.round(np.clip(np.abs(mean) / peak, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(pixels, mode='L').save(DEMO / f'recon-R{name}.png', optimize=True)
        print(f'assets/demo/recon-R{name}.png  {pixels.shape[1]}x{pixels.shape[0]}')


if __name__ == '__main__':
    main()
