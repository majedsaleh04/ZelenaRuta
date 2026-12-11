# 🌿 ZelenaRuta Podgorica

**Not the fastest way, the greenest way.**

ZelenaRuta is a web app made for the course *Savremene tehnologije* (Green Agenda topic) at Univerzitet Donja Gorica.
You pick a start and a destination in Podgorica, and the app compares **walking, bike, e-bike, e-scooter, city bus and car** for the same trip.
It shows the time, the CO₂ emissions and how much CO₂ you save compared with the car. A small **rule-based expert system** (IF-THEN rules) then recommends the greenest option that is realistic for you.

Authors: Majed Saleh (22/127), Muharem Julević (23/064)

## How it works

1. **Input:** start, destination, vehicles you have, maximum travel time, trips per week
2. **Real data:** routes from OpenStreetMap (OSRM), addresses from Nominatim, current weather from Open-Meteo
3. **Calculation:** `CO₂ = distance × emission factor`, `time = distance / speed × 60 (+ waiting time)`
4. **Expert system:** 5 IF-THEN rules remove options that are too far, too slow, not available, or bad in rain or heat. Of the remaining options, the one with the lowest CO₂ wins.
5. **Result:** recommendation, explanation of the rules, comparison table, chart, map, yearly CO₂ saving

## Project structure

```
ZelenaRuta/
├── app.py                  Streamlit user interface
├── services.py             API calls (Nominatim, OSRM, Open-Meteo)
├── calculator.py           time and CO₂ formulas
├── expert_system.py        IF-THEN rules (knowledge base + inference)
├── data_loader.py          reads the CSV files (csv.DictReader)
├── data/
│   ├── transport_modes.csv emission factors, speeds, limits, sources
│   └── places.csv          well-known places in Podgorica
├── tests/test_app_logic.py 19 automatic tests (pytest)
└── requirements.txt
```

## Run it on your computer

You need Python 3.10 or newer.

```
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser at http://localhost:8501.

Run the tests (no internet needed):

```
pip install pytest
python -m pytest
```

## Emission factors (life-cycle, g CO₂e per passenger-km)

| Mode | g CO₂/km |
|---|---|
| Walking | 0 |
| Bike (private) | 7 |
| E-bike (private) | 24 |
| City bus | 91 |
| E-scooter (shared) | 106 |
| Car (private) | 161 |

Main source: International Transport Forum / OECD (2020), *Good to Go? Assessing the Environmental Performance of New Mobility*. The exact source of every value is in `data/transport_modes.csv`.

## Limitations

- The bus is an estimate (route distance, 18 km/h and 10 min waiting), because no public timetable data (GTFS) is available for Podgorica.
- The emission factors are averages from studies.
- The rule thresholds (3 km walking, 10 km bike, 0.5 mm rain, 35 °C) are simple demonstration rules.

## Data sources

- Routes: © OpenStreetMap contributors, OSRM (routing.openstreetmap.de)
- Addresses: OpenStreetMap Nominatim
- Weather: Open-Meteo.com (CC BY 4.0)
