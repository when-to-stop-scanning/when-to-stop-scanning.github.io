"""Reconstruct the walkthrough slice at every acquisition level and keep the images.

The "Follow one acquisition" step-through shows one held-out fastMRI slice. The paper's records hold only
scalars, so the reconstructions behind them have to be regenerated before the page can show them. This
script reruns the paper's cascade for that slice (same packed data, masks, sampler seeds, T = 30 steps,
K = 2 posterior samples) with the stopmri package and stores, for every level, the two posterior samples
and their mean.

The sampler's random stream depends on the device, so a CPU rerun draws other samples than the GPU run
behind the paper's records. The script therefore also writes the scores of this rerun (records.jsonl), which
`compare` prints next to the saved ones.

    .venv/bin/python MIDL2027/Website/tools/make_recon_frames.py run      # about half an hour on a laptop CPU
    .venv/bin/python MIDL2027/Website/tools/make_recon_frames.py compare
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
VOLUME, SLICE = "file_brain_AXT2_200_2000019", 8          # the slice of the paper's Figure 1
TAG = "F3D"


def run(a):
    import torch
    from stopmri import protocol as P, provenance, uq, uqh, uqv2, uqv3
    from stopmri.edm_loader import load_edm_model

    out = Path(a.out)
    if out.exists():
        if not a.force:
            raise SystemExit(f"{out} exists; pass --force to replace it (a resumed cascade would skip finished levels).")
        shutil.rmtree(out)
    (out / "packed").mkdir(parents=True)
    log = lambda *parts: print(time.strftime("%H:%M:%S"), *parts, flush=True)

    packed = uqh.pack_volume(str(Path(a.raw) / f"{a.volume}.h5"), P.F_SLICES)
    npz = out / "packed" / f"{a.volume}.npz"
    np.savez(npz, **{k: (np.asarray(v) if not isinstance(v, str) else np.array(v)) for k, v in packed.items()})
    case = next(c for c in uqv2.load_packed(str(npz)) if c.key.endswith(f"|{a.slice}"))
    log("case", case.key, "reference", tuple(case.ref.shape))

    net = load_edm_model(str(a.checkpoint), method="auto", device=a.device,
                         adps_root=str(provenance.default_adps_root())).eval().requires_grad_(False)
    frames = {}

    class Capture(uqv3.RunnerV3):
        def run(self, probe, case, tag, *, post=None, **kwargs):
            if post is not None:
                inner = post

                def post(X, meas, rec):
                    K = int(meas["K"])
                    frames[tag] = dict(mean=X[:K].mean(0).detach().cpu().numpy().astype(np.complex64),
                                       samples=X[:K].detach().cpu().numpy().astype(np.complex64))
                    log("captured", tag)
                    return inner(X, meas, rec)
            return super().run(probe, case, tag, post=post, **kwargs)

    runner = Capture(str(out / "records.jsonl"), uq.make_denoiser(net), T=a.T, device=a.device, sigma_max=P.SIGMA_MAX)
    field = float(packed["field"])
    extra = dict(coils=int(packed["n_coils"]), field=round(field, 1) if np.isfinite(field) else None,
                 model=str(packed["model"]), cgroup=P.CGROUP[str(packed["acquisition"])],
                 protocol_fingerprint="website_walkthrough")
    started = time.time()
    with torch.no_grad():
        uqv3.run_cascade(runner, case, TAG, P.F_LEVELS, K=P.K, mkw_of=lambda level: dict(R=level, K=P.K),
                         kappa_of=lambda level: P.F_KAPPA[level], skw=dict(detail=False), extra=extra)
    levels = list(P.F_LEVELS)
    np.savez_compressed(
        out / "frames.npz", levels=np.array(levels, float),
        mean=np.stack([frames[f"L{L:g}"]["mean"] for L in levels]),
        samples=np.stack([frames[f"L{L:g}"]["samples"] for L in levels]),
        reference=np.asarray(case.ref).astype(np.complex64), region=np.asarray(case.region, bool))
    (out / "frames.json").write_text(json.dumps(dict(
        key=case.key, levels=levels, T=a.T, K=P.K, device=a.device, torch=torch.__version__,
        minutes=round((time.time() - started) / 60, 1),
        note="Rerun of the paper's cascade for the website walkthrough; on a CPU the sampler draws differ from the "
             "GPU run behind the paper's records."), indent=1) + "\n")
    log(f"wrote {out / 'frames.npz'} in {(time.time() - started) / 60:.1f} min")


def compare(a):
    """Scores and error of the rerun against the paper's records for the same slice."""
    import pandas as pd
    key = f"fastmri|{a.volume}|{a.slice}"
    new = pd.read_json(Path(a.out) / "records.jsonl", lines=True)
    ref = pd.read_json(a.reference_records, lines=True)
    ref = ref[(ref.key == key) & (ref.probe == "F3")].set_index("level")
    new = new[new.key == key].set_index("level")
    columns = ["nmse", "pred_probe_nmse", "delta_probe_prev1"]
    table = pd.concat({"paper": ref[columns], "rerun": new[columns]}, axis=1).sort_index(ascending=False)
    with pd.option_context("display.width", 200, "display.float_format", "{:.3e}".format):
        print(table.to_string())
    ratio = (new[columns] / ref[columns]).replace([np.inf, -np.inf], np.nan)
    print("\nrerun / paper, median over levels:", {c: round(float(ratio[c].median()), 3) for c in columns})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("run", "compare"))
    ap.add_argument("--volume", default=VOLUME)
    ap.add_argument("--slice", type=int, default=SLICE)
    ap.add_argument("--raw", default=str(ROOT / "data" / "multicoil_val"))
    ap.add_argument("--checkpoint", default=str(ROOT / "checkpoints" / "edm" / "supervised_R=1"))
    ap.add_argument("--out", default=str(ROOT / "data" / "website_walkthrough"))
    ap.add_argument("--reference-records", default=str(ROOT / "data" / "h100" / "uq_v3_results" / "records.jsonl"))
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--T", type=int, default=30)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    {"run": run, "compare": compare}[args.command](args)
