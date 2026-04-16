"""
AI Agents
─────────
Information Agent  – classifies severity, finds nearby workers
Coordination Agent – fetches route + ETA from OpenRouteService (free)

Replace ORS_API_KEY with your key from https://openrouteservice.org/
"""

import math
import httpx
import os
from typing import Optional

ORS_API_KEY = os.getenv("ORS_API_KEY", "YOUR_ORS_KEY_HERE")
NEARBY_RADIUS_KM = 2.0   # workers within 2 km are "nearby"


# ─── Information Agent ────────────────────────────────────────────────────────

async def information_agent(alert: dict, db: dict) -> tuple[str, list]:
    """
    1. Classify severity from description text.
    2. Find nearby available field workers.
    Returns (severity_level, list_of_nearby_workers)
    """
    severity = classify_severity(alert.get("severity_description", ""))
    nearby = find_nearby_workers(alert["latitude"], alert["longitude"], db)
    print(f"[InfoAgent] alert={alert['alert_id']} severity={severity} nearby={len(nearby)}")
    return severity, nearby


def classify_severity(description: str) -> str:
    """Rule-based severity classifier (swap with LLM call if desired)."""
    desc = description.lower()
    if any(w in desc for w in ["trapped", "drowning", "unconscious", "roof", "critical", "children", "elderly"]):
        return "critical"
    if any(w in desc for w in ["rising", "knee", "chest", "injured", "stuck"]):
        return "high"
    if any(w in desc for w in ["flood", "water", "help"]):
        return "medium"
    return "low"


def find_nearby_workers(lat: float, lon: float, db: dict) -> list:
    """Return available workers within NEARBY_RADIUS_KM."""
    nearby = []
    for w in db["workers"].values():
        if not w["available"]:
            continue
        dist = haversine(lat, lon, w["latitude"], w["longitude"])
        if dist <= NEARBY_RADIUS_KM:
            nearby.append({**w, "distance_km": round(dist, 2)})
    nearby.sort(key=lambda x: x["distance_km"])
    return nearby


# ─── Coordination Agent ───────────────────────────────────────────────────────

async def coordination_agent(alert: dict, team: dict) -> dict:
    """
    Find route from team to victim using OpenRouteService.
    Falls back to straight-line estimate if API unavailable.
    """
    start = [team["longitude"], team["latitude"]]   # ORS uses [lon, lat]
    end   = [alert["longitude"], alert["latitude"]]

    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.post(
                "https://api.openrouteservice.org/v2/directions/driving-car/json",
                headers={"Authorization": ORS_API_KEY},
                json={"coordinates": [start, end]},
            )
            if resp.status_code == 200:
                data = resp.json()
                segment = data["routes"][0]["segments"][0]
                eta_minutes = round(segment["duration"] / 60)
                distance_km = round(segment["distance"] / 1000, 2)
                coords = data["routes"][0]["geometry"]["coordinates"]
                route = [{"lat": c[1], "lng": c[0]} for c in coords[::5]]  # thin out
                print(f"[CoordAgent] ORS route: {distance_km}km, {eta_minutes}min")
                return {"eta_minutes": eta_minutes, "distance_km": distance_km, "route": route}
    except Exception as e:
        print(f"[CoordAgent] ORS failed ({e}), using fallback")

    # Fallback: straight-line estimate (assume 30 km/h in flood conditions)
    dist = haversine(
        alert["latitude"], alert["longitude"],
        team["latitude"], team["longitude"],
    )
    eta = max(5, round((dist / 30) * 60))
    return {
        "eta_minutes": eta,
        "distance_km": round(dist, 2),
        "route": [
            {"lat": team["latitude"], "lng": team["longitude"]},
            {"lat": alert["latitude"], "lng": alert["longitude"]},
        ],
    }


# ─── Utility ─────────────────────────────────────────────────────────────────

def haversine(lat1, lon1, lat2, lon2) -> float:
    """Great-circle distance in km."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))