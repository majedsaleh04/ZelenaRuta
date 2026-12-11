"""
app.py - ZelenaRuta: the user interface (Streamlit).

Start it with:   streamlit run app.py

Steps of the program:
  1. the user chooses start, destination and a few options (sidebar)
  2. services.py gets real routes and the weather from the APIs
  3. calculator.py calculates time and CO2 for every transport mode
  4. expert_system.py chooses the greenest realistic option (IF-THEN rules)
  5. this file shows the result: recommendation, table, chart and map
"""

import folium
import streamlit as st
from streamlit_folium import st_folium

import calculator
import data_loader
import expert_system
import services

st.set_page_config(page_title="ZelenaRuta Podgorica", page_icon="🌿", layout="wide")

CUSTOM_ADDRESS = "✏️ Other address..."
MODE_COLORS = {"walk": "#1565C0", "bike": "#2E7D32", "ebike": "#2E7D32",
               "escooter": "#6A1B9A", "bus": "#EF6C00", "car": "#757575"}


# ---------- API calls with cache (the same request is not sent twice) ----------

@st.cache_data(ttl=3600, show_spinner=False)
def cached_route(start, end, profile):
    return services.get_route(start, end, profile)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_address(text):
    return services.find_address(text)


@st.cache_data(ttl=900, show_spinner=False)
def cached_weather(lat, lon):
    return services.get_weather(lat, lon)


# ---------- Data (knowledge base) ----------

modes = data_loader.load_transport_modes()
places = data_loader.load_places()
place_names = [place["name"] for place in places] + [CUSTOM_ADDRESS]


def choose_place(label, default_index, key):
    """A select box with well-known places + an option to type any address."""
    choice = st.selectbox(label, place_names, index=default_index, key=key)
    if choice == CUSTOM_ADDRESS:
        text = st.text_input("Type an address (" + label.lower() + ")", key=key + "_text",
                             placeholder="e.g. Bulevar Svetog Petra Cetinjskog 1")
        return {"custom": text}
    for place in places:
        if place["name"] == choice:
            return place


# ---------- Header ----------

st.title("🌿 ZelenaRuta Podgorica")
st.markdown("**Not the fastest way, the greenest way.** Compare walking, bike, e-bike, "
            "e-scooter, bus and car for the same trip and see how much CO₂ you can save.")

# ---------- Sidebar: user input ----------

with st.sidebar:
    st.header("📍 Your trip")
    start_choice = choose_place("Start", 1, "start")
    end_choice = choose_place("Destination", 0, "end")

    st.header("🚲 What do you have?")
    has_bike = st.checkbox("I have a bike", value=True)
    has_ebike = st.checkbox("I have an e-bike", value=False)
    has_escooter = st.checkbox("An e-scooter is available to me", value=False)

    st.header("⚙️ Settings")
    max_minutes = st.slider("Longest acceptable travel time (min)", 10, 120, 45, step=5)
    trips_per_week = st.number_input("How many times a week do you make this trip?", 1, 14, 5)

    search = st.button("🔍 Find the greenest route", type="primary")

# ---------- When the button is pressed: get data and calculate ----------

if search:
    try:
        with st.spinner("Looking for routes and the weather..."):
            start = cached_address(start_choice["custom"]) if "custom" in start_choice else start_choice
            end = cached_address(end_choice["custom"]) if "custom" in end_choice else end_choice
            if start["lat"] == end["lat"] and start["lon"] == end["lon"]:
                raise services.ServiceError("The start and the destination are the same.")

            routes = {
                "car": cached_route(start, end, "car"),
                "bike": cached_route(start, end, "bike"),
                "foot": cached_route(start, end, "foot"),
            }

            # The weather is useful but not required: if it fails, the rules 4 and 5 are skipped
            try:
                weather = cached_weather(start["lat"], start["lon"])
            except services.ServiceError:
                weather = None

        options = calculator.calculate_options(modes, routes)
        facts = {
            "max_minutes": max_minutes,
            "has_bike": has_bike,
            "has_ebike": has_ebike,
            "has_escooter": has_escooter,
            "temperature": weather["temperature"] if weather else None,
            "precipitation": weather["precipitation"] if weather else None,
        }
        best, allowed, explanation = expert_system.recommend(options, facts)

        # Save the result, so it stays on the screen when the page refreshes
        st.session_state["result"] = {
            "start": start, "end": end, "routes": routes, "weather": weather,
            "options": options, "best": best, "explanation": explanation,
            "trips_per_week": trips_per_week,
        }
    except services.ServiceError as error:
        st.session_state.pop("result", None)
        st.error("⚠️ " + str(error))

