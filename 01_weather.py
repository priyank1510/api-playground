"""
OpenWeatherMap API Demo
========================
A classic REST API — great for learning request patterns, query params,
response parsing, and error handling.

Concepts covered:
  1. GET requests with query parameters
  2. Parsing JSON responses
  3. Error handling (HTTP status codes)
  4. Current weather
  5. 5-day forecast (paginated by 3-hr intervals)
  6. Air quality index (AQI)

Free tier: 1000 calls/day (no credit card needed)
Docs: https://openweathermap.org/api
Sign up: https://home.openweathermap.org/users/sign_up
"""

import os
import requests
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

API_KEY  = os.getenv("OPENWEATHER_API_KEY")
BASE_URL = "https://api.openweathermap.org/data/2.5"


def _get(endpoint: str, params: dict) -> dict | None:
    """Reusable GET helper with error handling."""
    params["appid"] = API_KEY
    params["units"] = "metric"  # "imperial" for Fahrenheit

    response = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=10)

    if response.status_code == 200:
        return response.json()
    elif response.status_code == 401:
        print("❌ Invalid API key — check OPENWEATHER_API_KEY in .env")
    elif response.status_code == 404:
        print("❌ City not found")
    else:
        print(f"❌ Error {response.status_code}: {response.json().get('message')}")
    return None


# ─── 1. CURRENT WEATHER ───────────────────────────────────────────────────────

def current_weather(city: str = "Boston"):
    """
    GET /weather?q={city}&units=metric
    Returns current conditions: temp, feels_like, humidity, description, wind.
    """
    data = _get("weather", {"q": city})
    if not data:
        return

    print(f"[Weather] {city}")
    print(f"  Condition : {data['weather'][0]['description'].title()}")
    print(f"  Temp      : {data['main']['temp']}°C (feels like {data['main']['feels_like']}°C)")
    print(f"  Humidity  : {data['main']['humidity']}%")
    print(f"  Wind      : {data['wind']['speed']} m/s")
    print(f"  Visibility: {data.get('visibility', 'N/A')} m")
    sunrise = datetime.fromtimestamp(data['sys']['sunrise']).strftime('%H:%M')
    sunset  = datetime.fromtimestamp(data['sys']['sunset']).strftime('%H:%M')
    print(f"  Sunrise   : {sunrise}  Sunset: {sunset}")


# ─── 2. COORDINATES-BASED LOOKUP ──────────────────────────────────────────────

def weather_by_coords(lat: float = 42.36, lon: float = -71.06):
    """Use lat/lon instead of city name — more precise, avoids ambiguity."""
    data = _get("weather", {"lat": lat, "lon": lon})
    if data:
        print(f"[Coords {lat},{lon}] {data['name']}: {data['weather'][0]['description']}, {data['main']['temp']}°C")


# ─── 3. 5-DAY FORECAST ────────────────────────────────────────────────────────

def forecast(city: str = "Boston"):
    """
    GET /forecast — returns 40 entries (5 days × 8 per day, every 3 hours)
    We summarize by grouping into daily highs/lows.
    """
    data = _get("forecast", {"q": city, "cnt": 8})  # cnt=8 → first 24 hours
    if not data:
        return

    print(f"\n[Forecast] Next 24 hours for {city}:")
    for entry in data["list"]:
        time_str = entry["dt_txt"][11:16]   # HH:MM
        temp     = entry["main"]["temp"]
        desc     = entry["weather"][0]["description"]
        print(f"  {time_str}  {temp:5.1f}°C  {desc}")


# ─── 4. AIR QUALITY INDEX ─────────────────────────────────────────────────────

def air_quality(lat: float = 42.36, lon: float = -71.06):
    """
    AQI uses a different endpoint base: /air_pollution (not /data/2.5)
    AQI scale: 1=Good, 2=Fair, 3=Moderate, 4=Poor, 5=Very Poor
    """
    response = requests.get(
        "http://api.openweathermap.org/data/2.5/air_pollution",
        params={"lat": lat, "lon": lon, "appid": API_KEY},
        timeout=10,
    )
    if response.status_code == 200:
        aqi_labels = {1: "Good", 2: "Fair", 3: "Moderate", 4: "Poor", 5: "Very Poor"}
        aqi = response.json()["list"][0]
        level = aqi["main"]["aqi"]
        co  = aqi["components"]["co"]
        pm25 = aqi["components"]["pm2_5"]
        print(f"\n[AQI] Level={level} ({aqi_labels[level]})  CO={co}μg/m³  PM2.5={pm25}μg/m³")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  OpenWeatherMap API Demo")
    print("=" * 50 + "\n")

    current_weather("Boston")
    weather_by_coords(42.36, -71.06)
    forecast("Boston")
    air_quality(42.36, -71.06)
