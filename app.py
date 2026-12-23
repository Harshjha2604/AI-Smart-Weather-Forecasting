import streamlit as st
import requests
import pandas as pd
import numpy as np
import folium

from streamlit_folium import st_folium
from datetime import datetime, timedelta, timezone


# =====================================================
# 1. APPLICATION CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AI Smart Weather Forecast",
    page_icon="🌦️",
    layout="wide"
)

st.title("🌦️ AI-Based Smart Weather Forecasting System")

st.markdown(
    "### Real-Time Weather Monitoring and Custom Forecasting"
)

st.caption(
    "Powered by Python, Open-Meteo API and Interactive Maps"
)


# =====================================================
# 2. API CONFIGURATION
# =====================================================

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


# =====================================================
# 3. WEATHER DESCRIPTION
# =====================================================

def weather_description(code):

    conditions = {
        0: "Clear Sky",
        1: "Mainly Clear",
        2: "Partly Cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Rime Fog",
        51: "Light Drizzle",
        53: "Moderate Drizzle",
        55: "Dense Drizzle",
        61: "Light Rain",
        63: "Moderate Rain",
        65: "Heavy Rain",
        71: "Light Snow",
        73: "Moderate Snow",
        75: "Heavy Snow",
        80: "Rain Showers",
        81: "Moderate Rain Showers",
        82: "Heavy Rain Showers",
        95: "Thunderstorm",
        96: "Thunderstorm with Hail",
        99: "Severe Thunderstorm with Hail"
    }

    return conditions.get(int(code), "Unknown")


# =====================================================
# 4. CITY SEARCH
# =====================================================

def get_city_coordinates(city):

    response = requests.get(
        GEOCODING_URL,
        params={
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json"
        },
        timeout=20
    )

    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        raise ValueError("City not found. Check the spelling.")

    place = results[0]

    city_name = ", ".join(
        item for item in [
            place.get("name"),
            place.get("admin1"),
            place.get("country")
        ] if item
    )

    return (
        float(place["latitude"]),
        float(place["longitude"]),
        city_name
    )


# =====================================================
# 5. FETCH WEATHER FORECAST
# =====================================================

@st.cache_data(ttl=900)
def get_forecast(latitude, longitude):

    params = {

        "latitude": latitude,
        "longitude": longitude,

        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "precipitation,"
            "rain,"
            "surface_pressure,"
            "wind_speed_10m,"
            "weather_code"
        ),

        "hourly": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "precipitation_probability,"
            "precipitation,"
            "wind_speed_10m,"
            "surface_pressure,"
            "weather_code"
        ),

        "daily": (
            "weather_code,"
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum,"
            "precipitation_probability_max,"
            "wind_speed_10m_max"
        ),

        "forecast_days": 10,
        "timezone": "auto"

    }

    response = requests.get(
        FORECAST_URL,
        params=params,
        timeout=40
    )

    response.raise_for_status()

    return response.json()


# =====================================================
# 6. FETCH LIVE WEATHER
# =====================================================

def get_live_weather(latitude, longitude):

    params = {

        "latitude": latitude,
        "longitude": longitude,

        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "precipitation,"
            "rain,"
            "surface_pressure,"
            "wind_speed_10m,"
            "weather_code"
        ),

        "timezone": "auto"

    }

    response = requests.get(
        FORECAST_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    return data["current"]


# =====================================================
# 7. HISTORICAL WEATHER DATA
# =====================================================

@st.cache_data(ttl=3600)
def get_historical_weather(latitude, longitude):

    end_date = (
        datetime.now(timezone.utc).date()
        - timedelta(days=5)
    )

    start_date = end_date - timedelta(days=6)

    params = {

        "latitude": latitude,
        "longitude": longitude,

        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),

        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum"
        ),

        "timezone": "auto"

    }

    response = requests.get(
        ARCHIVE_URL,
        params=params,
        timeout=40
    )

    response.raise_for_status()

    daily = response.json().get("daily", {})

    if not daily or "time" not in daily:
        raise ValueError("Historical weather data unavailable.")

    return pd.DataFrame(daily)


# =====================================================
# 8. INTERACTIVE WEATHER MAP
# =====================================================

