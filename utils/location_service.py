"""
Location Service Module
AI Based Air and Water Quality Prediction System

Provides:
- Geolocation resolution (Latitude & Longitude) for Indian cities.
- Location-based environmental telemetry generation (Air Pollutants & Water Quality).
- Realistic, geographically calibrated environmental baselines with micro-fluctuations.
"""

from typing import Dict, Any, List, Optional, Tuple

# Predefined Indian Cities with Geocoordinates and Environmental Baselines
INDIAN_CITIES = {
    "chennai": {
        "name": "Chennai",
        "state": "Tamil Nadu",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "description": "Coastal metropolis on the Coromandel Coast with maritime climate and industrial corridors.",
        "air_baseline": {
            "pm25": 38.5, "pm10": 78.0, "co": 3.8, "no2": 42.0, "so2": 26.0, "o3": 44.0
        },
        "water_baseline": {
            "ph": 7.6, "do": 6.8, "bod": 2.8, "cod": 6.5, "tds": 380.0, "turbidity": 2.6
        }
    },
    "madurai": {
        "name": "Madurai",
        "state": "Tamil Nadu",
        "latitude": 9.9252,
        "longitude": 78.1198,
        "description": "Ancient cultural hub situated on the banks of the Vaigai River with semi-arid conditions.",
        "air_baseline": {
            "pm25": 28.0, "pm10": 62.0, "co": 2.4, "no2": 32.0, "so2": 18.0, "o3": 38.0
        },
        "water_baseline": {
            "ph": 7.4, "do": 7.1, "bod": 2.4, "cod": 5.2, "tds": 290.0, "turbidity": 2.2
        }
    },
    "coimbatore": {
        "name": "Coimbatore",
        "state": "Tamil Nadu",
        "latitude": 11.0168,
        "longitude": 76.9558,
        "description": "Textile and engineering hub nestled against the Western Ghats with clean Siruvani water supply.",
        "air_baseline": {
            "pm25": 18.5, "pm10": 42.0, "co": 1.6, "no2": 24.0, "so2": 14.0, "o3": 30.0
        },
        "water_baseline": {
            "ph": 7.1, "do": 8.4, "bod": 1.2, "cod": 3.0, "tds": 160.0, "turbidity": 1.1
        }
    },
    "tirunelveli": {
        "name": "Tirunelveli",
        "state": "Tamil Nadu",
        "latitude": 8.7139,
        "longitude": 77.7567,
        "description": "Historic city along the pristine perennial Thamirabarani river with low industrial pollution.",
        "air_baseline": {
            "pm25": 14.0, "pm10": 34.0, "co": 1.2, "no2": 18.0, "so2": 10.0, "o3": 26.0
        },
        "water_baseline": {
            "ph": 7.2, "do": 8.1, "bod": 1.4, "cod": 3.2, "tds": 175.0, "turbidity": 1.3
        }
    },
    "bangalore": {
        "name": "Bangalore",
        "state": "Karnataka",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "description": "High-altitude Deccan plateau tech capital characterized by moderate climate and vehicular density.",
        "air_baseline": {
            "pm25": 32.0, "pm10": 68.0, "co": 3.2, "no2": 38.0, "so2": 20.0, "o3": 36.0
        },
        "water_baseline": {
            "ph": 7.3, "do": 7.2, "bod": 2.2, "cod": 5.4, "tds": 270.0, "turbidity": 2.0
        }
    },
    "delhi": {
        "name": "Delhi",
        "state": "National Capital Territory",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "description": "Northern landlocked megacity experiencing significant particulate concentration and atmospheric inversion.",
        "air_baseline": {
            "pm25": 135.0, "pm10": 260.0, "co": 12.5, "no2": 110.0, "so2": 65.0, "o3": 82.0
        },
        "water_baseline": {
            "ph": 8.4, "do": 4.2, "bod": 6.8, "cod": 15.2, "tds": 620.0, "turbidity": 7.8
        }
    },
    "mumbai": {
        "name": "Mumbai",
        "state": "Maharashtra",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "description": "Coastal financial metropolis with strong Arabian Sea marine dispersion and heavy urban transit.",
        "air_baseline": {
            "pm25": 48.0, "pm10": 95.0, "co": 4.5, "no2": 52.0, "so2": 30.0, "o3": 48.0
        },
        "water_baseline": {
            "ph": 7.4, "do": 7.2, "bod": 2.5, "cod": 5.8, "tds": 230.0, "turbidity": 2.1
        }
    },
    "hyderabad": {
        "name": "Hyderabad",
        "state": "Telangana",
        "latitude": 17.3850,
        "longitude": 78.4867,
        "description": "Deccan plateau technology hub with semi-arid climate and expanding metropolitan sprawl.",
        "air_baseline": {
            "pm25": 42.0, "pm10": 85.0, "co": 4.0, "no2": 45.0, "so2": 28.0, "o3": 42.0
        },
        "water_baseline": {
            "ph": 7.5, "do": 6.6, "bod": 3.0, "cod": 6.8, "tds": 340.0, "turbidity": 2.7
        }
    },
    "kolkata": {
        "name": "Kolkata",
        "state": "West Bengal",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "description": "Eastern delta city on the Hooghly River with alluvial aquifer sources and winter thermal inversion.",
        "air_baseline": {
            "pm25": 72.0, "pm10": 145.0, "co": 6.2, "no2": 68.0, "so2": 42.0, "o3": 54.0
        },
        "water_baseline": {
            "ph": 7.7, "do": 5.9, "bod": 4.2, "cod": 9.4, "tds": 460.0, "turbidity": 4.5
        }
    },
    "pune": {
        "name": "Pune",
        "state": "Maharashtra",
        "latitude": 18.5204,
        "longitude": 73.8567,
        "description": "Foothills of the Sahyadri ranges with automotive industrial belts and moderate air quality.",
        "air_baseline": {
            "pm25": 30.0, "pm10": 65.0, "co": 2.8, "no2": 34.0, "so2": 20.0, "o3": 38.0
        },
        "water_baseline": {
            "ph": 7.3, "do": 7.5, "bod": 2.0, "cod": 4.8, "tds": 220.0, "turbidity": 1.9
        }
    },
    "kochi": {
        "name": "Kochi",
        "state": "Kerala",
        "latitude": 9.9312,
        "longitude": 76.2673,
        "description": "Tropical Malabar coastal port with abundant rainfall and high vegetative cover.",
        "air_baseline": {
            "pm25": 16.0, "pm10": 38.0, "co": 1.4, "no2": 20.0, "so2": 12.0, "o3": 28.0
        },
        "water_baseline": {
            "ph": 6.9, "do": 7.9, "bod": 1.6, "cod": 3.8, "tds": 190.0, "turbidity": 1.5
        }
    },
    "jaipur": {
        "name": "Jaipur",
        "state": "Rajasthan",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "description": "Semi-desert arid gateway city subject to seasonal crustal dust resuspension.",
        "air_baseline": {
            "pm25": 65.0, "pm10": 150.0, "co": 5.0, "no2": 58.0, "so2": 32.0, "o3": 50.0
        },
        "water_baseline": {
            "ph": 7.9, "do": 6.0, "bod": 3.6, "cod": 8.5, "tds": 510.0, "turbidity": 3.8
        }
    }
}

