"""Prepare the web images of the project page from the manuscript figures.

Run from anywhere:  python3 MIDL2027/Website/tools/make_assets.py
Needs Pillow, pdftocairo (poppler) and cwebp. Nothing is redrawn: the figure
PDFs of the Overleaf draft are rasterized, and the k-space views of the
step-through are copied from the assets of the paper's Figure 1.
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
    webp(rasterize(OVERLEAF_FIGS / 'fig_m4raw_qualitative.pdf'), OUT / 'm4raw-qualitative.webp', width=2400, quality=88)
    webp(rasterize(OVERLEAF_FIGS / 'fig_cost_risk.pdf', dpi=330), OUT / 'cost-risk.webp', lossless=True)
    # k-space views of the step-through slice at every acquisition level
    for name in ('16', '8', '6', '4', '3', '2', '1p5', '1'):
        shutil.copyfile(KSPACE / f'fastmri_kspace_R{name}.png', DEMO / f'kspace-R{name}.png')


if __name__ == '__main__':
    main()
