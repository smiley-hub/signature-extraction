# Handwriting coordinate extraction

Extract timestamps and X/Y points from MEDDRAW recordings in a ZIP, including nested folders,
or from an individual TXT/TST file. Uses Python's standard library; no packages
are required.

```powershell
.\.venv\Scripts\python.exe extract_coordinates.py "dataset.zip" -o "coordinates.json"
```

JSON output contains a `recordings` list. Each recording has its original
`source` path, `point_count`, and `coordinates` as ordered objects:

```json
{"Ti": 7, "X": 6997, "Y": 25491}
```

`Ti` is the original timestamp in milliseconds (confirmed for this dataset),
not a duration. Each timestamp stays with its X/Y point.
This replaces the previous `[x, y]` output format; older JSON files are unchanged.
Metadata-only text files are listed under `skipped_files`; images are ignored.
All points are retained, including duplicates and zero-pressure samples.
Coordinates remain in original tablet units, without scaling or filtering.

The reader locates the named Ti/X/Y columns and reads rows after `#Data:`.
Recordings without a Ti column produce an error rather than inventing times.
Malformed recording rows produce an error with the source and line number.
Existing output files are never overwritten: choose a new output filename.
For non-UTF-8 files, supply their encoding, for example `--encoding cp1252`.

## Run STA and view the path

The integration uses the basic two-pass algorithm from your
[STA fork](https://github.com/smiley-hub/STA), ported to Python 3.
No additional Python packages are needed.

Run this in the project terminal using the extracted timestamped file:

```powershell
.\.venv\Scripts\python.exe handwriting_sta.py handwriting_coordinates_with_time.json
```

Open `results/sta_demo/path.svg` in a browser to see the grid, recorded movement
and orange arrows joining cell centres in STA order. `trend.json` records the
full ordered path, scores, input files and exact grid settings. SVG visit labels
show the first four step numbers and a count of additional visits when needed.
The default view has Y increasing upward; use `--y-down` if your tablet data
needs the opposite orientation. This changes the diagram only.

The demo above has already been generated. To run it again, choose a new folder:

```powershell
.\.venv\Scripts\python.exe handwriting_sta.py handwriting_coordinates_with_time.json --output-dir results/my_run
```

You can also supply original TXT files or a ZIP directly. For a comparison:

```powershell
.\.venv\Scripts\python.exe handwriting_sta.py first.txt second.txt third.txt --output-dir results/comparison
.\.venv\Scripts\python.exe handwriting_sta.py dataset.zip --output-dir results/zip_comparison
```

Every recording in the supplied inputs is included: select comparable samples
of the same task. The script does not distinguish HW/SIG or conditions for you.
All recordings share a 4-by-4 grid based on their joint coordinate bounds.
Use `--rows 3 --cols 5` to experiment with a different grid. To reuse fixed
boundaries across experiments, pass `--bounds XMIN YMIN XMAX YMAX` using the
values recorded in a previous `trend.json`. Out-of-bounds points cause an error.

Time to the next sample estimates each point's duration in its current cell;
the last point gets zero duration. Original samples, including hover points,
are retained. No alignment, smoothing or normalization is applied. Grid choice
and sampling rate affect the results. One recording is a demonstration only;
a shared trend needs multiple comparable recordings. A path between cell centres
is an area-level summary, not reconstructed handwriting or prediction.
If no area instance is shared, the output explicitly reports no shared path.

See [STA_PROVENANCE.md](STA_PROVENANCE.md) for the pinned source revision and
adaptation details. To run the integration checks:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
