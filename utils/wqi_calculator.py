"""
WQI Calculator Module
AI Based Air and Water Quality Prediction System

Standard Implemented:
Weighted Arithmetic Water Quality Index (WA-WQI) Method
(Brown, McClelland, Deininger, & Tozer, 1970; CPCB / WHO Guidelines).

Calculates water quality ratings for 6 standard physical-chemical parameters:
- pH Level: Permissible 6.5 - 8.5 (Ideal: 7.0, tolerance: 1.5)
- Dissolved Oxygen (DO): Standard min 5.0 mg/L (Ideal: 14.6 mg/L saturation)
- Biochemical Oxygen Demand (BOD): Standard 5.0 mg/L (Ideal: 0.0 mg/L)
- Chemical Oxygen Demand (COD): Standard 10.0 mg/L (Ideal: 0.0 mg/L)
- Total Dissolved Solids (TDS): Standard 500.0 mg/L (Ideal: 0.0 mg/L)
- Turbidity: Standard 5.0 NTU (Ideal: 0.0 NTU)

Formula:
    q_i = |(V_i - V_ideal) / (S_i - V_ideal)| * 100
    WQI = Sum(q_i * W_i) / Sum(W_i)

Handles missing parameters and invalid values safely:
- Rejects impossible pH values outside 0.0 - 14.0.
- Rejects negative concentrations.
- Requires minimum critical indicators (pH, DO) to prevent producing deceptive indices from incomplete data.
- Dynamically re-normalizes parameter weights if a valid subset of parameters is evaluated.
"""

from typing import Dict, Any, Optional

# Standard Unit Weights (Sum = 1.00)
BASE_WEIGHTS = {
    'ph': 0.15,
    'do': 0.20,
    'bod': 0.20,
    'cod': 0.15,
    'tds': 0.15,
    'turbidity': 0.15
}

# Permissible and Ideal Standards (CPCB / WHO Guidelines)
STANDARDS = {
    'ph': {'ideal': 7.0, 'standard': 8.5, 'tolerance': 1.5, 'unit': 'pH units (0-14)'},
    'do': {'ideal': 14.6, 'standard': 5.0, 'unit': 'mg/L'},
    'bod': {'ideal': 0.0, 'standard': 5.0, 'unit': 'mg/L'},
    'cod': {'ideal': 0.0, 'standard': 10.0, 'unit': 'mg/L'},
    'tds': {'ideal': 0.0, 'standard': 500.0, 'unit': 'mg/L'},
    'turbidity': {'ideal': 0.0, 'standard': 5.0, 'unit': 'NTU'}
}

PARAMETER_NAMES = {
    'ph': 'pH Level',
    'do': 'Dissolved Oxygen (DO, mg/L)',
    'bod': 'Biochemical Oxygen Demand (BOD, mg/L)',
    'cod': 'Chemical Oxygen Demand (COD, mg/L)',
    'tds': 'Total Dissolved Solids (TDS, mg/L)',
    'turbidity': 'Turbidity (NTU)'
}


def calculate_quality_score(param: str, value: float) -> Optional[float]:
    """
    Computes quality rating (q_i) for a given parameter.
    Returns None if value is physically invalid.
    """
    if param == 'ph':
        if value < 0.0 or value > 14.0:
            return None  # Physically invalid pH
        # pH deviates from neutral 7.0 towards acidic or basic limit (6.5 to 8.5)
        diff = abs(value - 7.0)
        return round((diff / 1.5) * 100.0, 2)

    if value < 0.0:
        return None  # Concentrations cannot be negative

    if param == 'do':
        # Dissolved Oxygen: higher is better; saturation limit is 14.6 mg/L
        ideal = 14.6
        standard = 5.0
        if value >= ideal:
            return 0.0
        score = ((ideal - value) / (ideal - standard)) * 100.0
        return max(0.0, round(score, 2))

    elif param == 'bod':
        return round((value / 5.0) * 100.0, 2)

    elif param == 'cod':
        return round((value / 10.0) * 100.0, 2)

    elif param == 'tds':
        return round((value / 500.0) * 100.0, 2)

    elif param == 'turbidity':
        return round((value / 5.0) * 100.0, 2)

    return None


def get_wqi_category(wqi: float) -> str:
    """
    Categorizes WQI score based on Weighted Arithmetic Index standards:
    0 - 25: Excellent
    26 - 50: Good
    51 - 75: Poor
    76 - 100: Very Poor
    > 100: Unsuitable for Drinking
    """
    if wqi <= 25.0:
        return "Excellent"
    elif wqi <= 50.0:
        return "Good"
    elif wqi <= 75.0:
        return "Poor"
    elif wqi <= 100.0:
        return "Very Poor"
    else:
        return "Unsuitable for Drinking"