def display_weather_map(latitude, longitude, place_name):

    st.divider()

    st.subheader("🗺️ Interactive Weather Location Map")

    col1, col2 = st.columns(2)

    col1.metric(
        "Latitude",
        f"{latitude:.4f}°"
    )

    col2.metric(
        "Longitude",
        f"{longitude:.4f}°"
    )

    weather_map = folium.Map(
        location=[latitude, longitude],
        zoom_start=10,
        control_scale=True,
        tiles="OpenStreetMap"
    )

    folium.Marker(

        location=[latitude, longitude],

        popup=f"""
        <b>{place_name}</b><br>
        Latitude: {latitude:.4f}<br>
        Longitude: {longitude:.4f}
        """,

        tooltip=f"Weather Location: {place_name}",

        icon=folium.Icon(
            color="blue",
            icon="cloud",
            prefix="fa"
        )

    ).add_to(weather_map)

    folium.CircleMarker(

        location=[latitude, longitude],

        radius=12,

        color="blue",

        fill=True,

        fill_opacity=0.2

    ).add_to(weather_map)

    st_folium(
        weather_map,
        width=None,
        height=450,
        key=f"map_{latitude}_{longitude}",
        returned_objects=[]
    )


# =====================================================
# 9. AUTOMATIC WEATHER ALERTS
# =====================================================

def generate_alerts(hourly, daily):

    alerts = []

    rain_probability = (
        hourly["precipitation_probability"]
        .head(24)
        .fillna(0)
    )

    wind_speed = (
        hourly["wind_speed_10m"]
        .head(24)
        .fillna(0)
    )

    max_temperature = (
        daily["temperature_2m_max"]
        .head(3)
        .max()
    )

    weather_codes = (
        hourly["weather_code"]
        .head(24)
        .dropna()
    )

    if not rain_probability.empty:

        if rain_probability.max() >= 70:

            alerts.append(
                "🌧️ High rainfall probability in the next 24 hours."
            )

    if not wind_speed.empty:

        if wind_speed.max() >= 50:

            alerts.append(
                "💨 Strong wind conditions expected."
            )

    if pd.notna(max_temperature):

        if max_temperature >= 38:

            alerts.append(
                "🔥 High temperature advisory."
            )

    if not weather_codes.empty:

        if weather_codes.isin([95, 96, 99]).any():

            alerts.append(
                "⛈️ Thunderstorm conditions are forecast."
            )

    if not alerts:

        alerts.append(
            "✅ No threshold-based weather advisories detected."
        )

    return alerts


# =====================================================
# 10. TWO-MINUTE LIVE WEATHER REFRESH
# =====================================================

@st.fragment(run_every="120s")
def live_weather_panel(
    latitude,
    longitude,
    next_hour_temp,
    next_hour_humidity
):

    try:

        current = get_live_weather(
            latitude,
            longitude
        )

        temperature = float(
            current["temperature_2m"]
        )

        humidity = float(
            current["relative_humidity_2m"]
        )

        st.subheader("🌍 Live Weather Conditions")

        st.caption(
            "Automatically refreshes every 2 minutes."
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "🌡️ Temperature",
            f"{temperature:.1f} °C"
        )

        col2.metric(
            "💧 Humidity",
            f"{humidity:.0f}%"
        )

        col3.metric(
            "💨 Wind Speed",
            f"{current['wind_speed_10m']} km/h"
        )

        col4.metric(
            "🌫️ Pressure",
            f"{current['surface_pressure']} hPa"
        )

        st.write(
            "**Current Weather:** "
            + weather_description(current["weather_code"])
        )

        # Experimental 2-minute interpolation

        estimated_temperature = temperature + (
            float(next_hour_temp) - temperature
        ) * (2 / 60)

        estimated_humidity = humidity + (
            float(next_hour_humidity) - humidity
        ) * (2 / 60)

        st.subheader("🔮 Experimental 2-Minute Estimate")

        a, b = st.columns(2)

        a.metric(
            "Estimated Temperature",
            f"{estimated_temperature:.2f} °C",
            f"{estimated_temperature - temperature:+.2f} °C"
        )

        b.metric(
            "Estimated Humidity",
            f"{estimated_humidity:.1f}%",
            f"{estimated_humidity - humidity:+.1f}%"
        )

        st.caption(
            "This is an experimental interpolation, "
            "not a validated two-minute weather prediction."
        )

        st.caption(
            "Last updated: "
            + str(current.get("time", "Unknown"))
        )

    except Exception as error:

        st.error(
            f"Live weather error: {error}"
        )


# =====================================================
# 11. SIDEBAR
# =====================================================

st.sidebar.title("🔍 Weather Search")

city = st.sidebar.text_input(
    "Enter City Name",
    value="Delhi"
)

search_button = st.sidebar.button(
    "Search Weather",
    type="primary",
    use_container_width=True
)

st.sidebar.divider()

st.sidebar.subheader("📅 Forecast Settings")

forecast_type = st.sidebar.selectbox(

    "Choose Forecast Duration",

    [
        "Next 24 Hours",
        "Next 48 Hours",
        "3 Days",
        "5 Days",
        "7 Days",
        "10 Days"
    ]

)

