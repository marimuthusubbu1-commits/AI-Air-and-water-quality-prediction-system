"""
AQI Calculator Module
AI Based Air and Water Quality Prediction System

Standard Implemented:
United States Environmental Protection Agency (US EPA) Air Quality Index (AQI)
Codified in 40 CFR Part 58, Appendix G.

Calculates individual pollutant sub-indices using the piecewise linear interpolation formula:
    I_p = ((I_Hi - I_Lo) / (BP_Hi - BP_Lo)) * (C_p - BP_Lo) + I_Lo

Standard Breakpoint Units:
- PM2.5: µg/m³ (24-hour average)
- PM10:  µg/m³ (24-hour average)
- CO:    ppm (8-hour average) — converted from mg/m³: CO(ppm) = CO(mg/m³) / 1.145
- NO2:   ppb (1-hour average) — converted from µg/m³: NO2(ppb) = NO2(µg/m³) / 1.88
- SO2:   ppb (1-hour average) — converted from µg/m³: SO2(ppb) = SO2(µg/m³) / 2.62
- O3:    ppb (8-hour average) — converted from µg/m³: O3(ppb) = O3(µg/m³) / 1.96

(Conversion factors are derived at standard temperature and pressure: 25 °C, 101.325 kPa, V_m = 24.45 L/mol)
"""

import math
from typing import Dict, Any, Optional, Tuple

# Official US EPA Breakpoints Table: (BP_Lo, BP_Hi, I_Lo, I_Hi)
# Codified in 40 CFR Part 58, Appendix G, Table 2 & EPA Technical Assistance Document (EPA-454/B-18-007)
EPA_BREAKPOINTS = {
    'pm25': [
        (0.0, 12.0, 0, 50),
        (12.1, 35.4, 51, 100),
        (35.5, 55.4, 101, 150),
        (55.5, 150.4, 151, 200),
        (150.5, 250.4, 201, 300),
        (250.5, 350.4, 301, 400),
        (350.5, 500.4, 401, 500),
    ],
    'pm10': [
        (0.0, 54.0, 0, 50),
        (55.0, 154.0, 51, 100),
        (155.0, 254.0, 101, 150),
        (255.0, 354.0, 151, 200),
        (355.0, 424.0, 201, 300),
        (425.0, 504.0, 301, 400),
        (505.0, 604.0, 401, 500),
    ],
    'co': [
        (0.0, 4.4, 0, 50),
        (4.5, 9.4, 51, 100),
        (9.5, 12.4, 101, 150),
        (12.5, 15.4, 151, 200),
        (15.5, 30.4, 201, 300),
        (30.5, 40.4, 301, 400),
        (40.5, 50.4, 401, 500),
    ],
    'no2': [
        (0.0, 53.0, 0, 50),
        (54.0, 100.0, 51, 100),
        (101.0, 360.0, 101, 150),
        (361.0, 649.0, 151, 200),
        (650.0, 1249.0, 201, 300),
        (1250.0, 1649.0, 301, 400),
        (1650.0, 2049.0, 401, 500),
    ],
    'so2': [
        (0.0, 35.0, 0, 50),
        (36.0, 75.0, 51, 100),
        (76.0, 185.0, 101, 150),
        (186.0, 304.0, 151, 200),
        (305.0, 604.0, 201, 300),
        (605.0, 804.0, 301, 400),
        (805.0, 1004.0, 401, 500),
    ],
    'o3': [
        # 8-Hour Ozone Breakpoints (ppb): Defines AQI 0 - 300
        (0.0, 54.0, 0, 50),
        (55.0, 70.0, 51, 100),
        (71.0, 85.0, 101, 150),
        (86.0, 105.0, 151, 200),
        (106.0, 200.0, 201, 300),
    ],
    'o3_1hr': [
        # 1-Hour Ozone Breakpoints (ppb): Defines AQI 101 - 500 (Footnote 2 of 40 CFR Part 58 App G)
        (125.0, 164.0, 101, 150),
        (165.0, 204.0, 151, 200),
        (205.0, 404.0, 201, 300),
        (405.0, 504.0, 301, 400),
        (505.0, 604.0, 401, 500),
    ]
}

