"""
calculator.py - calculates time and CO2 for every transport mode.

Formulas (simple and easy to check by hand):
    CO2 (g)       = distance (km) x emission factor (g CO2 per km)
    time (min)    = distance (km) / speed (km/h) x 60 + extra minutes
    CO2 saved (g) = CO2 of the car - CO2 of the chosen mode
"""


def calculate_options(modes, routes):
    """Makes one result (dictionary) for every transport mode.

    modes  - list from data_loader.load_transport_modes()
    routes - dictionary {"car": route, "bike": route, "foot": route}
             where each route comes from services.get_route()
    """
    car_route = routes["car"]
    car_co2 = car_route["distance_km"] * get_mode(modes, "car")["co2_g_per_km"]

    options = []
    for mode in modes:
        route = routes[mode["route_profile"]]
        distance = route["distance_km"]

        if mode["id"] == "car":
            minutes = route["duration_min"]  # the car uses the real time from OSRM
        else:
            minutes = distance / mode["speed_kmh"] * 60 + mode["extra_minutes"]

        co2 = distance * mode["co2_g_per_km"]

        options.append({
            "id": mode["id"],
            "name": mode["name"],
            "distance_km": round(distance, 2),
            "minutes": round(minutes),
            "co2_g": round(co2),
            "saved_g": round(car_co2 - co2),
            "max_km": mode["max_km"],
        })
    return options


def get_mode(modes, mode_id):
    """Finds one mode in the list by its id."""
    for mode in modes:
        if mode["id"] == mode_id:
            return mode
    raise ValueError("Unknown mode: " + mode_id)


def yearly_saving_kg(saved_g_per_trip, trips_per_week):
    """How many kg of CO2 a habit saves in one year (52 weeks)."""
    return saved_g_per_trip * trips_per_week * 52 / 1000
