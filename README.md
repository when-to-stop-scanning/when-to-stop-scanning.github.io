# When to Stop Scanning: project page

Project page of *When to Stop Scanning: Reconstruction-Guided Adaptive MRI Acquisition* by Carlo Schreiber, Karanpartap Singh and Ehsan Adeli (Stanford University), under review at MIDL 2027.

Live at https://when-to-stop-scanning.github.io/

The site is static: `index.html`, `styles.css`, `site.js` and `assets/` are everything GitHub Pages serves, and `.nojekyll` tells Pages to serve them as they are.

## Preview

```
python3 -m http.server 8000
```

Run this in the folder that holds `index.html`, then open http://localhost:8000.

## How the page is built

The page is maintained in the authors' research repository, next to the manuscript, and pushed here. Its text lives in `tools/index.template.html`, and `index.html` is generated from it by `tools/build.py`. Every `{{key}}` in the template is filled with the value that `\R{key}` prints in the paper, read from the manuscript's `numbers.tex`, so the numbers on the page and in the paper come from one source. `{{key|n}}` drops the percent sign for table cells whose header carries the unit, and the build stops when a key is missing.

`tools/make_assets.py` makes the web images from the manuscript figures (it needs Pillow, `pdftocairo` and `cwebp`). The step-through under "Follow one acquisition" reads the JSON block next to it in the template, which holds the saved scores of the slice in the paper's Figure 1. The reconstructions shown beside the k-space views are regenerated for that slice by `tools/make_recon_frames.py` with the paper's settings (about 20 minutes on a laptop CPU), because the paper's records keep only scalars.

Both scripts expect the research repository's layout (`MIDL2027/Website` next to `MIDL2027/stopping`) and do not run from this repository alone.

## Updating the live site

From the research repository:

```
python3 MIDL2027/Website/tools/build.py
python3 MIDL2027/Website/tools/publish.py -m "Describe the change"
```

`publish.py` clones this repository into a temporary folder, replaces its contents with `MIDL2027/Website`, commits and pushes to `main`. Pages redeploys within a minute or two.

## Placeholders

- The Paper and Code buttons are disabled until each is public. The template marks the spots for the links.
- Once the paper is on arXiv or OpenReview, also update the BibTeX entry and the line above it.

## Credits

The layout follows the project page at satellite-acquisition.github.io, whose styling was adapted from the SPAR-MPC website. Data and image credits are in the Acknowledgments section of the page.