EPA_AVERAGING_PERIODS = {
    'pm25': '24-hour average (EPA 40 CFR Part 58)',
    'pm10': '24-hour average (EPA 40 CFR Part 58)',
    'co': '8-hour average (EPA 40 CFR Part 58)',
    'no2': '1-hour average (EPA 40 CFR Part 58)',
    'so2': '1-hour average for AQI <= 200 (EPA 40 CFR Part 58)',
    'o3': '8-hour average for AQI <= 300; 1-hour average for AQI >= 101 / higher'
}

POLLUTANT_DISPLAY_NAMES = {
    'pm25': 'PM2.5 (Fine Particulate Matter)',
    'pm10': 'PM10 (Respirable Particulate Matter)',
    'co': 'Carbon Monoxide (CO)',
    'no2': 'Nitrogen Dioxide (NO2)',
    'so2': 'Sulfur Dioxide (SO2)',
    'o3': 'Ozone (O3)'
}


def epa_truncate(val: float, decimals: int) -> float:
    """
    Truncates a floating-point number towards zero to the specified number of decimal places,
    in strict compliance with EPA 40 CFR Part 58, Appendix G, Section 12 (Truncation Rules).
    """
    if val <= 0.0:
        return 0.0
    factor = 10 ** decimals
    return math.floor(val * factor + 1e-9) / factor


def epa_round(val: float) -> int:
    """
    Rounds a floating-point sub-index or AQI value to the nearest integer
    using standard arithmetic round-half-up (in strict compliance with EPA-454/B-18-007, Section 4).
    """
    if val <= 0.0:
        return 0
    return int(math.floor(val + 0.5))


def convert_to_epa_unit(pollutant: str, raw_value: float, is_co_mg: bool = True) -> float:
    """
    Converts incoming physical concentrations into the native EPA breakpoint units
    applying official EPA truncation rules (40 CFR Part 58, Appendix G, Section 12).
    - PM2.5: µg/m³ (24-hr average), truncated to 0.1 µg/m³
    - PM10: µg/m³ (24-hr average), truncated to integer (1 µg/m³)
    - CO: ppm (8-hr average), converted from mg/m³ (Vm = 24.45 L/mol, MW = 28.01), truncated to 0.1 ppm
    - NO2: ppb (1-hr average), converted from µg/m³ (Vm = 24.45 L/mol, MW = 46.01), truncated to integer ppb
    - SO2: ppb (1-hr average), converted from µg/m³ (Vm = 24.45 L/mol, MW = 64.07), truncated to integer ppb
    - O3: ppb (8-hr / 1-hr), converted from µg/m³ (Vm = 24.45 L/mol, MW = 48.00), truncated to 3 decimal ppm (integer ppb)
    """
    key = pollutant.lower().replace('.', '')
    if raw_value < 0:
        return 0.0

    if key == 'pm25':
        return epa_truncate(raw_value, 1)
    elif key == 'pm10':
        return float(math.floor(raw_value + 1e-9))
    elif key == 'co':
        # mg/m³ to ppm at STP (25 °C, 101.325 kPa, Vm = 24.45 L/mol, MW = 28.01)
        # Factor: 24.45 / 28.01 = 0.8729 ppm per mg/m³
        ppm = (raw_value * 24.45) / 28.01 if is_co_mg else raw_value
        return epa_truncate(ppm, 1)
    elif key == 'no2':
        # µg/m³ to ppb (MW = 46.01, factor = 24.45 / 46.01 = 0.5314)
        ppb = (raw_value * 24.45) / 46.01
        return float(math.floor(ppb + 1e-9))
    elif key == 'so2':
        # µg/m³ to ppb (MW = 64.07, factor = 24.45 / 64.07 = 0.3816)
        ppb = (raw_value * 24.45) / 64.07
        return float(math.floor(ppb + 1e-9))
    elif key == 'o3':
        # µg/m³ to ppm at STP, truncated to 3 decimal places per EPA rules, then expressed in equivalent ppb
        # Factor: 24.45 / 48000 = 0.000509375 ppm per µg/m³
        ppm = (raw_value * 24.45) / 48000.0
        trunc_ppm = epa_truncate(ppm, 3)
        return float(round(trunc_ppm * 1000.0))
    return raw_value


