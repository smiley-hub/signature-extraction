"""Extract ordered Ti/X/Y samples from MEDDRAW text files or ZIP archives.

Flow: main() -> extract() -> read_coordinates() -> save results as JSON.
Each recording gets its own list of {"Ti": time, "X": x, "Y": y} samples.
Original row order and timestamp values are preserved without unit conversion.
Images are not needed: the coordinates come from the recorded text data.
"""

# These modules come with Python; no extra packages need to be installed.
# argparse reads command-line options; io converts ZIP bytes into readable text;
# json saves the results; Path handles file paths; zipfile reads ZIP archives.
import argparse
import io
import json
from pathlib import Path
import zipfile


def read_coordinates(stream, source):
    """Read one open text file and return its list of named Ti/X/Y samples.

    stream: the open file, which we read one line at a time.
    source: the filename/path used to identify errors.
    None means this file has no coordinate table (for example, subject info).
    Invalid recording data raises an error instead of silently losing points.
    """
    # Remember the table headings, collect points, and track whether we have
    # reached #Data:. Everything before that marker is descriptive information.
    columns = None
    points = []
    in_data = False
    # Start line numbering at 1 so errors point to the line in the original file.
    for line_number, line in enumerate(stream, 1):
        # Remove surrounding whitespace and ignore empty lines.
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            # Example header: #Ti X Y NP TP ...
            # split() handles both spaces and tabs between column names.
            fields = line.lstrip("#").split()
            if "X" in fields and "Y" in fields:
                columns = fields
            if line.lower() == "#data:":
                # We need the headings before we can identify the X/Y columns.
                if columns is None:
                    raise ValueError(f"{source}:{line_number}: missing X/Y column header")
                if "Ti" not in columns:
                    raise ValueError(f"{source}:{line_number}: missing Ti timestamp column")
                in_data = True
            # Header/comment lines themselves never become coordinate points.
            continue
        if not in_data:
            # Skip subject details and other text before the coordinate table.
            continue
        fields = line.split()
        # A missing or extra value could indicate damaged data, so stop and
        # report the filename and line number rather than guessing.
        if len(fields) != len(columns):
            raise ValueError(f"{source}:{line_number}: expected {len(columns)} columns, got {len(fields)}")
        try:
            # Keep time and position together, with names so their meaning is clear.
            # Example row '7 6997 25491 ...' becomes:
            # {"Ti": 7, "X": 6997, "Y": 25491}.
            # Ti is the recorded timestamp, NOT a duration. Preserve its original
            points.append({
                "Ti": int(fields[columns.index("Ti")]),
                "X": int(fields[columns.index("X")]),
                "Y": int(fields[columns.index("Y")]),
            })
        except ValueError as exc:
            raise ValueError(f"{source}:{line_number}: invalid integer Ti/X/Y value") from exc
    if not in_data:
        if columns is not None:
            raise ValueError(f"{source}: missing #Data: marker")
        # No table header or data marker: treat this as a non-recording file.
        return None
    if not points:
        raise ValueError(f"{source}: recording contains no coordinate rows")
    return points


def extract(input_path, encoding="utf-8-sig"):
    """Read a ZIP or single text file and collect separate recording results.

    input_path is a pathlib.Path. encoding describes how file bytes become
    text; utf-8-sig also handles a UTF-8 byte-order mark at the start of a file.
    """
    recordings = []
    skipped = []

    def add(stream, source):
        # This helper applies the same processing to ZIP members and single files.
        points = read_coordinates(stream, source)
        if points is None:
            skipped.append(source)
        else:
            # Keep the full ZIP path so identical filenames in different writer
            # or session folders remain distinguishable. No task filtering occurs.
            recordings.append({"source": source, "point_count": len(points), "coordinates": points})

    if zipfile.is_zipfile(input_path):
        # Read members directly: no archive paths are written to the filesystem.
        # 'with' automatically closes each archive/file after it has been read.
        with zipfile.ZipFile(input_path) as archive:
            # infolist() includes entries in all nested folders, whatever their names.
            for member in archive.infolist():
                # Only consider TXT/TST files. Ignore folders, JPEGs, PNGs, etc.
                if not member.is_dir() and Path(member.filename).suffix.lower() in {".txt", ".tst"}:
                    with archive.open(member) as raw:
                        # ZIP entries contain bytes; this wrapper reads them as text.
                        with io.TextIOWrapper(raw, encoding=encoding) as stream:
                            add(stream, member.filename)
    else:
        # Also allow an individual recording, as with the sample you supplied.
        with input_path.open(encoding=encoding) as stream:
            add(stream, input_path.name)
    if not recordings:
        raise ValueError("No MEDDRAW coordinate recordings found in the input.")
    # Return both the extracted data and a list of text files without a table.
    return {"recordings": recordings, "skipped_files": skipped}


def main():
    """Read the user's command, run extraction, and write the output file."""
    parser = argparse.ArgumentParser(description=__doc__)
    # the input argument represents the file to be processed and the type= path shows the path where you can find the file.
    parser.add_argument("input", type=Path)
    # the output argument represents where the file will be saved onces it is processed and the type= path shows the path where you can find the file.
    parser.add_argument("-o", "--output", type=Path, default=Path("coordinates.json"))
    parser.add_argument("--encoding", default="utf-8-sig", help="Text encoding (default: utf-8-sig)")

    args = parser.parse_args()
    try:
        # Finish reading and validating the input before opening the output file.
        result = extract(args.input, args.encoding)
        # Exclusive creation prevents accidentally overwriting an existing result.
        # Here 'x' is a file-opening mode, unrelated to the X coordinate.
        with args.output.open("x", encoding="utf-8") as stream:
            # JSON stores the lists and their source paths in a readable text file.
            # indent=2 adds spacing; ensure_ascii=False preserves Unicode names.
            json.dump(result, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
    except (OSError, ValueError, LookupError, zipfile.BadZipFile) as exc:
        # Show a concise error and exit with a failure status if processing fails.
        parser.exit(1, f"Error: {exc}\n")
    # Print a summary; the complete coordinate lists are in the JSON output.
    count = sum(recording["point_count"] for recording in result["recordings"])
    print(f"Extracted {count} points from {len(result['recordings'])} recording(s) to {args.output}")
    print(f"Skipped {len(result['skipped_files'])} metadata-only text file(s).")


if __name__ == "__main__":
    main()
