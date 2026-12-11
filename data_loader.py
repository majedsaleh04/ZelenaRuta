"""
data_loader.py - reads the CSV files from the "data" folder.

We use Python's built-in csv module (csv.DictReader), the same way
it was shown in the lectures: every row becomes a dictionary
whose keys are the column names from the header.
"""

import csv
import os

DATA_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load_transport_modes(file_name="transport_modes.csv"):
    """Reads the knowledge base about transport modes.

    Returns a list of dictionaries, for example:
    {"id": "bike", "name": "Bicikl", "co2_g_per_km": 7.0, ...}
    """
    modes = []
    path = os.path.join(DATA_FOLDER, file_name)
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Text from the CSV is converted to numbers
            modes.append({
                "id": row["id"],
                "name": row["name"],
                "co2_g_per_km": float(row["co2_g_per_km"]),
                "speed_kmh": float(row["speed_kmh"]),
                "max_km": float(row["max_km"]),
                "route_profile": row["route_profile"],
                "extra_minutes": float(row["extra_minutes"]),
                "source": row["source"],
            })
    return modes


def load_places(file_name="places.csv"):
    """Reads well-known places in Podgorica (name + coordinates)."""
    places = []
    path = os.path.join(DATA_FOLDER, file_name)
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            places.append({
                "name": row["name"],
                "lat": float(row["lat"]),
                "lon": float(row["lon"]),
            })
    return places
