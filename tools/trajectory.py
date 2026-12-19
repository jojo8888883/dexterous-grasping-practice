"""Compare path shapes without assuming a policy step equals one robot sample."""

import argparse
import csv
from bisect import bisect_left
from dataclasses import dataclass
from math import ceil, cos, isfinite, pi, radians, sin
from pathlib import Path


def ur5_xyz(joints_deg):
    """UR5 link 6 origin in the base frame, metres. No external tool offset."""
    if len(joints_deg) != 6 or not all(map(isfinite, joints_deg)):
        raise ValueError("expected six finite joint angles in degrees")
    # Classic DH convention Rz Tz Tx Rx, using the project's original UR5 geometry.
    links = ((0, .089159, pi/2), (-.425, 0, 0), (-.39225, 0, 0),
             (0, .10915, pi/2), (0, .09465, -pi/2), (0, .0823, 0))
    # Transform the link origin back through the chain.
    x, y, z = 0., 0., 0.
    for theta, (a, d, alpha) in reversed(list(zip(joints_deg, links))):
        x += a
        y, z = cos(alpha)*y - sin(alpha)*z, sin(alpha)*y + cos(alpha)*z + d
        q = radians(theta)
        x, y = cos(q)*x - sin(q)*y, sin(q)*x + cos(q)*y
    return x, y, z


def read_columns(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        if not rows.fieldnames or not set(columns).issubset(rows.fieldnames):
            raise ValueError(f"missing required columns in {path.name}")
        values = [tuple(float(row[k]) for k in columns) for row in rows]
    if not values or any(not all(map(isfinite, row)) for row in values):
        raise ValueError(f"empty or non-finite data in {path.name}")
    return values


def split_windows(times, triggers):
    """[trigger, next trigger) by timestamp. Refuse empty and out-of-log windows."""
    for seq in (times, triggers):
        if not seq or not all(map(isfinite, seq)) or any(a >= b for a, b in zip(seq, seq[1:])):
            raise ValueError("time series must be finite and strictly increasing")
    if triggers[0] < times[0] or triggers[-1] > times[-1]:
        raise ValueError("action timestamp outside recording")
    boundaries = [bisect_left(times, t) for t in triggers] + [len(times)]
    if len(set(boundaries)) != len(boundaries):
        raise ValueError("no measured sample between two action files")
    return list(zip(boundaries, boundaries[1:]))


@dataclass
class Segment:
    delay_ms: float
    predicted: list
    measured: list


def load_run(folder):
    tcp = read_columns(folder / "tcp.csv", ["time", "feature_0", "feature_1", "feature_2"])
    files = []
    for path in (folder / "actions").glob("*.csv"):
        index, stamp = map(int, path.stem.split("_"))
        files.append((index, stamp, path))
    files.sort()
    if len(set(row[0] for row in files)) != len(files):
        raise ValueError("duplicate action index")
    windows = split_windows([row[0] for row in tcp], [entry[1] for entry in files])
    segments = []
    for (_, trigger, path), (lo, hi) in zip(files, windows):
        joints = read_columns(path, [f"action_{i}" for i in range(6)])
        segments.append(Segment(tcp[lo][0] - trigger, [ur5_xyz(q) for q in joints],
                                [row[1:] for row in tcp[lo:hi]]))
    return segments


def relative_xy(points):
    """Remove each path's own starting position and express displacement in mm."""
    x0, y0, _ = points[0]
    return [((x-x0)*1000, (y-y0)*1000) for x, y, _ in points]


def draw_svg(segments, path):
    """Same scale across panels. All axes and coordinates are relative."""
    pairs = [(relative_xy(s.predicted), relative_xy(s.measured)) for s in segments]
    flat = [p for pair in pairs for line in pair for p in line]
    x, y = zip(*flat)
    span = max(100, 100*ceil(max(max(x)-min(x), max(y)-min(y))/100))
    cx, cy = (min(x)+max(x))/2, (min(y)+max(y))/2
    scale = 265/span
    cols = min(len(segments), 2)
    width, height = 456*cols, 92+409*ceil(len(segments)/cols)
    blue, orange = "#235fa7", "#b44819"
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
             '<title>UR5 path shapes in XY, relative to each path start, in millimetres</title>',
             '<rect width="100%" height="100%" fill="#f1f5f8"/>',
             '<g font-family="sans-serif" font-size="14" fill="#263b50">',
             '<text x="24" y="30" font-size="18" font-weight="600">UR5 · XY displacement from each start</text>',
             f'<path d="M25 58h30" stroke="{blue}" stroke-width="3"/>',
             '<text x="65" y="63">Predicted FK</text>',
             f'<path d="M185 58h30" stroke="{orange}" stroke-width="3" stroke-dasharray="7 3"/>',
             '<text x="227" y="63">Measured TCP</text>']
    for i, ((pred, measured), segment) in enumerate(zip(pairs, segments)):
        def coord(p):
            return f"{229+(p[0]-cx)*scale:.2f},{201-(p[1]-cy)*scale:.2f}"

        zx, zy = 229-cx*scale, 201+cy*scale
        lines.extend([f'<g transform="translate({456*(i%cols)+13} {82+409*(i//cols)})">',
                      '<rect width="430" height="395" rx="10" fill="white"/>',
                      f'<text x="19" y="30" font-size="16" font-weight="bold">Window {i+1:02} </text>',
                      f'<text x="411" y="30" text-anchor="end">first sample +{segment.delay_ms:g} ms</text>',
                      f'<path d="M64 {zy:.2f}H391 M{zx:.2f} 51V352" stroke="#a1afbf" fill="none"/>',
                      f'<text x="388" y="{zy-8:.2f}">+X</text>',
                      f'<text x="{zx+5:.2f}" y="60">+Y</text>'])
        for points, color, dash in [(pred, blue, "none"), (measured, orange, "7 4")]:
            coords = " ".join(map(coord, points))
            lines.append(f'<polyline points="{coords}" stroke-width="3" stroke="{color}" '
                         f'stroke-dasharray="{dash}" stroke-linejoin="round" fill="none"/>')
            a, b = coord(points[-1]).split(",")
            lines.append(f'<circle cx="{a}" cy="{b}" r="4.5" fill="{color}"/>')
        lines.extend([f'<circle cx="{zx:.2f}" cy="{zy:.2f}" r="4.5" fill="white" stroke="#263b50" stroke-width="2"/>',
                      f'<path d="M18 373h{scale*50:.2f}" stroke="#263b50" stroke-width="2"/>',
                      f'<text x="{24+scale*50:.2f}" y="378">50 mm</text>',
                      f'<text x="411" y="378" text-anchor="end">{len(pred)} steps · {len(measured)} samples</text>',
                      '</g>'])
    path.write_text("\n".join(lines + ["</g>", "</svg>", ""]), encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path, help="contains tcp.csv and actions/<index>_<ms>.csv")
    cli.add_argument("--svg", type=Path, help="write a relative XY chart")
    args = cli.parse_args()
    series = load_run(args.directory)
    for n, run in enumerate(series, 1):
        print(f"Window {n}: {len(run.predicted)} steps, {len(run.measured)} samples, "
              f"first sample +{run.delay_ms:g} ms")
    if args.svg:
        draw_svg(series, args.svg)
