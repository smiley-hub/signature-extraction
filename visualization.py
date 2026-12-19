
import matplotlib.pyplot as plt
import numpy as np

from data_loader import get_signature_files, load_signature
from signature_grid import create_grid


def plot_signature_with_grid(df, grid):
    """
    Plot all coordinate measurements with an 8x8 grid.
    Pen-up and pen-down measurements are both included.
    """

    xmin = df["X"].min()
    xmax = df["X"].max()
    ymin = df["Y"].min()
    ymax = df["Y"].max()

    fig, ax = plt.subplots(figsize=(12, 8))

    # Plot every coordinate, regardless of pen state
    ax.plot(df["X"], df["Y"], color="black", linewidth=1.2)

    # Create grid boundaries
    x_lines = np.linspace(xmin, xmax, 9)
    y_lines = np.linspace(ymin, ymax, 9)

    for x in x_lines:
        ax.axvline(x, color="blue", linewidth=0.8)

    for y in y_lines:
        ax.axhline(y, color="blue", linewidth=0.8)

    # Add region labels
    for row in range(8):
        for col in range(8):
            x_center = (x_lines[col] + x_lines[col + 1]) / 2
            y_center = (y_lines[row] + y_lines[row + 1]) / 2

            ax.text(
                x_center, y_center, grid[row][col],
                color="red", fontsize=10,
                ha="center", va="center"
            )

    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymax, ymin)
    ax.set_aspect("equal", adjustable="box")
    ax.margins(0)

    ax.set_title("Signature with 8x8 Grid - All Measurements")
    ax.set_xlabel("X")
    ax.set_ylabel("Y")

    plt.show()


if __name__ == "__main__":

    # visualization for the first signature

    data_folder = r"C:\Users\Admin\Documents\CNG 491\Database\Database\E001\EA_HW-06-01-2017-12-55-08"

    files = get_signature_files(data_folder)

    df = load_signature(files[0])
    grid = create_grid()

    plot_signature_with_grid(df, grid)
