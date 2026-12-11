"""Resume the five-minute regional archive, checkpointing each completed date."""

import argparse
import json
import sys
import traceback
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from associate import match
from detect import network
from flight_windows import legs
from frames import collect, minutes
from link_masks import process
from score_frames import score
from track_survival import report
from verify_links import check
from window_config import cache, indices, leads, nx, ny
from winds import forecast


@torch.inference_mode()
def accelerate(model, day, batch):
    """Batched single-precision GPU equivalent of tiled CPU segmentation."""
    folder = cache / day
    for m in minutes:
        dest = folder / f"mask{m}.npy"
        if dest.exists():
            continue
        scene = np.load(folder / f"scene{m}.npy")
        tiles = np.stack(
            [
                scene[:, y : y + 256, x : x + 256]
                for y in range(0, ny, 256)
                for x in range(0, nx, 256)
            ]
        )
        tensor = torch.from_numpy(tiles).cuda().float() / 255
        logits = torch.cat(
            [model(chunk).float()[:, 0] for chunk in tensor.split(batch)]
        )
        out = logits.sigmoid().mul(255).round().byte().cpu().numpy()
        out = (
            out.reshape(ny // 256, nx // 256, 256, 256)
            .transpose(0, 2, 1, 3)
            .reshape(ny, nx)
        )
        tmp = folder / "accel.tmp.npy"
        np.save(tmp, out)
        tmp.replace(dest)
        print(day, m, "cuda", flush=True)


def complete(day):
    folder = cache / day
    return all((folder / f"mask{m}.npy").exists() for m in minutes)


def validate(day):
    d = cache / day
    families = pd.read_csv(d / "families.csv")
    frames = pd.read_parquet(d / "linked.pq")
    matched = pd.read_csv(d / "screened.csv")
    summary = pd.read_csv(d / "matches.csv")
    assert len(summary) == 3 and set(summary.offset) == {0, -35, 35}
    assert not families.family.duplicated().any()
    assert not frames.duplicated(["family", "minute"]).any()
    assert not matched.duplicated(["offset", "flight"]).any()
    assert not matched.duplicated(["offset", "family"]).any()
    assert set(matched.family) <= set(families.family)
    assert (
        frames.groupby("family").size().sort_index().values
        == families.sort_values("family").observations.values
    ).all()
    assert families.observations.sum() == len(frames)
    assert (families.duration == families.end - families.start).all()
    assert (families.duration == 5 * (families.observations - 1 + families.gaps)).all()
    assert (families.landmark - families.start).between(10, 20).all()
    for row in summary.itertuples():
        assert row.retained == sum(matched.offset == row.offset)
    return {
        "date": day,
        "families": len(families),
        "linked": int((matched.offset == 0).sum()),
        "screened": int(((matched.offset == 0) & matched.verified_rule.eq(True)).sum()),
    }


def run(day, opts, model):
    folder = cache / day
    folder.mkdir(exist_ok=True, parents=True)
    if (folder / "screened.csv").exists() and not opts.relink:
        return validate(day)
    if not complete(day):
        if opts.cached_only:
            raise FileNotFoundError("incomplete masks")
        if not all(
            (folder / f"scene{m}.npy").exists() or (folder / f"mask{m}.npy").exists()
            for m in minutes
        ):
            collect(day)
        if model[0] is None:
            model[0] = network(opts.detector.resolve(), opts.weights).to(
                opts.device, memory_format=torch.channels_last
            )
        if opts.device == "cuda":
            accelerate(model[0], day, opts.batch)
        else:
            score(model[0], day, 0)
        if not complete(day):
            raise FileNotFoundError("missing scan, day excluded")
    if not opts.cached_only:
        for lead in leads:
            forecast(day, lead)
        if not (folder / "legs.pq").exists():
            legs(day)
    process(day)
    match(day)
    check(day)
    info = validate(day)
    if opts.compact:
        # Keep the masks, lineage, weather and local anonymous legs for reanalysis.
        for i in indices:
            (folder / f"positions{i}.pq").unlink(missing_ok=True)
        for m in minutes:
            (folder / f"scene{m}.npy").unlink(missing_ok=True)
    return info


def selected(opts):
    if opts.dates:
        values = opts.dates
    else:
        order = pd.read_csv(opts.plan, dtype={"date": str})
        values = order.loc[order.partition == opts.partition, "date"].tolist()
    days = list(dict.fromkeys(values))
    for day in days:
        if len(day) != 8 or datetime.strptime(day, "%Y%m%d").year not in range(
            2021, 2025
        ):
            raise ValueError(day)
    return days


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("dates", nargs="*")
    cli.add_argument("--plan", type=Path, default=Path("results/tracking/calendar.csv"))
    cli.add_argument(
        "--partition", choices=["pilot", "expand", "reserve"], default="pilot"
    )
    cli.add_argument("--detector", type=Path, default=cache / "ContrAI")
    cli.add_argument("--weights", type=Path, default=cache / "coat.pth")
    cli.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    cli.add_argument("--threads", type=int, default=6)
    cli.add_argument("--batch", type=int, default=2)
    cli.add_argument("--target", type=int, default=100000)
    cli.add_argument(
        "--limit", type=int, help="Maximum new windows attempted on this invocation"
    )
    cli.add_argument("--cached-only", action="store_true")
    cli.add_argument("--relink", action="store_true")
    cli.add_argument("--compact", action="store_true")
    cli.add_argument("--output", type=Path, default=cache / "tracking_report")
    opts = cli.parse_args()
    if opts.device == "cuda" and not torch.cuda.is_available():
        cli.error("CUDA unavailable. Use CPU or install a compatible PyTorch build.")
    if opts.batch < 1 or opts.threads < 1 or opts.target < 1:
        cli.error("Positive batch size, threads and target required")
    torch.set_num_threads(opts.threads)
    opts.output.mkdir(parents=True, exist_ok=True)
    plan = selected(opts)
    rows = []
    errors = []
    model = [None]
    started = 0
    for day in plan:
        if not (cache / day / "screened.csv").exists() or opts.relink:
            if opts.limit is not None and started >= opts.limit:
                continue
            started += 1
        try:
            rows.append(run(day, opts, model))
        except Exception as exc:  # noqa: BLE001 - isolate failed archive dates and report each error
            traceback.print_exc()
            errors.append({"date": day, "error": str(exc)})
        total = sum(r["screened"] for r in rows)
        state = {
            "windows": rows,
            "errors": errors,
            "screened_candidates": total,
            "target": opts.target,
            "remaining": max(0, opts.target - total),
        }
        tmp = opts.output / "progress.tmp"
        tmp.write_text(json.dumps(state, indent=2))
        tmp.replace(opts.output / "progress.json")
        print(
            f"{day} | {len(rows)} complete | {total}/{opts.target} screened candidates",
            flush=True,
        )
        if total >= opts.target:
            break
    if rows:
        report([r["date"] for r in rows], opts.output)
    if errors:
        sys.exit("At least one window failed. See progress.json. Rerun to retry.")


if __name__ == "__main__":
    main()
