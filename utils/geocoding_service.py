"""
Global Geocoding Service
AI Based Air and Water Quality Prediction System

Provides:
- Worldwide city/location resolution to Latitude, Longitude, and Country.
- Integration with Open-Meteo Global Geocoding API (free, open, no key required).
- Comprehensive offline fallback cache for top international and Indian metropolitan cities.
- Real-time autocomplete suggestions for worldwide cities.
"""

import urllib.parse
from typing import Dict, Any, List, Optional
import requests

# Country code to emoji flag helper
def get_country_flag(country_code: str) -> str:
    """Converts a 2-letter ISO country code into a unicode emoji flag."""
    if not country_code or len(country_code) != 2:
        return "🌍"
    try:
        return "".join(chr(127397 + ord(c)) for c in country_code.upper())
    except Exception:
        return "🌍"


# Comprehensive Offline Cache for Global Metropolitan Cities
FALLBACK_GLOBAL_CITIES = {
    "chennai": {
        "city": "Chennai",
        "country": "India",
        "country_code": "IN",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "admin1": "Tamil Nadu"
    },
    "madurai": {
        "city": "Madurai",
        "country": "India",
        "country_code": "IN",
        "latitude": 9.9252,
        "longitude": 78.1198,
        "admin1": "Tamil Nadu"
    },
    "coimbatore": {
        "city": "Coimbatore",
        "country": "India",
        "country_code": "IN",
        "latitude": 11.0168,
        "longitude": 76.9558,
        "admin1": "Tamil Nadu"
    },
    "tirunelveli": {
        "city": "Tirunelveli",
        "country": "India",
        "country_code": "IN",
        "latitude": 8.7139,
        "longitude": 77.7567,
        "admin1": "Tamil Nadu"
    },
    "delhi": {
        "city": "Delhi",
        "country": "India",
        "country_code": "IN",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "admin1": "Delhi"
    },
    "mumbai": {
        "city": "Mumbai",
        "country": "India",
        "country_code": "IN",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "admin1": "Maharashtra"
    },
    "bangalore": {
        "city": "Bangalore",
        "country": "India",
        "country_code": "IN",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "admin1": "Karnataka"
    },
    "hyderabad": {
        "city": "Hyderabad",
        "country": "India",
        "country_code": "IN",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "admin1": "Telangana"
    },
    "kolkata": {
        "city": "Kolkata",
        "country": "India",
        "country_code": "IN",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "admin1": "West Bengal"
    },
    "london": {
        "city": "London",
        "country": "United Kingdom",
        "country_code": "GB",
        "latitude": 51.5074,
        "longitude": -0.1278,
        "admin1": "England"
    },
    "tokyo": {
        "city": "Tokyo",
        "country": "Japan",
        "country_code": "JP",
        "latitude": 35.6895,
        "longitude": 139.6917,
        "admin1": "Tokyo"
    },
    "new york": {
        "city": "New York",
        "country": "United States",
        "country_code": "US",
        "latitude": 40.7128,
        "longitude": -74.0060,
        "admin1": "New York"
    },
    "dubai": {
        "city": "Dubai",
        "country": "United Arab Emirates",
        "country_code": "AE",
        "latitude": 25.2048,
        "longitude": 55.2708,
        "admin1": "Dubai"
    },
    "paris": {
        "city": "Paris",
        "country": "France",
        "country_code": "FR",
        "latitude": 48.8566,
        "longitude": 2.3522,
        "admin1": "Île-de-France"
    },
    "singapore": {
        "city": "Singapore",
        "country": "Singapore",
        "country_code": "SG",
        "latitude": 1.3521,
        "longitude": 103.8198,
        "admin1": "Central Singapore"
    },
    "sydney": {
        "city": "Sydney",
        "country": "Australia",
        "country_code": "AU",
        "latitude": -33.8688,
        "longitude": 151.2093,
        "admin1": "New South Wales"
    },
    "toronto": {
        "city": "Toronto",
        "country": "Canada",
        "country_code": "CA",
        "latitude": 43.6532,
        "longitude": -79.3832,
        "admin1": "Ontario"
    },
    "kovilpatti": {
        "city": "Kovilpatti",
        "country": "India",
        "country_code": "IN",
        "latitude": 9.1726,
        "longitude": 77.8687,
        "admin1": "Tamil Nadu"
    },
    "kalugumalai": {
        "city": "Kalugumalai",
        "country": "India",
        "country_code": "IN",
        "latitude": 9.1494,
        "longitude": 77.7057,
        "admin1": "Tamil Nadu"
    }
}

POPULAR_GLOBAL_CITIES = [
    {"city": "Chennai", "country": "India", "country_code": "IN", "flag": "🇮🇳"},
    {"city": "London", "country": "United Kingdom", "country_code": "GB", "flag": "🇬🇧"},
    {"city": "Tokyo", "country": "Japan", "country_code": "JP", "flag": "🇯🇵"},
    {"city": "New York", "country": "United States", "country_code": "US", "flag": "🇺🇸"},
    {"city": "Dubai", "country": "United Arab Emirates", "country_code": "AE", "flag": "🇦🇪"},
    {"city": "Paris", "country": "France", "country_code": "FR", "flag": "🇫🇷"},
    {"city": "Singapore", "country": "Singapore", "country_code": "SG", "flag": "🇸🇬"},
    {"city": "Sydney", "country": "Australia", "country_code": "AU", "flag": "🇦🇺"},
    {"city": "Toronto", "country": "Canada", "country_code": "CA", "flag": "🇨🇦"}
]