def _interpolate_breakpoint(ranges: list, conc: float) -> Optional[float]:
    """
    Applies the official EPA linear interpolation formula:
    I = ((I_high - I_low) / (BP_high - BP_low)) * (C - BP_low) + I_low
    Returns continuous unrounded sub-index to avoid premature rounding artifacts.
    """
    for bp_low, bp_high, i_low, i_high in ranges:
        if bp_low <= conc <= bp_high:
            sub_index = ((i_high - i_low) / (bp_high - bp_low)) * (conc - bp_low) + i_low
            return sub_index

    if conc > ranges[-1][1]:
        bp_low, bp_high, i_low, i_high = ranges[-1]
        slope = (i_high - i_low) / (bp_high - bp_low)
        return min(500.0, i_high + slope * (conc - bp_high))

    return 0.0


def calculate_sub_index(pollutant: str, concentration_in_epa_unit: float) -> Optional[float]:
    """
    Calculates the individual sub-index for a given pollutant using the EPA formula.
    For Ozone, incorporates both 8-hour and 1-hour standards per 40 CFR Part 58 Table 2.
    """
    if concentration_in_epa_unit < 0:
        return None

    key = pollutant.lower().replace('.', '')
    ranges = EPA_BREAKPOINTS.get(key)
    if not ranges:
        return None

    conc = concentration_in_epa_unit

    if key == 'o3':
        # Compute 8-hour sub-index
        sub_8hr = _interpolate_breakpoint(EPA_BREAKPOINTS['o3'], conc)
        # Check 1-hour ozone table if concentration reaches 1-hr threshold (>= 125 ppb)
        sub_1hr = None
        if conc >= 125.0:
            sub_1hr = _interpolate_breakpoint(EPA_BREAKPOINTS['o3_1hr'], conc)

        if sub_1hr is not None and sub_8hr is not None:
            return max(sub_8hr, sub_1hr)
        elif sub_8hr is not None:
            return sub_8hr
        return sub_1hr

    return _interpolate_breakpoint(ranges, conc)



def get_aqi_category(aqi: float) -> str:
    """
    Maps AQI value to the official US EPA AQI category.
    """
    if aqi <= 50:
        return "Good"
    elif aqi <= 100:
        return "Moderate"
    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    elif aqi <= 200:
        return "Unhealthy"
    elif aqi <= 300:
        return "Very Unhealthy"
    else:
        return "Hazardous"


def get_health_recommendation(category: str) -> str:
    """
    Provides health guidance aligned with EPA AQI health advisories.
    """
    recommendations = {
        "Good": "Air quality is considered satisfactory, and air pollution poses little or no risk. Enjoy outdoor activities!",
        "Moderate": "Air quality is acceptable; however, unusually sensitive individuals should consider limiting prolonged outdoor exertion.",
        "Unhealthy for Sensitive Groups": "Members of sensitive groups (people with heart or lung disease, elderly, children) should reduce prolonged outdoor exertion.",
        "Unhealthy": "Everyone may begin to experience health effects; members of sensitive groups may experience more serious effects. Avoid prolonged outdoor exertion.",
        "Very Unhealthy": "Health alert: The risk of health effects is increased for everyone. Active children and adults should avoid all outdoor exertion.",
        "Hazardous": "Health warning of emergency conditions: The entire population is likely to be affected. Remain indoors and keep windows closed."
    }
    return recommendations.get(category, "Monitor local environmental advisories.")


