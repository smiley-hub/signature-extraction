"""Run STA on handwriting TXT, ZIP, or extracted Ti/X/Y JSON recordings."""

import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from extract_coordinates import extract
import sta_core as sta


def load_recordings(paths, encoding):
    """Combine inputs while retaining the filename of each separate recording."""
    recordings = []
    for path in paths:
        if path.suffix.lower() == ".json":
            with path.open(encoding="utf-8-sig") as stream:
                data = json.load(stream)
        else:
            data = extract(path, encoding)
        if not isinstance(data, dict) or not isinstance(data.get("recordings"), list):
            raise ValueError(f"{path}: expected JSON with a recordings list")
        for recording in data["recordings"]:
            if not isinstance(recording, dict):
                raise ValueError(f"{path}: invalid recording")
            recordings.append({**recording, "input": str(path)})
    return recordings


def prepare(recordings, rows=4, cols=4, bounds=None):
    """Turn each point into [area name, duration in milliseconds].

    All recordings use the SAME grid. We do not resize each writer's work.
    An interval is assigned to its starting point; the last point gets 0 ms.
    """
    if not recordings:
        raise ValueError("No recordings supplied")
    if not (1 <= rows <= 26 and 1 <= cols <= 26):
        raise ValueError("Grid rows and columns must each be between 1 and 26")
    all_points = []
    for recording in recordings:
        points = recording.get("coordinates")
        source = recording.get("source", "unknown recording")
        if not isinstance(points, list) or len(points) < 2:
            raise ValueError(f"{source}: need at least two timestamped samples")
        for point in points:
            if not isinstance(point, dict) or any(
                type(point.get(key)) is not int for key in ("Ti", "X", "Y")
            ):
                raise ValueError(f"{source}: need integer Ti/X/Y objects; re-extract old X/Y-only JSON")
        if any(b["Ti"] < a["Ti"] for a, b in zip(points, points[1:])):
            raise ValueError(f"{source}: timestamps go backwards")
        if points[-1]["Ti"] <= points[0]["Ti"]:
            raise ValueError(f"{source}: recording must have positive elapsed time")
        all_points.extend(points)

    automatic = bounds is None
    if automatic:
        bounds = [min(p["X"] for p in all_points), min(p["Y"] for p in all_points),
                  max(p["X"] for p in all_points), max(p["Y"] for p in all_points)]
        # A perfectly vertical/horizontal recording still needs a nonzero grid span.
        if bounds[0] == bounds[2]:
            bounds[2] += 1
        if bounds[1] == bounds[3]:
            bounds[3] += 1
    xmin, ymin, xmax, ymax = bounds
    if not all(math.isfinite(v) for v in bounds) or xmin >= xmax or ymin >= ymax:
        raise ValueError("Bounds must be finite XMIN YMIN XMAX YMAX with positive spans")
    width, height = (xmax - xmin) / cols, (ymax - ymin) / rows
    areas = []
    for row in range(rows):
        for col in range(cols):
            areas.append({"label": f"R{row+1}C{col+1}",
                          "center": [xmin + (col + .5) * width, ymin + (row + .5) * height]})
    sequences, summaries = {}, []
    for index, recording in enumerate(recordings, 1):
        points = recording["coordinates"]
        sequence = []
        for i, point in enumerate(points):
            x, y = point["X"], point["Y"]
            if not (xmin <= x <= xmax and ymin <= y <= ymax):
                raise ValueError(f"{recording.get('source')}: point outside supplied bounds")
            # Include the maximum boundary in the last cell, without losing points.
            col = min(cols - 1, int((x - xmin) / width))
            row = min(rows - 1, int((y - ymin) / height))
            duration = points[i+1]["Ti"] - point["Ti"] if i+1 < len(points) else 0
            sequence.append([f"R{row+1}C{col+1}", duration])
        key = f"recording_{index}"
        sequences[key] = sequence
        summaries.append({"id": key, "input": recording.get("input"),
                          "source": recording.get("source"), "point_count": len(points),
                          "elapsed_ms": points[-1]["Ti"] - points[0]["Ti"]})
    grid = {"rows": rows, "columns": cols, "bounds": list(bounds),
            "bounds_mode": "joint_data_bounds" if automatic else "explicit", "areas": areas}
    return sequences, grid, summaries


def run_sta(sequences, labels):
    """Run the fork's first and second passes on prepared sample sequences."""
    numbered = {key: sta.getNumberedSequence(value, labels) for key, value in sequences.items()}
    try:
        threshold = sta.calculateImportanceThreshold(numbered)
    except ValueError:
        return {"status": "no_shared_instances", "path": [], "ranked_instances": []}
    important = sta.updateAoIsFlag(sta.getNumberDurationOfAoIs(numbered), threshold)
    filtered = sta.removeInsignificantAoIs(numbered, important)
    areas = sta.getExistingAoIList(filtered)
    aggregated = sta.calculateNumberDurationOfFixationsAndNSV(filtered)
    totals = sta.calculateTotalNumberDurationofFixationsandNSV(areas, aggregated)
    ranked = sta.getValueableAoIs(totals)
    ranked.sort(key=lambda item: (item[4], item[3], item[2]))
    ranked.reverse()
    path = []
    for item in ranked:
        if not path or path[-1] != item[0]:
            path.append(item[0])
    return {"status": "ok", "path": path, "importance_threshold": {
                "sample_count": threshold[0], "duration_ms": threshold[1]},
            "ranked_instances": [dict(zip(
                ["area", "visit_rank", "sample_count", "duration_ms", "position_score", "shared"], item
            )) for item in ranked]}