def search_location(query: str) -> Dict[str, Any]:
    """
    Geocodes a searched city name worldwide to Location Name, Country, Latitude, Longitude.
    Uses Open-Meteo Global Geocoding API with fallback cache and handles duplicate city names
    qualified by country or state (e.g., 'London, Canada' vs 'London, UK').
    """
    if not query or not query.strip():
        return {
            "found": False,
            "error": "Please enter a valid city or location name to search."
        }

    cleaned = query.strip()
    parts = [p.strip() for p in cleaned.split(',') if p.strip()]
    city_part = parts[0].lower() if parts else cleaned.lower()
    qualifier = parts[1].lower() if len(parts) > 1 else ""

    # If no qualifier, check curated global registry first for instant speed & calibrated coords
    if not qualifier and city_part in FALLBACK_GLOBAL_CITIES:
        cached = FALLBACK_GLOBAL_CITIES[city_part]
        return {
            **cached,
            "flag": get_country_flag(cached["country_code"]),
            "found": True
        }

    # If qualifier was provided, check if it matches a specific cached city (e.g. "London, UK")
    if qualifier and city_part in FALLBACK_GLOBAL_CITIES:
        cached = FALLBACK_GLOBAL_CITIES[city_part]
        if (qualifier in cached["country"].lower() or 
            qualifier in cached["country_code"].lower() or 
            qualifier in cached.get("admin1", "").lower()):
            return {
                **cached,
                "flag": get_country_flag(cached["country_code"]),
                "found": True
            }

    # Attempt live Geocoding via Open-Meteo Geocoding API for any city worldwide
    try:
        search_term = parts[0] if parts else cleaned
        url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(search_term)}&count=10&language=en&format=json"
        resp = requests.get(url, timeout=4.0)
        if resp.status_code == 200:
            data = resp.json()
            results = data.get("results", [])
            if results:
                # If a qualifier (country or region) was specified, filter results
                selected = results[0]
                if qualifier:
                    for r in results:
                        c_name = r.get("country", "").lower()
                        c_code = r.get("country_code", "").lower()
                        admin = r.get("admin1", "").lower()
                        if qualifier in c_name or qualifier in c_code or qualifier in admin:
                            selected = r
                            break

                cc = selected.get("country_code", "XX")
                return {
                    "city": selected.get("name", parts[0].title()),
                    "country": selected.get("country", "Unknown Country"),
                    "country_code": cc,
                    "flag": get_country_flag(cc),
                    "latitude": round(float(selected.get("latitude")), 4),
                    "longitude": round(float(selected.get("longitude")), 4),
                    "admin1": selected.get("admin1", ""),
                    "found": True
                }
    except Exception:
        pass

    # Partial match fallback in cache
    for k, v in FALLBACK_GLOBAL_CITIES.items():
        if k in city_part or city_part in k:
            if not qualifier or (qualifier in v["country"].lower() or qualifier in v["country_code"].lower()):
                return {
                    **v,
                    "flag": get_country_flag(v["country_code"]),
                    "found": True
                }

    # Location could not be resolved - do not silently invent London
    return {
        "found": False,
        "city": cleaned,
        "query": query,
        "error": f"Location '{cleaned}' could not be resolved. Please verify the spelling or select a city from the list."
    }


def autocomplete_locations(query: str) -> List[Dict[str, Any]]:
    """
    Provides autocomplete suggestions for the global search bar.
    """
    if not query or len(query.strip()) < 2:
        return [
            {
                "name": item["city"],
                "display": f"{item['city']}, {item['country']}",
                "country": item["country"],
                "country_code": item["country_code"],
                "flag": item["flag"]
            }
            for item in POPULAR_GLOBAL_CITIES
        ]

    q = query.strip().lower()

    # Try live Open-Meteo Geocoding API for suggestions
    try:
        url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(q)}&count=8&language=en&format=json"
        resp = requests.get(url, timeout=3.0)
        if resp.status_code == 200:
            data = resp.json()
            if "results" in data and len(data["results"]) > 0:
                results = []
                for r in data["results"]:
                    cc = r.get("country_code", "XX")
                    city_name = r.get("name")
                    country = r.get("country", "")
                    admin1 = r.get("admin1", "")
                    disp = f"{city_name}, {admin1}, {country}" if admin1 else f"{city_name}, {country}"
                    results.append({
                        "name": city_name,
                        "city": city_name,
                        "display": disp,
                        "country": country,
                        "country_code": cc,
                        "flag": get_country_flag(cc),
                        "latitude": round(float(r.get("latitude")), 4),
                        "longitude": round(float(r.get("longitude")), 4)
                    })
                return results
    except Exception:
        pass

    # Fallback to local registry
    matches = []
    for k, v in FALLBACK_GLOBAL_CITIES.items():
        if q in k or q in v["city"].lower() or q in v["country"].lower():
            matches.append({
                "name": v["city"],
                "city": v["city"],
                "display": f"{v['city']}, {v['country']}",
                "country": v["country"],
                "country_code": v["country_code"],
                "flag": get_country_flag(v["country_code"]),
                "latitude": v["latitude"],
                "longitude": v["longitude"]
            })
    return matches
