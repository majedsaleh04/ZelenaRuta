"""
Tests for ZelenaRuta. Run them with:   python -m pytest

They do not need the internet: we use small example answers
that look exactly like the answers of the real APIs.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import calculator
import data_loader
import expert_system
import services


def make_route(distance_km, duration_min):
    return {"distance_km": distance_km, "duration_min": duration_min, "points": [(42.44, 19.26), (42.42, 19.20)]}


def default_facts(**changes):
    facts = {"max_minutes": 45, "has_bike": True, "has_ebike": True, "has_escooter": True,
             "temperature": 20.0, "precipitation": 0.0}
    facts.update(changes)
    return facts


def options_for(km):
    modes = data_loader.load_transport_modes()
    routes = {"car": make_route(km, km * 2), "bike": make_route(km, km * 4), "foot": make_route(km, km * 12)}
    return calculator.calculate_options(modes, routes)


# ---------- data_loader ----------

def test_transport_modes_are_loaded_from_csv():
    modes = data_loader.load_transport_modes()
    ids = [m["id"] for m in modes]
    assert ids == ["walk", "bike", "ebike", "escooter", "bus", "car"]
    assert calculator.get_mode(modes, "car")["co2_g_per_km"] == 161
    assert calculator.get_mode(modes, "walk")["co2_g_per_km"] == 0


def test_places_are_loaded_from_csv():
    places = data_loader.load_places()
    assert len(places) >= 5
    for place in places:
        assert 42.0 < place["lat"] < 43.0 and 19.0 < place["lon"] < 20.0  # all in Podgorica area


# ---------- calculator ----------

def test_co2_and_time_formulas():
    options = {o["id"]: o for o in options_for(10)}
    assert options["car"]["co2_g"] == 1610          # 10 km x 161 g
    assert options["bus"]["co2_g"] == 910           # 10 km x 91 g
    assert options["walk"]["co2_g"] == 0
    assert options["car"]["minutes"] == 20          # real time from the route
    assert options["bike"]["minutes"] == 40         # 10 km / 15 km/h x 60
    assert options["bus"]["minutes"] == 43          # 10 / 18 x 60 + 10 min waiting = 43.3
    assert options["bike"]["saved_g"] == 1610 - 70


def test_yearly_saving():
    # 1000 g per trip, 5 trips a week, 52 weeks = 260 kg
    assert calculator.yearly_saving_kg(1000, 5) == 260


# ---------- expert system ----------

def test_short_trip_recommends_walking():
    best, allowed, explanation = expert_system.recommend(options_for(1.5), default_facts())
    assert best["id"] == "walk"


def test_rule1_too_far_to_walk():
    best, _, explanation = expert_system.recommend(options_for(6), default_facts())
    assert best["id"] == "bike"
    assert any("Walking" in line and "Rule 1" in line for line in explanation)


def test_rule2_time_limit():
    # 9 km by bike takes 36 min; with a 30 min limit the e-bike (27 min) is chosen
    best, _, _ = expert_system.recommend(options_for(9), default_facts(max_minutes=30))
    assert best["id"] == "ebike"


def test_rule3_user_has_no_bike():
    best, _, explanation = expert_system.recommend(
        options_for(6), default_facts(has_bike=False, has_ebike=False, has_escooter=False))
    assert best["id"] == "bus"
    assert any("Rule 3" in line for line in explanation)


def test_bus_is_greener_than_escooter():
    # e-scooter 106 g/km vs bus 91 g/km (life-cycle values)
    best, _, _ = expert_system.recommend(options_for(5), default_facts(has_bike=False, has_ebike=False))
    assert best["id"] == "bus"


def test_rule4_rain():
    best, _, explanation = expert_system.recommend(options_for(4), default_facts(precipitation=2.0))
    assert best["id"] == "bus"
    assert any("Rule 4" in line for line in explanation)


def test_rule4_rain_but_very_short_trip():
    best, _, _ = expert_system.recommend(options_for(0.8), default_facts(precipitation=2.0))
    assert best["id"] == "walk"


def test_rule5_heat_prefers_ebike():
    best, _, explanation = expert_system.recommend(options_for(4), default_facts(temperature=38.0))
    assert best["id"] == "ebike"
    assert any("Rule 5" in line for line in explanation)


def test_unknown_weather_skips_weather_rules():
    best, _, _ = expert_system.recommend(options_for(4), default_facts(temperature=None, precipitation=None))
    assert best["id"] == "bike"


def test_car_is_fallback_when_everything_is_excluded():
    best, _, _ = expert_system.recommend(options_for(60), default_facts(max_minutes=10))
    assert best["id"] == "car"


# ---------- services (answers parsed without internet) ----------

def test_parse_osrm_route():
    answer = {"code": "Ok", "routes": [{"distance": 7300.0, "duration": 900.0,
              "geometry": {"coordinates": [[19.26, 42.44], [19.20, 42.42]]}}]}
    route = services.parse_route(answer)
    assert route["distance_km"] == 7.3
    assert route["duration_min"] == 15
    assert route["points"][0] == (42.44, 19.26)   # (lat, lon) order for the map


def test_parse_osrm_no_route():
    with pytest.raises(services.ServiceError):
        services.parse_route({"code": "NoRoute", "routes": []})


def test_parse_weather():
    answer = {"current": {"time": "2026-12-11T18:00", "temperature_2m": 9.4, "precipitation": 0.0}}
    weather = services.parse_weather(answer)
    assert weather["temperature"] == 9.4 and weather["precipitation"] == 0.0


def test_network_error_gives_clear_message(monkeypatch):
    def broken_get(*args, **kwargs):
        raise services.requests.exceptions.ConnectionError("no internet")
    monkeypatch.setattr(services.requests, "get", broken_get)
    with pytest.raises(services.ServiceError) as error:
        services.get_weather(42.44, 19.26)
    assert "internet" in str(error.value)


def test_empty_address_is_rejected():
    with pytest.raises(services.ServiceError):
        services.find_address("   ")