# ---------- Show the result ----------

result = st.session_state.get("result")

if result is None:
    st.info("👈 Choose a start and a destination on the left and click **Find the greenest route**.")
else:
    best = result["best"]
    options = result["options"]
    car = [o for o in options if o["id"] == "car"][0]
    weather = result["weather"]

    st.subheader(result["start"]["name"] + "  ➜  " + result["end"]["name"])

    # Recommendation
    st.success("### ✅ Recommendation: " + best["name"] + "\n"
               + str(best["minutes"]) + " min · " + str(best["co2_g"]) + " g CO₂ · "
               + "saved compared with the car: **" + str(best["saved_g"]) + " g CO₂**")

    # Key numbers
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Distance (by car)", str(car["distance_km"]) + " km")
    col2.metric("CO₂ by car", str(car["co2_g"]) + " g")
    yearly = calculator.yearly_saving_kg(best["saved_g"], result["trips_per_week"])
    col3.metric("Yearly CO₂ saving", str(round(yearly, 1)) + " kg",
                help="If you make this trip " + str(result["trips_per_week"]) + " times a week, for 52 weeks")
    if weather:
        col4.metric("Weather now", str(weather["temperature"]) + " °C",
                    str(weather["precipitation"]) + " mm rain", delta_color="off")
    else:
        col4.metric("Weather now", "unknown")
        st.warning("Weather data is not available right now, so the rain and heat rules were not used.")

    # How the expert system decided
    with st.expander("🧠 How the system decided (expert system rules)"):
        for line in result["explanation"]:
            st.write("• " + line)

    # Table and chart
    left, right = st.columns([3, 2])
    with left:
        st.markdown("#### Comparison of all options")
        table = []
        for o in sorted(options, key=lambda o: o["co2_g"]):
            table.append({
                "Transport": ("⭐ " if o["id"] == best["id"] else "") + o["name"],
                "Distance (km)": o["distance_km"],
                "Time (min)": o["minutes"],
                "CO₂ (g)": o["co2_g"],
                "Saved vs. car (g)": o["saved_g"],
            })
        st.dataframe(table, hide_index=True)
        st.caption("The bus is an estimate: route distance, average speed 18 km/h and 10 min waiting (not a real timetable).")
    with right:
        st.markdown("#### CO₂ emissions per option (g)")
        chart_data = {"Transport": [o["name"] for o in options], "CO₂ (g)": [o["co2_g"] for o in options]}
        st.bar_chart(chart_data, x="Transport", y="CO₂ (g)", color="#2E7D32", horizontal=True)

    # Map
    st.markdown("#### 🗺️ Map")
    profile = [m for m in modes if m["id"] == best["id"]][0]["route_profile"]
    start, end = result["start"], result["end"]
    m = folium.Map(location=[(start["lat"] + end["lat"]) / 2, (start["lon"] + end["lon"]) / 2], zoom_start=13)
    folium.PolyLine(result["routes"]["car"]["points"], color="#9E9E9E", weight=4, dash_array="8",
                    tooltip="Car").add_to(m)
    folium.PolyLine(result["routes"][profile]["points"], color=MODE_COLORS[best["id"]], weight=6,
                    tooltip="Recommendation: " + best["name"]).add_to(m)
    folium.Marker([start["lat"], start["lon"]], tooltip="Start",
                  icon=folium.Icon(color="green", icon="play")).add_to(m)
    folium.Marker([end["lat"], end["lon"]], tooltip="Destination",
                  icon=folium.Icon(color="red", icon="flag")).add_to(m)
    st_folium(m, height=450, use_container_width=True, returned_objects=[])
    st.caption("Coloured line = recommended route · grey dashed line = car route")

# ---------- Footer: data sources ----------

with st.expander("📚 Data sources and notes"):
    st.markdown(
        "- **Routes:** OpenStreetMap / OSRM (routing.openstreetmap.de)\n"
        "- **Addresses:** OpenStreetMap Nominatim\n"
        "- **Weather:** Open-Meteo.com\n"
        "- **CO₂ emissions:** life-cycle estimates (g CO₂e per passenger-km):"
    )
    st.dataframe([{"Transport": m["name"], "g CO₂/km": m["co2_g_per_km"], "Source": m["source"]} for m in modes],
                 hide_index=True)
    st.caption("The values are averages from studies and are meant for comparison; real emissions depend on the vehicle and how full it is. "
               "The rules (distance limits, rain, heat) are simple demonstration rules of this project.")