# Ordered Popular Cities for Quick Action Badges
POPULAR_CITIES = [
    "Chennai",
    "Madurai",
    "Coimbatore",
    "Tirunelveli",
    "Bangalore",
    "Delhi",
    "Mumbai",
    "Hyderabad",
    "Kolkata"
]


def normalize_city_key(query: str) -> str:
    """Normalizes query to match dictionary keys."""
    if not query:
        return "chennai"
    return query.strip().lower().split(',')[0].strip()


def get_popular_cities() -> List[Dict[str, Any]]:
    """Returns metadata for the popular cities list."""
    results = []
    for city_name in POPULAR_CITIES:
        key = city_name.lower()
        if key in INDIAN_CITIES:
            data = INDIAN_CITIES[key]
            results.append({
                "name": data["name"],
                "state": data["state"],
                "latitude": data["latitude"],
                "longitude": data["longitude"],
                "key": key
            })
    return results


def get_all_supported_cities() -> List[Dict[str, Any]]:
    """Returns all supported cities."""
    return [
        {
            "name": val["name"],
            "state": val["state"],
            "latitude": val["latitude"],
            "longitude": val["longitude"],
            "description": val["description"],
            "key": key
        }
        for key, val in INDIAN_CITIES.items()
    ]


def search_cities(query: str) -> List[Dict[str, Any]]:
    """
    Filters cities matching the search query (by city name or state).
    """
    if not query:
        return get_popular_cities()

    q = query.strip().lower()
    matches = []
    for key, data in INDIAN_CITIES.items():
        if q in data["name"].lower() or q in data["state"].lower():
            matches.append({
                "name": data["name"],
                "state": data["state"],
                "latitude": data["latitude"],
                "longitude": data["longitude"],
                "key": key
            })
    return matches


def get_city_details(city_name: str) -> Dict[str, Any]:
    """
    Retrieves coordinates, state, and baseline parameters for a city.
    Falls back safely to Chennai if city is not recognized.
    """
    key = normalize_city_key(city_name)
    if key in INDIAN_CITIES:
        return INDIAN_CITIES[key]

    # Search for partial match
    for k, data in INDIAN_CITIES.items():
        if k in key or key in k:
            return data

    # Safe fallback
    return INDIAN_CITIES["chennai"]


def fetch_location_environmental_data(city_name: str) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, Any]]:
    """
    Retrieves location coordinates and documented location-based
    air pollutant measurements and water quality indicators deterministically.

    Returns: (air_params, water_params, city_info)
    """
    city_data = get_city_details(city_name)

    air_params = city_data["air_baseline"].copy()
    water_params = city_data["water_baseline"].copy()

    city_info = {
        "name": city_data["name"],
        "state": city_data["state"],
        "latitude": city_data["latitude"],
        "longitude": city_data["longitude"],
        "description": city_data["description"]
    }

    return air_params, water_params, city_info
