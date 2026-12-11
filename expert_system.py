"""
expert_system.py - a small rule-based expert system.

Like in the lecture about expert systems, it has:
  - a KNOWLEDGE BASE: the IF-THEN rules below + the data in transport_modes.csv
  - FACTS: the trip (distance, time), the weather and what the user has
  - an INFERENCE ENGINE: the function recommend(), which checks the rules
    for every option, one after another (forward chaining), and writes down
    every rule that was used, so the user can see WHY.

NOTE: the thresholds are simple demonstration rules chosen for this project.
"""

RAIN_LIMIT_MM = 0.5     # rain at the moment (mm) that makes cycling/walking unpleasant
HOT_LIMIT_C = 35.0      # very hot day in Podgorica
SHORT_TRIP_KM = 1.0     # very short trips are fine even in bad weather

OUTDOOR_MODES = ["walk", "bike", "ebike", "escooter"]
HOT_SENSITIVE_MODES = ["walk", "bike"]   # modes where you get tired in the heat


def recommend(options, facts):
    """Chooses the greenest option that passes all rules.

    options - list from calculator.calculate_options()
    facts   - dictionary with:
        "max_minutes"   longest trip time the user accepts
        "has_bike", "has_ebike", "has_escooter"   True / False
        "temperature", "precipitation"   numbers, or None if weather is unknown

    Returns (best_option, allowed_options, explanation)
    """
    explanation = []
    allowed = []

    for option in options:
        reason = check_rules(option, facts)
        if reason is None:
            allowed.append(option)
        else:
            explanation.append(option["name"] + ": excluded - " + reason)

    # The car is always possible, so the list is never empty
    if len(allowed) == 0:
        for option in options:
            if option["id"] == "car":
                allowed.append(option)

    # Greenest = least CO2. If two options have the same CO2, the faster one wins.
    best = allowed[0]
    for option in allowed:
        if option["co2_g"] < best["co2_g"]:
            best = option
        elif option["co2_g"] == best["co2_g"] and option["minutes"] < best["minutes"]:
            best = option

    explanation.append("CONCLUSION: " + best["name"] + " has the lowest CO₂ emissions "
                       "of all allowed options (" + str(best["co2_g"]) + " g).")
    return best, allowed, explanation


def check_rules(option, facts):
    """Checks the IF-THEN rules for one option.

    Returns None if the option is allowed, or the reason why it is not.
    """
    mode = option["id"]
    distance = option["distance_km"]
    temperature = facts.get("temperature")
    rain = facts.get("precipitation")

    # RULE 1: IF the trip is longer than the practical limit of the mode THEN exclude it
    if distance > option["max_km"]:
        return "Rule 1: the route is longer than " + str(int(option["max_km"])) + " km"

    # RULE 2: IF the trip takes longer than the user accepts THEN exclude it
    if option["minutes"] > facts["max_minutes"]:
        return "Rule 2: it takes " + str(option["minutes"]) + " min (your limit is " + str(facts["max_minutes"]) + " min)"

    # RULE 3: IF the user does not have the vehicle THEN exclude it
    if mode == "bike" and not facts["has_bike"]:
        return "Rule 3: you do not have a bike"
    if mode == "ebike" and not facts["has_ebike"]:
        return "Rule 3: you do not have an e-bike"
    if mode == "escooter" and not facts["has_escooter"]:
        return "Rule 3: no e-scooter is available"

    # RULE 4: IF it is raining AND the trip is not very short THEN avoid outdoor modes
    if rain is not None and rain >= RAIN_LIMIT_MM and mode in OUTDOOR_MODES and distance > SHORT_TRIP_KM:
        return "Rule 4: it is raining right now (" + str(rain) + " mm)"

    # RULE 5: IF it is very hot THEN avoid walking and normal cycling on longer trips
    if temperature is not None and temperature >= HOT_LIMIT_C and mode in HOT_SENSITIVE_MODES and distance > SHORT_TRIP_KM:
        return "Rule 5: it is very hot (" + str(temperature) + " °C)"

    return None
