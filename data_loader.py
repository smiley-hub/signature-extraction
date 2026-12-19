
import pandas as pd

from pathlib import Path

def get_signature_files(folder_path):
    excluded_files = {
        "EA_HW1.tst",
        "EA_HW2.tst",
        "EA_HW3.tst",
        "EA_HW19.tst",
        "EA_HW35.tst",
        "EA_HW51.tst"
    }

    files = sorted(
        (
            file for file in Path(folder_path).glob("*.tst")
            if file.name not in excluded_files
        ),
        key=lambda file: int(file.stem.replace("EA_HW", ""))
    )

    return files


def load_signature(file_path):
    """Load signature measurements into a pandas DataFrame."""

    with open(file_path, "r", encoding="utf-8-sig") as file:
        lines = file.readlines()

    data_index = None
    header_index = None

    for i, line in enumerate(lines):
        line = line.strip()

        if line.startswith("#Ti"):
            header_index = i

        if line == "#Data:":
            data_index = i
            break

    if header_index is None or data_index is None:
        raise ValueError("Could not locate signature data headers.")

    columns = lines[header_index].strip().lstrip("#").split()

    df = pd.read_csv(
        file_path,
        sep=r"\s+",
        skiprows=data_index + 1,
        names=columns,
        header=None,
        encoding="utf-8-sig"
    )

    return df


def get_coordinate_bounds(df):
    """Calculate the minimum and maximum X and Y coordinates."""

    return {
        "min_x": df["X"].min(),
        "max_x": df["X"].max(),
        "min_y": df["Y"].min(),
        "max_y": df["Y"].max()
    }











