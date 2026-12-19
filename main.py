
from data_loader import load_signature, get_coordinate_bounds, get_signature_files
from signature_grid import (
    create_grid,
    dataframe_to_coordinates,
    assign_coordinates_to_grid,
    create_sequence_from_assigned_regions
)
from sta_core import run_sta


from data_loader import get_signature_files


from data_loader import get_signature_files, load_signature

from visualization_all_points import plot_signature_with_grid



def main():
    data_folder = r"C:\Users\Admin\Documents\CNG 491\Database\Database\E001\EA_HW-06-01-2017-12-55-08"

    # Find all valid signature files
    files = get_signature_files(data_folder)

    print("Signature files found:", len(files))

    # Store the generated sequence for each signature
    sequences = {}

    # Create the 8x8 grid
    grid = create_grid()

    # Get the names of all 64 grid regions
    area_names = [region for row in grid for region in row]

    # Process each signature
    for file_path in files:

        # Load signature measurements
        df = load_signature(file_path)

        # Convert DataFrame into coordinate dictionaries
        coordinates = dataframe_to_coordinates(df)

        # Get the signature's coordinate boundaries
        bounds = get_coordinate_bounds(df)

        # Assign each coordinate to a grid region
        assigned_regions = assign_coordinates_to_grid(
            grid,
            coordinates,
            bounds["min_x"],
            bounds["max_x"],
            bounds["min_y"],
            bounds["max_y"]
        )

        # Generate the region-duration sequence
        sequence = create_sequence_from_assigned_regions(
            assigned_regions,
            coordinates
        )

        # Store sequence using the signature filename
        sequences[file_path.stem] = sequence

    

    print("\nSequences generated:", len(sequences))

    # Inspect only the first four generated sequences
    for name, sequence in list(sequences.items())[:4]:
        print(f"\n{name}")
        print(sequence)

    # Run STA using all generated sequences
    trending_path = run_sta(sequences, area_names)

    print("\nTrending path:")
    print(trending_path)

    # Plots the 6th signature from data
    df = load_signature(files[12])

    plot_signature_with_grid(df, grid)
    


if __name__ == "__main__":
    main()








# def main():
#     """ Illustration of how one sequence if we don't want all the signatures"""
#     file_path = r"C:\Users\Admin\Documents\CNG 491\Database\Database\E001\EA_HW-06-01-2017-12-55-08\EA_HW7.tst"

#     # 1. Load signature data
#     df = load_signature(file_path)

#     print("Signature loaded:", len(df), "records")

#     # 2. Get coordinate boundaries
#     bounds = get_coordinate_bounds(df)

#     print("Coordinate boundaries:", bounds)

#     # 3. Convert DataFrame to coordinates
#     coordinates = dataframe_to_coordinates(df)

#     # 4. Create grid
#     grid = create_grid()

#     # 5. Assign coordinates to grid
#     assigned_regions = assign_coordinates_to_grid(
#         grid,
#         coordinates,
#         bounds["min_x"],
#         bounds["max_x"],
#         bounds["min_y"],
#         bounds["max_y"]
#     )

#     # 6. Generate region-duration sequence
#     sequence = create_sequence_from_assigned_regions(
#         assigned_regions,
#         coordinates
#     )

#     print("\nGenerated sequence:")
#     print(sequence)

#     # 7. Feed sequence to STA
#     sequences = {"EA_HW6": sequence}

#     area_names = [region for row in grid for region in row]

#     trending_path = run_sta(sequences, area_names)

#     print("\nTrending path:")
#     print(" -> ".join(trending_path))


# if __name__ == "__main__":
#     main()