st.sidebar.info(
    "Live weather refreshes automatically every 2 minutes."
)


# =====================================================
# 12. SEARCH AND LOAD WEATHER DATA
# =====================================================

if search_button:

    try:

        with st.spinner("Searching for city..."):

            latitude, longitude, place_name = (
                get_city_coordinates(city)
            )

        with st.spinner("Fetching weather information..."):

            forecast_data = get_forecast(
                latitude,
                longitude
            )

            history_data = get_historical_weather(
                latitude,
                longitude
            )

        hourly = pd.DataFrame(
            forecast_data["hourly"]
        )

        daily = pd.DataFrame(
            forecast_data["daily"]
        )

        hourly["time"] = pd.to_datetime(
            hourly["time"]
        )

        daily["time"] = pd.to_datetime(
            daily["time"]
        )

        if len(hourly) < 2:
            raise ValueError(
                "Not enough hourly forecast data."
            )

        st.session_state["latitude"] = latitude

        st.session_state["longitude"] = longitude

        st.session_state["place_name"] = place_name

        st.session_state["hourly"] = hourly

        st.session_state["daily"] = daily

        st.session_state["history"] = history_data

        st.session_state["next_hour_temp"] = float(
            hourly.iloc[1]["temperature_2m"]
        )

        st.session_state["next_hour_humidity"] = float(
            hourly.iloc[1]["relative_humidity_2m"]
        )

        st.success(
            f"Weather data loaded for {place_name}!"
        )

    except requests.RequestException as error:

        st.error(
            f"Weather API connection error: {error}"
        )

    except Exception as error:

        st.error(
            f"Application error: {error}"
        )


# =====================================================
# 13. MAIN WEATHER DASHBOARD
# =====================================================

