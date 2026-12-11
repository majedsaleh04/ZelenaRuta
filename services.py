"""
services.py - talks to the external APIs (all free, no API key needed).

1. Nominatim (OpenStreetMap)      -> turns an address into coordinates
2. OSRM (routing.openstreetmap.de) -> real routes for car, bike and walking
3. Open-Meteo                      -> current weather (temperature and rain)

If an API does not answer, we raise ServiceError with a clear message.
We never invent data when a request fails.
"""

import requests

HEADERS = {"User-Agent": "ZelenaRuta/1.0 (student project, UDG Podgorica)"}
TIMEOUT = 15  # seconds


class ServiceError(Exception):
    """Error that we show to the user when an external service fails."""
    pass


def get_json(url, params=None):
    """Sends a GET request and returns the answer as a Python dictionary."""
    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
    except requests.exceptions.RequestException:
        raise ServiceError("Cannot reach the service. Please check your internet connection.")
    if response.status_code != 200:
        raise ServiceError("The service returned an error (HTTP " + str(response.status_code) + ").")
    return response.json()


def find_address(text):
    """Nominatim: finds the coordinates of an address in Montenegro.

    Returns a dictionary {"name", "lat", "lon"} or raises ServiceError.
    """
    query = text.strip()
    if query == "":
        raise ServiceError("Please type an address.")
    if "podgorica" not in query.lower():
        query = query + ", Podgorica"

    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": query, "format": "json", "limit": 1, "countrycodes": "me"}
    results = get_json(url, params)
    if len(results) == 0:
        raise ServiceError("Address '" + text + "' was not found.")

    first = results[0]
    return {"name": text, "lat": float(first["lat"]), "lon": float(first["lon"])}


def get_route(start, end, profile):
    """OSRM: gets a real route between two places.

    profile can be "car", "bike" or "foot".
    Returns {"distance_km", "duration_min", "points"}
    where points is a list of (lat, lon) pairs for drawing the map.
    """
    url = ("https://routing.openstreetmap.de/routed-" + profile + "/route/v1/driving/"
           + str(start["lon"]) + "," + str(start["lat"]) + ";"
           + str(end["lon"]) + "," + str(end["lat"]))
    data = get_json(url, {"overview": "full", "geometries": "geojson"})
    return parse_route(data)


def parse_route(data):
    """Takes the parts we need out of the OSRM answer."""
    if data.get("code") != "Ok" or len(data.get("routes", [])) == 0:
        raise ServiceError("No route was found between the selected places.")

    route = data["routes"][0]
    points = []
    for lon, lat in route["geometry"]["coordinates"]:
        points.append((lat, lon))  # OSRM gives (lon, lat), the map needs (lat, lon)

    return {
        "distance_km": route["distance"] / 1000,
        "duration_min": route["duration"] / 60,
        "points": points,
    }


def get_weather(lat, lon):
    """Open-Meteo: current temperature (°C) and precipitation (mm)."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,precipitation",
        "timezone": "auto",
    }
    data = get_json(url, params)
    return parse_weather(data)


def parse_weather(data):
    """Takes temperature and precipitation out of the Open-Meteo answer."""
    if "current" not in data:
        raise ServiceError("Weather data is not available.")
    current = data["current"]
    return {
        "temperature": current.get("temperature_2m"),
        "precipitation": current.get("precipitation"),
        "time": current.get("time"),
    }