def draw_svg(result, recordings, y_down=False):
    """Make a standalone diagram with original trajectories and the STA route."""
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="1100", height="800",
                      viewBox="0 0 1100 800")
    def element(tag, **attributes):
        return ET.SubElement(root, tag, {k.replace("_", "-"): str(v) for k, v in attributes.items()})
    def text(x, y, value, size=16, color="#233044"):
        element("text", x=x, y=y, font_size=size, fill=color, font_family="sans-serif").text = value
    element("rect", width=1100, height=800, fill="white")
    mode = "Single-recording demonstration" if len(recordings) == 1 else "STA across selected recordings"
    text(45, 35, mode, 24)
    text(45, 62, "Grey: recorded movement (including hover). Orange arrows: STA order between area centres.")
    text(45, 86, "Area-level summary, not reconstructed handwriting. Numbered steps show route order.")
    grid = result["grid"]
    xmin, ymin, xmax, ymax = grid["bounds"]
    scale = min(990 / (xmax-xmin), 570 / (ymax-ymin))
    left, top = 55, 125
    width, height = (xmax-xmin)*scale, (ymax-ymin)*scale
    def project(x, y):
        return left+(x-xmin)*scale, top+((y-ymin) if y_down else (ymax-y))*scale
    for recording in recordings:
        points = " ".join(f"{x:.2f},{y:.2f}" for x, y in
                          (project(p["X"], p["Y"]) for p in recording["coordinates"]))
        element("polyline", points=points, fill="none", stroke="#64748b", stroke_width=.7, opacity=.3)
    for c in range(grid["columns"]+1):
        x = left + width*c/grid["columns"]
        element("line", x1=x, x2=x, y1=top, y2=top+height, stroke="#cbd5e1")
    for r in range(grid["rows"]+1):
        y = top + height*r/grid["rows"]
        element("line", x1=left, x2=left+width, y1=y, y2=y, stroke="#cbd5e1")
    centers = {a["label"]: project(*a["center"]) for a in grid["areas"]}
    for name, (x, y) in centers.items():
        text(x-width/grid["columns"]/2+5, y-height/grid["rows"]/2+18, name, 12)
    defs = ET.SubElement(root, "defs")
    marker = ET.SubElement(defs, "marker", id="arrow", viewBox="0 0 10 10", refX="9", refY="5",
                           markerWidth="7", markerHeight="7", orient="auto-start-reverse")
    ET.SubElement(marker, "path", d="M 0 0 L 10 5 L 0 10 z", fill="#c2410c")
    path = result["path"]
    for a, b in zip(path, path[1:]):
        x1, y1 = centers[a]
        x2, y2 = centers[b]
        element("line", x1=x1, y1=y1, x2=x2, y2=y2, stroke="#c2410c", stroke_width=2,
                marker_end="url(#arrow)", opacity=.8)
    for name, (x, y) in centers.items():
        steps = [str(i+1) for i, label in enumerate(path) if label == name]
        if steps:
            element("circle", cx=x, cy=y, r=5, fill="#c2410c")
            # Show a few visit numbers without letting long labels cover the page.
            caption = ",".join(steps[:4]) + (f" (+{len(steps)-4})" if len(steps) > 4 else "")
            text(x+8, y-8, caption, 13, "#9a3412")
    text(45, 735, f"Grid: {grid['rows']} rows x {grid['columns']} columns; Y increases {'downward' if y_down else 'upward'}.")
    text(45, 761, "No shared area instances: no trend produced." if not path else
         "Full ordered path, grid bounds, sources and scores are saved in trend.json.")
    return ET.tostring(root, encoding="unicode")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path, nargs="+", help="One or more TXT, ZIP or Ti/X/Y JSON files")
    parser.add_argument("--rows", type=int, default=4)
    parser.add_argument("--cols", type=int, default=4)
    parser.add_argument("--bounds", type=float, nargs=4, metavar=("XMIN", "YMIN", "XMAX", "YMAX"))
    parser.add_argument("--output-dir", type=Path, default=Path("results/sta_demo"))
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--y-down", action="store_true", help="Draw increasing Y downward; does not change STA")
    args = parser.parse_args()
    try:
        if args.output_dir.exists():
            raise ValueError("Output directory already exists; choose a new --output-dir")
        recordings = load_recordings(args.inputs, args.encoding)
        sequences, grid, summaries = prepare(recordings, args.rows, args.cols, args.bounds)
        result = run_sta(sequences, [a["label"] for a in grid["areas"]])
        result.update({"algorithm": "STA basic (Python 3 port)",
                       "source_repository": "https://github.com/smiley-hub/STA",
                       "source_commit": "8c3939e4acbcc524babdaadb08a0f20378470d47",
                       "mode": "single_recording_demo" if len(recordings) == 1 else "multiple_recordings",
                       "time_unit": "milliseconds", "duration_rule": "next Ti minus current Ti; final sample 0",
                       "samples": "all, including hover", "grid": grid, "recordings": summaries,
                       "plot_y_direction": "down" if args.y_down else "up"})
        picture = draw_svg(result, recordings, args.y_down)
        args.output_dir.mkdir(parents=True)
        (args.output_dir / "trend.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        (args.output_dir / "path.svg").write_text(picture, encoding="utf-8")
    except (OSError, ValueError, LookupError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"Error: {exc}\n")
    print(f"Mode: {result['mode']} | Recordings: {len(recordings)} | Status: {result['status']}")
    print("STA area path: " + (" -> ".join(result["path"]) or "No shared path"))
    print(f"Open {args.output_dir / 'path.svg'} to view the diagram.")


if __name__ == "__main__":
    main()
