from sta_core import run_sta


def read_coordinates(file_path):
    """Read every data column, keeping time/x/y names for the grid functions."""
    coordinates = []
    data_started = False
    column_names = []

    with open(file_path, "r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            line = line.strip()

            if line.startswith("#Ti\t") or line.startswith("#Ti "):
                column_names = line[1:].split()
                if column_names[:3] != ["Ti", "X", "Y"]:
                    raise ValueError("Expected Ti, X, Y as the first three columns.")
                column_names[0] = "time"
                column_names[1] = "x"
                column_names[2] = "y"
                continue

            if line == "#Data:":
                if not column_names:
                    raise ValueError("Missing data column header before #Data:.")
                data_started = True
                continue

            if not data_started or not line or line.startswith("#"):
                continue

            values = line.split()
            if len(values) != len(column_names):
                raise ValueError(f"Line {line_number}: expected {len(column_names)} values.")
#we take the coordinates and store them into a dictionary  and then i later pass them to a list 
            coordinate = {}
            try:
                for column_index in range(len(column_names)):
                    name = column_names[column_index]
                    coordinate[name] = int(values[column_index])
            except ValueError as error:
                raise ValueError(
                    f"Line {line_number}: data values must be integers."
                ) from error

            coordinates.append(coordinate)

    if not data_started:
        raise ValueError("The file does not contain a #Data: section.")
    if not coordinates:
        raise ValueError("The file does not contain any coordinate records.")

    return coordinates


def read_grid_boundaries(file_path):
    """Use the tablet origin and extent metadata as the grid boundaries."""
    metadata = {}
    with open(file_path, "r", encoding="utf-8-sig") as file:
        for line in file:
            line = line.strip()
            if line == "#Data:":
                break
            if line.startswith("#") and ":" in line:
                name, value = line[1:].split(":", 1)
                if name in ["X_Origin", "Y_Origin", "X_Extent", "Y_Extent"]:
                    metadata[name] = int(value.strip())

    for name in ["X_Origin", "Y_Origin", "X_Extent", "Y_Extent"]:
        if name not in metadata:
            raise ValueError(f"Missing tablet boundary: {name}")

    xmin = metadata["X_Origin"]
    ymin = metadata["Y_Origin"]
    xmax = xmin + metadata["X_Extent"]
    ymax = ymin + metadata["Y_Extent"]
    return xmin, xmax, ymin, ymax


def create_grid():
    labels = []
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        labels.append(letter)

    for letter in "abcdefghijklmnopqrstuvwxyz":
        labels.append(letter)

    for number in range(1, 10):
        labels.append(str(number))

    for char in "$%&":
        labels.append(char)

    grid = []
    label_index = 0
#this is simply me making an 8x8 grid with the labels i created above 
    for row_index in range(8):
        row = []
        for column_index in range(8):
            row.append(labels[label_index])
            label_index = label_index + 1
        grid.append(row)

    return grid

# coordinates is a list of dictionaries containing x, y, and time.
def assign_coordinates_to_grid(grid, coordinates, xmin, xmax, ymin, ymax):
    #i will use the assigned_regions list to store the assigned regions for each coordinate
    assigned_regions = []

    if ymin >= ymax or xmin >= xmax:
        raise ValueError("Invalid grid boundaries: ymin must be less than ymax and xmin must be less than xmax.")
    
    for coordinate in coordinates:
        x = coordinate["x"]
        y = coordinate["y"]

        if not (xmin <= x <= xmax and ymin <= y <= ymax):
            raise ValueError(f"Point ({x}, {y}) is outside the grid boundaries.")

        # I will try to map the coordinate to a given grid cell based on the provided boundary
        # Subtract the origin, divide by the full extent, then multiply by 8.
        column_index = min(7, int((x - xmin) / (xmax - xmin) *8))
        row_index = min(7, int((y - ymin) / (ymax - ymin) *8))
        region = grid[row_index][column_index] 
        assigned_regions.append(region)
        print(f"Point ({x}, {y}) -> row {row_index}, column {column_index} -> region {region}")

    return assigned_regions


def create_sequence_from_assigned_regions(assigned_regions,coordinates):

    # One signature's sequence contains [region, duration] pairs for STA.
    sequence =[]

    if len(assigned_regions) != len(coordinates):
        raise ValueError("Each coordinate must have one assigned region.")

    #get the duration of each coordinate store them in a list 
    for i in range(len(coordinates)-1):
        #first i watn to get the duration at the beginnning of the signature 
        current_time = coordinates[i]["time"]
        #then i get the next time when that point has just been passed 
        next_time = coordinates[i+1]["time"]

        #i then get the duration of the signature took 
        duration = next_time - current_time 

        if duration < 0:
            raise ValueError("Coordinates must be ordered by time.")

        #we have the region already so we just retrieve it from the assigned region list 
        region = assigned_regions[i]

        #create the sequence now 
        sequence.append([region, duration])
        print(f"Region {region}: {next_time} - {current_time} = {duration}")

    if len(coordinates) > 0:
        print("Final point omitted from the sequence: no next timestamp.")

    return sequence
def get_largest_value(coordinates):
    """Return the largest x and y values from the loaded coordinates."""
    if not coordinates:
        raise ValueError("Provide at least one coordinate.")

    max_value_x = coordinates[0]["x"]
    max_value_y = coordinates[0]["y"]
    for coordinate in coordinates:
        if coordinate["x"] > max_value_x:
            max_value_x = coordinate["x"]
        if coordinate["y"] > max_value_y:
            max_value_y = coordinate["y"]
    return max_value_x, max_value_y
        
def get_smallest_value (coordinates):
    """Return the smallest x and y values from the loaded coordinates."""
    if not coordinates:
        raise ValueError("Provide at least one coordinate.")

    min_value_x = coordinates[0]["x"]
    min_value_y = coordinates[0]["y"]
    for coordinate in coordinates:
        if coordinate["x"] < min_value_x:
            min_value_x = coordinate["x"]
        if coordinate["y"] < min_value_y:
            min_value_y = coordinate["y"]
    return min_value_x, min_value_y

if __name__ == "__main__":
    # Change this path to load another MEDDRAW file.
    file_path = r"C:\Users\Admin\Documents\CNG 491\Database\Database\E001\EA_HW-06-01-2017-12-55-08\EA_HW7.tst"
    coordinates = read_coordinates(file_path)
    max_x_value, max_y_value = get_largest_value(coordinates)
    print("Largest x value:", max_x_value)
    print("Largest y value:", max_y_value)
    min_x_value, min_y_value = get_smallest_value(coordinates)
    print("Smallest x value:", min_x_value)
    print("Smallest y value:", min_y_value)

    print("Coordinates loaded:", len(coordinates))
    print("First five coordinates:")
    for coordinate in coordinates[:5]:
        print(coordinate)

    xmin, xmax, ymin, ymax = read_grid_boundaries(file_path)
    print("Grid boundaries:", min_x_value, max_x_value, min_y_value, max_y_value)

    grid = create_grid()
    print("Grid:")
    for row in grid:
        print(" ".join(row))

    assigned_regions = assign_coordinates_to_grid(grid, coordinates, min_x_value, max_x_value, min_y_value, max_y_value)
    sequence = create_sequence_from_assigned_regions(assigned_regions, coordinates)

    # One entry per recording; more recordings can be added for STA analysis.
    sequences = {"EA_HW16": sequence}
    print("Mapped points:", len(assigned_regions))
    print("Sequence entries:", len(sequence))
    print("Region-duration pairs:", sequence)

    area_names = []
    for row in grid:
        for region in row:
            area_names.append(region)

    trending_path = run_sta(sequences, area_names)
    print("Recordings analysed:", len(sequences))
    print("Trending path:", " -> ".join(trending_path))




def dataframe_to_coordinates(df):
    """Convert signature DataFrame into the coordinate format used by the grid."""

    coordinates = []

    for _, row in df.iterrows():
        coordinates.append({
            "time": int(row["Ti"]),
            "x": int(row["X"]),
            "y": int(row["Y"])
        })

    return coordinates




   
    
