"""Check if a head lengthens while turning, walking or singing.

Distances use the *same* surface vertices at every frame in actor space.
Reading the two landmarks in 3D avoids confusing foreshortening with
stretch. The range includes jaw motion and expression. A low range on its
own cannot tell you whether an individual portrait looks convincing.

Run after deformcheck.py. Requires only the Python standard library.
"""
import argparse
import json
import math
from pathlib import Path

LABELS = ("crown_to_chin", "cheek_width", "nose_to_back", "outer_eye_distance", "height_over_width")
ROOT = Path(__file__).resolve().parents[1] / "work"


def span(values, index):
    lo, med, hi = (values[key][index] for key in ("minimum", "median", "maximum"))
    if not (0 < lo <= med <= hi and math.isfinite(hi)):
        raise ValueError((values["who"], index, lo, med, hi))
    return (hi - lo) * 100.0 / med


def summarize(rows):
    out = {"people": len(rows), "poses": sum(r["sample_count"] for r in rows)}
    for n, label in enumerate(LABELS):
        ordered = sorted(rows, key=lambda row: span(row, n))
        highest = ordered[-1]
        p95 = ordered[math.ceil(len(ordered) * .95) - 1]
        stats = dict(p95_percent=round(span(p95, n), 5),
                     peak_percent=round(span(highest, n), 5),
                     peak_actor=highest["who"],
                     peak_low=highest["minimum"][n],
                     peak_high=highest["maximum"][n],
                     peak_median=highest["median"][n])
        out[label] = stats
    return out


def report(record):
    rows = record["actors"]
    assert sum(r["sample_count"] for r in rows) == record["frame_pose_tests"]
    assert len(rows) == len({r["who"] for r in rows}) == record["persons"]
    visitors = [r for r in rows if r["who"].startswith("Fan ")]
    performers = [r for r in rows if r["who"].startswith("Live ")]
    assert len(rows) == len(visitors) + len(performers)
    return {
        "method": "For each person, compare the span of each 3D dimension to that person's median over one cycle, including the closing sample. Take the maximum and 95th percentile across people. Height over width uses the two distances measured at the same time.",
        "units": "Dimensions in metres except the dimensionless ratio. Ranges are percentages of each person's own median, calculated from cycle records rounded to six decimals. The peak actor is the one with the largest relative range, for each measurement.",
        "limits": "Whole frames. Jaw movement and other expressions can change height. The test measures motion, not the aesthetic proportions of the rest shape or changes from the lens and viewing angle.",
        "visitors_and_staff": summarize(visitors),
        "musicians": summarize(performers),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=ROOT / "cycles.json")
    parser.add_argument("--out", type=Path, default=ROOT / "face-motion.json")
    args = parser.parse_args()
    if args.input.resolve() == args.out.resolve():
        parser.error("Input and output must be different.")
    info = report(json.loads(args.input.read_text(encoding="utf-8-sig")))
    args.out.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for group in ("visitors_and_staff", "musicians"):
        s = info[group]
        print(group, s["people"], s["poses"], "poses")
        for k in ("crown_to_chin", "height_over_width"):
            print(k, s[k]["peak_actor"], s[k]["peak_percent"], "%")
