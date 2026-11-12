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

`Ti` is the original timestamp, not a duration. Its units are preserved without
assuming milliseconds or seconds. Each timestamp stays with its X/Y point.
This replaces the previous `[x, y]` output format; older JSON files are unchanged.
Metadata-only text files are listed under `skipped_files`; images are ignored.
All points are retained, including duplicates and zero-pressure samples.
Coordinates remain in original tablet units, without scaling or filtering.

The reader locates the named Ti/X/Y columns and reads rows after `#Data:`.
Recordings without a Ti column produce an error rather than inventing times.
Malformed recording rows produce an error with the source and line number.
Existing output files are never overwritten: choose a new output filename.
For non-UTF-8 files, supply their encoding, for example `--encoding cp1252`.
