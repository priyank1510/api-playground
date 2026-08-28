"""
NASA API Demo
=============
NASA provides free public APIs for space data — no signup required for DEMO_KEY.

Concepts covered:
  1. APOD (Astronomy Picture of the Day)
  2. Mars Rover Photos (pagination, filtering by camera)
  3. Near Earth Objects (asteroid data)
  4. DONKI (Space Weather — geomagnetic storms, solar flares)
  5. Date range queries

DEMO_KEY limits: 30 req/hr, 50 req/day
Get a personal key at https://api.nasa.gov/ for 1,000 req/hr
"""

import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

API_KEY  = os.getenv("NASA_API_KEY", "DEMO_KEY")
BASE_URL = "https://api.nasa.gov"


def _get(path: str, params: dict = None) -> dict | list | None:
    p = {"api_key": API_KEY}
    if params:
        p.update(params)
    response = requests.get(f"{BASE_URL}/{path}", params=p, timeout=15)
    if response.status_code == 200:
        return response.json()
    elif response.status_code == 429:
        print("❌ Rate limited — register for a personal key at https://api.nasa.gov/")
    else:
        print(f"❌ {response.status_code}: {response.text[:150]}")
    return None


# ─── 1. APOD — ASTRONOMY PICTURE OF THE DAY ───────────────────────────────────

def apod(date: str = None):
    """
    GET /planetary/apod — daily featured image/video with explanation.
    date format: YYYY-MM-DD. Omit for today's picture.
    """
    params = {}
    if date:
        params["date"] = date

    data = _get("planetary/apod", params)
    if not data:
        return

    print("[APOD]")
    print(f"  Title  : {data['title']}")
    print(f"  Date   : {data['date']}")
    print(f"  Type   : {data['media_type']}")  # image or video
    print(f"  URL    : {data['url']}")
    print(f"  Explain: {data['explanation'][:200]}...")


def apod_date_range(start: str, end: str):
    """Fetch multiple APODs in a date range."""
    data = _get("planetary/apod", {"start_date": start, "end_date": end})
    if not data:
        return
    print(f"\n[APOD Range] {start} → {end}: {len(data)} pictures")
    for item in data:
        print(f"  {item['date']}  {item['media_type']:5}  {item['title']}")


# ─── 2. MARS ROVER PHOTOS ─────────────────────────────────────────────────────

def mars_rover_photos(rover: str = "curiosity", sol: int = 1000, camera: str = None):
    """
    GET /mars-photos/api/v1/rovers/{rover}/photos
    sol = Martian day since landing (sol 0 = landing day)
    camera options: FHAZ, RHAZ, MAST, CHEMCAM, MAHLI, MARDI, NAVCAM, PANCAM, MINITES

    Rovers: curiosity (active), opportunity (ended 2019), spirit (ended 2010), perseverance (active)
    """
    params = {"sol": sol, "page": 1}
    if camera:
        params["camera"] = camera

    data = _get(f"mars-photos/api/v1/rovers/{rover}/photos", params)
    if not data:
        return

    photos = data.get("photos", [])
    print(f"\n[Mars] {rover.title()} — Sol {sol} — {len(photos)} photos found")
    for photo in photos[:3]:
        print(f"  Camera: {photo['camera']['full_name']:30} | {photo['img_src']}")


# ─── 3. NEAR EARTH OBJECTS (Asteroids) ────────────────────────────────────────

def near_earth_objects(days: int = 2):
    """
    GET /neo/rest/v1/feed — asteroids passing near Earth.
    Returns: estimated diameter, velocity, miss distance, hazard flag.
    """
    today = datetime.now().strftime("%Y-%m-%d")
    end   = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d")

    data = _get("neo/rest/v1/feed", {"start_date": today, "end_date": end})
    if not data:
        return

    total = data["element_count"]
    print(f"\n[NEO] {total} asteroids passing near Earth ({today} to {end})")

    for date, asteroids in list(data["near_earth_objects"].items())[:2]:
        print(f"\n  {date}:")
        for neo in asteroids[:3]:
            name      = neo["name"]
            hazardous = "⚠️ HAZARDOUS" if neo["is_potentially_hazardous_asteroid"] else "safe"
            diameter  = neo["estimated_diameter"]["meters"]
            diam_avg  = (diameter["estimated_diameter_min"] + diameter["estimated_diameter_max"]) / 2
            velocity  = float(neo["close_approach_data"][0]["relative_velocity"]["kilometers_per_hour"])
            miss_km   = float(neo["close_approach_data"][0]["miss_distance"]["kilometers"])
            print(f"    {name:30} {hazardous:12}  diam≈{diam_avg:.0f}m  speed={velocity:,.0f}km/h  miss={miss_km/1e6:.2f}M km")


# ─── 4. SPACE WEATHER — GEOMAGNETIC STORMS ────────────────────────────────────

def geomagnetic_storms(days_back: int = 30):
    """
    GET /DONKI/GST — geomagnetic storm events.
    Kp index: 5+ = storm, 7+ = strong storm, 9 = extreme.
    """
    start = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    end   = datetime.now().strftime("%Y-%m-%d")

    data = _get("DONKI/GST", {"startDate": start, "endDate": end})
    if not data:
        return
    if not isinstance(data, list) or len(data) == 0:
        print(f"\n[Space Weather] No geomagnetic storms in last {days_back} days")
        return

    print(f"\n[Geomagnetic Storms] Last {days_back} days: {len(data)} events")
    for storm in data[:3]:
        kp_values = [a["kpIndex"] for a in storm.get("allKpIndex", [])]
        max_kp    = max(kp_values) if kp_values else "N/A"
        print(f"  {storm['startTime'][:10]}  max Kp={max_kp}")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("  NASA API Demo")
    print(f"  Using key: {'personal' if API_KEY != 'DEMO_KEY' else 'DEMO_KEY (rate limited)'}")
    print("=" * 50 + "\n")

    apod()
    print()
    apod_date_range("2024-01-01", "2024-01-05")
    mars_rover_photos("curiosity", sol=1000, camera="NAVCAM")
    near_earth_objects(days=2)
    geomagnetic_storms(days_back=60)
