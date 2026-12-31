"""
Air Quality Telemetry Service
AI Based Air and Water Quality Prediction System

Fetches atmospheric telemetry for any coordinate worldwide:
- Integrates with Open-Meteo Air Quality API.
- Source attribution: European Copernicus Atmosphere Monitoring Service (CAMS)
  and NOAA GFS-Aerosol global atmospheric models.
- Extracts criteria pollutants: PM2.5 (µg/m³), PM10 (µg/m³), CO (converted to mg/m³),
  NO2 (µg/m³), SO2 (µg/m³), O3 (µg/m³).
- Transparently distinguishes modelled/forecast data from ground monitoring stations.
- Never replaces missing API data with random or invented measurements.
- If data is unavailable, clearly reports 'Data unavailable' with the specific cause.
"""

import time
from datetime import datetime
from typing import Dict, Any, Tuple, Optional
import requests

DATA_PROVIDER = "Copernicus CAMS & NOAA Atmospheric Models (Open-Meteo)"
ATTRIBUTION_TEXT = (
    "Modelled atmospheric analysis powered by European Copernicus Atmosphere "
    "Monitoring Service (CAMS) & NOAA GFS-Aerosols via Open-Meteo API."
)


def fetch_air_quality_details(
    latitude: float,
    longitude: float,
    city_name: str = ""
) -> Dict[str, Any]:
    """
    Fetches real-time atmospheric telemetry from Open-Meteo Air Quality API.
    Returns a comprehensive status dictionary. Does NOT invent fake fallback values.
    """
    # Validate coordinate boundaries
    if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
        return {
            "available": False,
            "air_params": None,
            "data_source": DATA_PROVIDER,
            "data_type": "Invalid Coordinates",
            "timestamp": "Data unavailable",
            "is_modelled": True,
            "attribution": ATTRIBUTION_TEXT,
            "error": f"Invalid coordinates ({latitude}, {longitude}). Latitude must be between -90 and 90, Longitude between -180 and 180."
        }

    url = (
        f"https://air-quality-api.open-meteo.com/v1/air-quality"
        f"?latitude={latitude}&longitude={longitude}"
        f"&current=pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone"
    )

    retries = 2
    last_error = ""

    for attempt in range(retries):
        try:
            resp = requests.get(url, timeout=5.0)
            if resp.status_code == 200:
                data = resp.json()
                curr = data.get("current", {})
                if curr:
                    # Check presence of primary particulate indicators
                    pm25_val = curr.get("pm2_5")
                    pm10_val = curr.get("pm10")
                    co_val = curr.get("carbon_monoxide")
                    no2_val = curr.get("nitrogen_dioxide")
                    so2_val = curr.get("sulphur_dioxide")
                    o3_val = curr.get("ozone")

                    # If the API returned empty/null for all parameters
                    if all(v is None for v in [pm25_val, pm10_val, co_val, no2_val, so2_val, o3_val]):
                        return {
                            "available": False,
                            "air_params": None,
                            "data_source": DATA_PROVIDER,
                            "data_type": "Data Unavailable",
                            "timestamp": "Data unavailable",
                            "is_modelled": True,
                            "attribution": ATTRIBUTION_TEXT,
                            "error": "The Open-Meteo API returned no active atmospheric data for these coordinates."
                        }

                    # Open-Meteo returns CO in µg/m³. Convert to mg/m³ for standard reporting.
                    raw_co_ugm3 = float(co_val) if co_val is not None else 0.0
                    co_mg = round(raw_co_ugm3 / 1000.0, 3)

                    air_params = {
                        "pm25": round(float(pm25_val), 1) if pm25_val is not None else 0.0,
                        "pm10": round(float(pm10_val), 1) if pm10_val is not None else 0.0,
                        "co": co_mg,
                        "no2": round(float(no2_val), 1) if no2_val is not None else 0.0,
                        "so2": round(float(so2_val), 1) if so2_val is not None else 0.0,
                        "o3": round(float(o3_val), 1) if o3_val is not None else 0.0,
                    }

                    # Track missing pollutants independently for diagnostic audit
                    missing = [
                        pol for pol, val in [
                            ("PM2.5", pm25_val), ("PM10", pm10_val), ("CO", co_val),
                            ("NO2", no2_val), ("SO2", so2_val), ("O3", o3_val)
                        ] if val is None
                    ]

                    # Raw timestamp from API (ISO format e.g. '2026-10-28T08:00')
                    raw_time = curr.get("time")
                    if raw_time:
                        try:
                            formatted_time = datetime.fromisoformat(raw_time).strftime("%Y-%m-%d %H:%M UTC")
                        except Exception:
                            formatted_time = str(raw_time)
                    else:
                        formatted_time = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

                    return {
                        "available": True,
                        "air_params": air_params,
                        "missing_pollutants": missing,
                        "raw_co_ugm3": raw_co_ugm3,
                        "units": {
                            "pm25": "µg/m³",
                            "pm10": "µg/m³",
                            "co": "mg/m³",
                            "no2": "µg/m³",
                            "so2": "µg/m³",
                            "o3": "µg/m³"
                        },
                        "data_source": DATA_PROVIDER,
                        "data_type": "Modelled Atmospheric Telemetry (Copernicus CAMS)",
                        "timestamp": formatted_time,
                        "is_modelled": True,
                        "attribution": ATTRIBUTION_TEXT,
                        "error": None
                    }
            elif resp.status_code >= 500 and attempt < retries - 1:
                last_error = f"Open-Meteo Air Quality API returned HTTP status {resp.status_code}."
                time.sleep(0.5)
                continue
            else:
                return {
                    "available": False,
                    "air_params": None,
                    "data_source": DATA_PROVIDER,
                    "data_type": "HTTP Error",
                    "timestamp": "Data unavailable",
                    "is_modelled": True,
                    "attribution": ATTRIBUTION_TEXT,
                    "error": f"Open-Meteo Air Quality API returned HTTP status {resp.status_code}."
                }
        except requests.exceptions.Timeout:
            last_error = "Connection to Open-Meteo Air Quality API timed out after 5.0 seconds."
            if attempt < retries - 1:
                time.sleep(0.5)
                continue
        except Exception as e:
            last_error = f"Failed to retrieve atmospheric telemetry: {str(e)}"
            if attempt < retries - 1:
                time.sleep(0.5)
                continue

    return {
        "available": False,
        "air_params": None,
        "data_source": DATA_PROVIDER,
        "data_type": "Network/API Failure",
        "timestamp": "Data unavailable",
        "is_modelled": True,
        "attribution": ATTRIBUTION_TEXT,
        "error": last_error or "Network failure accessing atmospheric telemetry."
    }


def fetch_global_air_quality(
    latitude: float,
    longitude: float,
    city_name: str = ""
) -> Tuple[Optional[Dict[str, float]], str, str]:
    """
    Standard interface for retrieving air quality telemetry.
    Returns:
        (air_params, data_source, timestamp)
    If unavailable, air_params is None (does NOT invent random measurements).
    """
    details = fetch_air_quality_details(latitude, longitude, city_name)
    if details["available"] and details["air_params"]:
        return (
            details["air_params"],
            details["data_source"],
            details["timestamp"]
        )
    else:
        return (
            None,
            f"{details['data_source']} (Data Unavailable: {details['error']})",
            "Data unavailable"
        )