def get_aqi_alert(aqi: float) -> Dict[str, Any]:
    """
    Generates system warning alerts based on AQI value.
    """
    if aqi > 300:
        return {
            "level": "danger",
            "title": "Danger: Hazardous Air Quality",
            "message": "Danger: Hazardous air quality detected. Emergency precautions required.",
            "is_alert": True
        }
    elif aqi > 150:
        return {
            "level": "warning",
            "title": "Warning: Unhealthy Pollution Level",
            "message": "Warning: Air pollution level is unhealthy. Avoid prolonged outdoor exposure.",
            "is_alert": True
        }
    elif aqi > 100:
        return {
            "level": "info",
            "title": "Caution: Sensitive Groups At Risk",
            "message": "Air quality is unhealthy for sensitive individuals. Consider limiting outdoor activities.",
            "is_alert": False
        }
    else:
        return {
            "level": "success",
            "title": "Air Quality Acceptable",
            "message": "Air quality complies with clean air baseline thresholds.",
            "is_alert": False
        }


def calculate_aqi(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculates overall AQI, individual sub-indices, dominant pollutant,
    category, health recommendation, and warning alert using US EPA standard.

    params: dict with keys 'pm25', 'pm10', 'co', 'no2', 'so2', 'o3'
            concentrations in:
            - pm25, pm10: µg/m³
            - co: mg/m³
            - no2, so2, o3: µg/m³
    """
    if not params or not isinstance(params, dict):
        return {
            "is_valid": False,
            "aqi": None,
            "category": "Unavailable",
            "error": "No pollutant parameters provided for AQI calculation."
        }

    raw_sub_indices = {}
    sub_indices = {}
    epa_concentrations = {}
    cleaned_params = {}

    pollutant_keys = ['pm25', 'pm10', 'co', 'no2', 'so2', 'o3']

    for key in pollutant_keys:
        val = params.get(key)
        if val is None:
            continue
        try:
            val_f = float(val)
        except (ValueError, TypeError):
            continue

        if val_f < 0:
            return {
                "is_valid": False,
                "aqi": None,
                "category": "Invalid",
                "error": f"Negative concentration not permitted for {key.upper()}: {val_f}"
            }

        cleaned_params[key] = val_f
        # Convert to native EPA breakpoint units
        epa_conc = convert_to_epa_unit(key, val_f, is_co_mg=True)
        epa_concentrations[key] = epa_conc

        sub_idx = calculate_sub_index(key, epa_conc)
        if sub_idx is not None:
            raw_sub_indices[key] = sub_idx
            sub_indices[key] = round(sub_idx, 1)

    # Handle missing/empty data safely - do NOT silently produce 0
    if not raw_sub_indices:
        return {
            "is_valid": False,
            "aqi": None,
            "category": "Unavailable",
            "error": "No valid criteria pollutant concentrations available to compute AQI."
        }

    # Overall AQI is the maximum of all valid sub-indices rounded per EPA standard
    dominant_key = max(raw_sub_indices, key=lambda k: raw_sub_indices[k])
    aqi_value = epa_round(raw_sub_indices[dominant_key])

    category = get_aqi_category(aqi_value)
    recommendation = get_health_recommendation(category)
    alert = get_aqi_alert(aqi_value)

    color_map = {
        "Good": "#10b981",                           # Green
        "Moderate": "#f59e0b",                       # Amber
        "Unhealthy for Sensitive Groups": "#f97316", # Orange
        "Unhealthy": "#ef4444",                      # Red
        "Very Unhealthy": "#8b5cf6",                 # Purple
        "Hazardous": "#9f1239"                       # Maroon
    }

    return {
        "is_valid": True,
        "aqi": aqi_value,
        "category": category,
        "standard": "US EPA Air Quality Index (40 CFR Part 58, Appendix G)",
        "dominant_pollutant": POLLUTANT_DISPLAY_NAMES.get(dominant_key, dominant_key),
        "dominant_key": dominant_key,
        "sub_indices": sub_indices,
        "epa_concentrations": epa_concentrations,
        "averaging_periods": EPA_AVERAGING_PERIODS,
        "recommendation": recommendation,
        "alert": alert,
        "color": color_map.get(category, "#10b981"),
        "params": cleaned_params
    }