if "hourly" in st.session_state:

    latitude = st.session_state["latitude"]

    longitude = st.session_state["longitude"]

    place_name = st.session_state["place_name"]

    hourly = st.session_state["hourly"]

    daily = st.session_state["daily"]

    history = st.session_state["history"]

    next_hour_temp = st.session_state["next_hour_temp"]

    next_hour_humidity = st.session_state["next_hour_humidity"]

    st.divider()

    st.subheader(
        f"📍 Weather Dashboard: {place_name}"
    )

    # -------------------------------------------------
    # 14. MAP DISPLAY
    # -------------------------------------------------

    display_weather_map(
        latitude,
        longitude,
        place_name
    )

    # -------------------------------------------------
    # 15. LIVE WEATHER
    # -------------------------------------------------

    live_weather_panel(
        latitude,
        longitude,
        next_hour_temp,
        next_hour_humidity
    )

    st.divider()

    # -------------------------------------------------
    # 16. CUSTOM FORECAST
    # -------------------------------------------------

    st.subheader("📅 Custom Weather Forecast")

    hourly_tab, daily_tab = st.tabs([
        "⏰ Hourly Forecast",
        "📆 Daily Forecast"
    ])

    # -------------------------------------------------
    # 17. HOURLY FORECAST
    # -------------------------------------------------

    with hourly_tab:

        duration_hours = {

            "Next 24 Hours": 24,

            "Next 48 Hours": 48,

            "3 Days": 72,

            "5 Days": 120,

            "7 Days": 168,

            "10 Days": 240

        }

        hours = duration_hours[forecast_type]

        hourly_view = hourly.head(hours).copy()

        hourly_view["Weather"] = (
            hourly_view["weather_code"]
            .apply(weather_description)
        )

        hourly_view = hourly_view.rename(
            columns={

                "time": "Time",

                "temperature_2m": "Temperature (°C)",

                "relative_humidity_2m": "Humidity (%)",

                "precipitation_probability": "Rain Probability (%)",

                "precipitation": "Precipitation (mm)",

                "wind_speed_10m": "Wind Speed (km/h)"

            }
        )

        hourly_columns = [

            "Time",

            "Temperature (°C)",

            "Humidity (%)",

            "Rain Probability (%)",

            "Precipitation (mm)",

            "Wind Speed (km/h)",

            "Weather"

        ]

        st.dataframe(
            hourly_view[hourly_columns],
            use_container_width=True,
            hide_index=True
        )

        st.subheader("🌡️ Hourly Temperature Analysis")

        temperature_chart = hourly_view.set_index(
            "Time"
        )[["Temperature (°C)"]]

        st.line_chart(temperature_chart)

        st.subheader("🌧️ Rain Probability Analysis")

        rain_chart = hourly_view.set_index(
            "Time"
        )[["Rain Probability (%)"]]

        st.area_chart(rain_chart)

    # -------------------------------------------------
    # 18. DAILY FORECAST
    # -------------------------------------------------

    with daily_tab:

        duration_days = {

            "Next 24 Hours": 1,

            "Next 48 Hours": 2,

            "3 Days": 3,

            "5 Days": 5,

            "7 Days": 7,

            "10 Days": 10

        }

        days = duration_days[forecast_type]

        daily_view = daily.head(days).copy()

        daily_view["Weather"] = (
            daily_view["weather_code"]
            .apply(weather_description)
        )

        daily_view = daily_view.rename(
            columns={

                "time": "Date",

                "temperature_2m_max": "Maximum Temperature (°C)",

                "temperature_2m_min": "Minimum Temperature (°C)",

                "precipitation_sum": "Rainfall (mm)",

                "precipitation_probability_max": "Rain Probability (%)",

                "wind_speed_10m_max": "Maximum Wind Speed (km/h)"

            }
        )

        daily_columns = [

            "Date",

            "Weather",

            "Maximum Temperature (°C)",

            "Minimum Temperature (°C)",

            "Rainfall (mm)",

            "Rain Probability (%)",

            "Maximum Wind Speed (km/h)"

        ]

        st.dataframe(
            daily_view[daily_columns],
            use_container_width=True,
            hide_index=True
        )

        st.subheader("📈 Daily Temperature Analysis")

        daily_chart = daily_view.set_index(
            "Date"
        )[[
            "Maximum Temperature (°C)",
            "Minimum Temperature (°C)"
        ]]

        st.line_chart(daily_chart)

    st.divider()

    # -------------------------------------------------
    # 19. WEATHER ALERTS
    # -------------------------------------------------

    st.subheader("🚨 Weather Alerts and Advisories")

    alerts = generate_alerts(
        hourly,
        daily
    )

    for alert in alerts:

        st.warning(alert)

    st.caption(
        "These are automated threshold-based advisories, "
        "not official government weather warnings."
    )

    st.divider()

    # -------------------------------------------------
    # 20. HISTORICAL WEATHER COMPARISON
    # -------------------------------------------------

    st.subheader("📊 Historical Weather Analysis")

    history_view = history.copy()

    history_view["time"] = pd.to_datetime(
        history_view["time"]
    )

    history_view = history_view.rename(
        columns={

            "time": "Date",

            "temperature_2m_max": "Maximum Temperature (°C)",

            "temperature_2m_min": "Minimum Temperature (°C)",

            "precipitation_sum": "Rainfall (mm)"

        }
    )

    st.write(
        "Historical observations for the latest seven "
        "available archive days."
    )

    st.dataframe(
        history_view,
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Historical Temperature Trend")

    history_chart = history_view.set_index(
        "Date"
    )[[
        "Maximum Temperature (°C)",
        "Minimum Temperature (°C)"
    ]]

    st.line_chart(history_chart)

    st.divider()

    # -------------------------------------------------
    # 21. DOWNLOAD WEATHER REPORTS
    # -------------------------------------------------

    st.subheader("📥 Download Weather Reports")

    col1, col2, col3 = st.columns(3)

    hourly_csv = hourly.to_csv(
        index=False
    ).encode("utf-8")

    daily_csv = daily.to_csv(
        index=False
    ).encode("utf-8")

    history_csv = history_view.to_csv(
        index=False
    ).encode("utf-8")

    col1.download_button(

        "Download Hourly Report",

        data=hourly_csv,

        file_name="hourly_weather.csv",

        mime="text/csv"

    )

    col2.download_button(

        "Download 10-Day Report",

        data=daily_csv,

        file_name="10_day_weather.csv",

        mime="text/csv"

    )

    col3.download_button(

        "Download History Report",

        data=history_csv,

        file_name="historical_weather.csv",

        mime="text/csv"

    )

    st.success(
        "Weather dashboard loaded successfully!"
    )


# =====================================================
# 22. WELCOME SCREEN
# =====================================================

else:

    st.info(
        "Enter a city name in the sidebar and click "
        "'Search Weather' to start."
    )

    st.markdown("""

    ### 🌤️ Welcome to AI Smart Weather Forecasting

    **Available Features**

    - Worldwide city search
    - Interactive geographical map
    - Automatic live weather updates
    - Experimental 2-minute weather estimate
    - Hourly and 10-day forecasts
    - Rainfall probability
    - Weather alerts
    - Historical weather comparison
    - Temperature and rainfall graphs
    - Downloadable CSV reports

    **Weather Data Source:** Open-Meteo

    **Frontend:** Streamlit

    **Mapping:** Folium and OpenStreetMap

    **Programming Language:** Python

    """)