def get_water_recommendation(category: str) -> str:
    """
    Returns safety, purification, and usage advice for water quality categories.
    """
    recommendations = {
        "Excellent": "Pristine water quality. Suitable for drinking, domestic use, recreation, and aquatic ecosystems without prior treatment.",
        "Good": "Good water quality. Safe for human consumption after standard filtration and disinfection (chlorination/boiling).",
        "Poor": "Polluted water quality. Requires advanced multi-stage purification, coagulation, filtration, and disinfection before drinking.",
        "Very Poor": "Heavily polluted water. Unsafe for drinking or domestic contact. Suitable only for controlled industrial or irrigation use after treatment.",
        "Unsuitable for Drinking": "Severely degraded water. Completely unfit for human consumption, agriculture, or domestic use. Urgent remediation required."
    }
    return recommendations.get(category, "Analyze parameters further before consumption.")


def get_wqi_alert(category: str, wqi: float) -> Dict[str, Any]:
    """
    Generates required safety warning alerts based on WQI category.
    """
    if category in ["Very Poor", "Unsuitable for Drinking"]:
        return {
            "level": "danger",
            "title": "Danger: Water Unsafe",
            "message": "Danger: Water may be unsafe for drinking.",
            "is_alert": True
        }
    elif category == "Poor":
        return {
            "level": "warning",
            "title": "Warning: Water Quality Poor",
            "message": "Warning: Water quality is poor. Treatment is recommended.",
            "is_alert": True
        }
    else:
        return {
            "level": "success",
            "title": "Water Quality Safe",
            "message": "Water parameters comply with safe drinking standards.",
            "is_alert": False
        }


def calculate_wqi(params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculates overall WQI using Weighted Arithmetic method:
    WQI = Sum(Weight * Quality Score) / Sum(Weights)

    params: dict with keys 'ph', 'do', 'bod', 'cod', 'tds', 'turbidity'
    """
    if not params or not isinstance(params, dict):
        return {
            "is_valid": False,
            "wqi": None,
            "category": "Unavailable",
            "error": "No water quality parameters provided."
        }

    cleaned_params = {}
    quality_scores = {}
    active_weights = {}

    expected_keys = ['ph', 'do', 'bod', 'cod', 'tds', 'turbidity']

    for key in expected_keys:
        val = params.get(key)
        if val is None:
            continue
        try:
            val_f = float(val)
        except (ValueError, TypeError):
            continue

        q_score = calculate_quality_score(key, val_f)
        if q_score is None:
            # Physical validation failure
            if key == 'ph':
                return {
                    "is_valid": False,
                    "wqi": None,
                    "category": "Invalid",
                    "error": f"Invalid pH value ({val_f}). pH must be between 0.0 and 14.0."
                }
            else:
                return {
                    "is_valid": False,
                    "wqi": None,
                    "category": "Invalid",
                    "error": f"Negative value not permitted for {key.upper()}: {val_f}"
                }

        cleaned_params[key] = val_f
        quality_scores[key] = q_score
        active_weights[key] = BASE_WEIGHTS[key]

    # Check minimum required parameters
    # Critical indicators (pH and DO) must be present, and at least 3 parameters total
    if len(cleaned_params) < 3 or 'ph' not in cleaned_params or 'do' not in cleaned_params:
        missing = [k for k in expected_keys if k not in cleaned_params]
        return {
            "is_valid": False,
            "wqi": None,
            "category": "Unavailable",
            "error": (
                f"Insufficient parameters to compute reliable WQI. Both pH and Dissolved Oxygen (DO), "
                f"along with at least one organic indicator are required. Missing: {', '.join(missing)}."
            )
        }

    # Dynamically normalize weights so they sum to 1.00
    sum_weights = sum(active_weights.values())
    normalized_weights = {k: round(w / sum_weights, 4) for k, w in active_weights.items()}

    weighted_scores = {}
    for key, q_score in quality_scores.items():
        weighted_scores[key] = round(q_score * normalized_weights[key], 2)

    total_wqi = round(sum(weighted_scores.values()), 1)
    category = get_wqi_category(total_wqi)
    recommendation = get_water_recommendation(category)
    alert = get_wqi_alert(category, total_wqi)

    color_map = {
        "Excellent": "#38BDF8",                 # Sky Blue
        "Good": "#4ADE80",                      # Emerald
        "Poor": "#fbbf24",                      # Amber
        "Very Poor": "#fb923c",                 # Orange
        "Unsuitable for Drinking": "#f87171"    # Red
    }

    is_complete = len(cleaned_params) == len(expected_keys)

    return {
        "is_valid": True,
        "is_complete": is_complete,
        "wqi": total_wqi,
        "category": category,
        "standard": "Weighted Arithmetic Water Quality Index (Brown et al., 1970; CPCB/WHO)",
        "recommendation": recommendation,
        "alert": alert,
        "color": color_map.get(category, "#38BDF8"),
        "quality_scores": quality_scores,
        "weighted_scores": weighted_scores,
        "weights": normalized_weights,
        "params": cleaned_params
    }
