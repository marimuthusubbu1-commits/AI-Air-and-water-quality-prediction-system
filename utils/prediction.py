"""
Prediction Module
AI Based Air and Water Quality Prediction System

Provides inference services for Air and Water Quality category classification
using trained Scikit-learn Random Forest models.

Classification Scope:
- Categorizes current environmental parameters into standardized quality classes.
- Does NOT forecast future time-series conditions.
- Preserves strict feature order and unit parity with training pipeline.
- Handles missing or invalid input safely without fabricating predictions.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, 'models')
AIR_MODEL_PATH = os.path.join(MODELS_DIR, 'air_quality_model.pkl')
WATER_MODEL_PATH = os.path.join(MODELS_DIR, 'water_quality_model.pkl')
METADATA_PATH = os.path.join(MODELS_DIR, 'model_metadata.json')

_air_model = None
_water_model = None
_metadata = None

AIR_FEATURES = ['pm25', 'pm10', 'co', 'no2', 'so2', 'o3']
WATER_FEATURES = ['ph', 'do', 'bod', 'cod', 'tds', 'turbidity']


def extract_valid_confidence(model: Any, input_data: pd.DataFrame) -> Tuple[Optional[float], Dict[str, float]]:
    """
    Safely computes and validates classification probabilities and confidence score.
    Returns:
        (confidence_percentage, probabilities_dict)
    Rules:
    - Verifies model supports predict_proba and classes_.
    - Validates that outputs are numeric, finite, non-negative probabilities.
    - Handles scale differences (probability scale [0, 1] vs percentage scale [0, 100] vs unnormalized counts).
    - Guarantees confidence is strictly clamped to valid range [0.0, 100.0].
    - Returns confidence = None if the model cannot provide a mathematically valid probability distribution.
    - Does NOT invent synthetic confidence values or alter the model's classifications.
    """
    if not hasattr(model, 'predict_proba') or not hasattr(model, 'classes_'):
        return None, {}

    try:
        raw_probs = model.predict_proba(input_data)[0]
        classes = model.classes_
    except Exception:
        return None, {}

    if raw_probs is None or len(raw_probs) == 0:
        return None, {}

    clean_probs = []
    for p in raw_probs:
        try:
            val = float(p)
            if np.isnan(val) or np.isinf(val) or val < 0.0:
                return None, {}
            clean_probs.append(val)
        except (ValueError, TypeError):
            return None, {}

    total_sum = sum(clean_probs)
    if total_sum <= 0.0:
        return None, {}

    # Case 1: Standard probability scale [0.0, 1.0] (summing to ~1.0)
    if all(0.0 <= p <= 1.0 for p in clean_probs) and 0.95 <= total_sum <= 1.05:
        normalized = [p / total_sum for p in clean_probs]
        conf_pct = round(max(normalized) * 100.0, 1)
        prob_dict = {
            str(cls): round(p * 100.0, 1)
            for cls, p in zip(classes, normalized)
        }
    # Case 2: Already on percentage scale [0.0, 100.0] (summing to ~100.0)
    elif all(0.0 <= p <= 100.0 for p in clean_probs) and 95.0 <= total_sum <= 105.0:
        normalized = [p / total_sum for p in clean_probs]
        conf_pct = round(max(normalized) * 100.0, 1)
        prob_dict = {
            str(cls): round(p * 100.0, 1)
            for cls, p in zip(classes, normalized)
        }
    else:
        # Not a valid probability distribution: do NOT invent synthetic confidence
        return None, {}

    # Strictly ensure between 0% and 100%
    if not (0.0 <= conf_pct <= 100.0):
        return None, {}

    return conf_pct, prob_dict


def get_model_metadata() -> Dict[str, Any]:
    """
    Loads verified evaluation metrics and architecture metadata from model_metadata.json.
    """
    global _metadata
    if _metadata is None:
        if os.path.exists(METADATA_PATH):
            try:
                with open(METADATA_PATH, 'r', encoding='utf-8') as f:
                    _metadata = json.load(f)
            except Exception:
                _metadata = {}
        else:
            _metadata = {}
    return _metadata


def load_air_model():
    """
    Loads and caches the Air Quality Random Forest model. Auto-trains if absent.
    """
    global _air_model
    if _air_model is None:
        if not os.path.exists(AIR_MODEL_PATH):
            from train_models import train_models
            _air_model, _, _ = train_models()
        else:
            _air_model = joblib.load(AIR_MODEL_PATH)
    return _air_model


def load_water_model():
    """
    Loads and caches the Water Quality Random Forest model. Auto-trains if absent.
    """
    global _water_model
    if _water_model is None:
        if not os.path.exists(WATER_MODEL_PATH):
            from train_models import train_models
            _, _water_model, _ = train_models()
        else:
            _water_model = joblib.load(WATER_MODEL_PATH)
    return _water_model


def predict_air_quality(features: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Classifies Air Quality Category using the trained Random Forest model.

    Expected input units:
        pm25 (µg/m³), pm10 (µg/m³), co (mg/m³), no2 (µg/m³), so2 (µg/m³), o3 (µg/m³)
    """
    if not features or not isinstance(features, dict):
        return {
            "is_valid": False,
            "prediction": "Unavailable",
            "confidence": None,
            "probabilities": {},
            "error": "No air pollutant features provided for model inference."
        }

    # Verify presence and validity of required features
    row_values = []
    for f in AIR_FEATURES:
        val = features.get(f)
        if val is None:
            return {
                "is_valid": False,
                "prediction": "Unavailable",
                "confidence": None,
                "probabilities": {},
                "error": f"Missing required pollutant feature for model classification: {f.upper()}"
            }
        try:
            val_f = float(val)
        except (ValueError, TypeError):
            return {
                "is_valid": False,
                "prediction": "Unavailable",
                "confidence": None,
                "probabilities": {},
                "error": f"Invalid non-numeric value for {f.upper()}: {val}"
            }
        if val_f < 0:
            return {
                "is_valid": False,
                "prediction": "Invalid",
                "confidence": None,
                "probabilities": {},
                "error": f"Negative concentration not permitted for {f.upper()}: {val_f}"
            }
        row_values.append(val_f)

    try:
        model = load_air_model()
        input_data = pd.DataFrame([row_values], columns=AIR_FEATURES)

        prediction = model.predict(input_data)[0]
        confidence, prob_dict = extract_valid_confidence(model, input_data)

        return {
            "is_valid": True,
            "prediction": str(prediction),
            "confidence": confidence,
            "probabilities": prob_dict,
            "model_type": "Random Forest Quality Classifier",
            "features_used": AIR_FEATURES,
            "is_forecast": False,
            "description": "Category classification based on current parameter profile (does not forecast future conditions)."
        }
    except Exception as e:
        return {
            "is_valid": False,
            "prediction": "Error",
            "confidence": None,
            "probabilities": {},
            "error": f"Inference error in air quality model: {str(e)}"
        }


def predict_water_quality(features: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Classifies Water Quality Category using the trained Random Forest model.

    Expected input units:
        ph (0-14), do (mg/L), bod (mg/L), cod (mg/L), tds (mg/L), turbidity (NTU)
    """
    if not features or not isinstance(features, dict):
        return {
            "is_valid": False,
            "prediction": "Unavailable",
            "confidence": None,
            "probabilities": {},
            "error": "No water quality features provided for model inference."
        }

    # Verify presence and physical validity of required features
    row_values = []
    for f in WATER_FEATURES:
        val = features.get(f)
        if val is None:
            return {
                "is_valid": False,
                "prediction": "Unavailable",
                "confidence": None,
                "probabilities": {},
                "error": f"Missing required water quality feature for model classification: {f.upper()}"
            }
        try:
            val_f = float(val)
        except (ValueError, TypeError):
            return {
                "is_valid": False,
                "prediction": "Unavailable",
                "confidence": None,
                "probabilities": {},
                "error": f"Invalid non-numeric value for {f.upper()}: {val}"
            }

        if f == 'ph' and (val_f < 0.0 or val_f > 14.0):
            return {
                "is_valid": False,
                "prediction": "Invalid",
                "confidence": None,
                "probabilities": {},
                "error": f"Invalid pH value ({val_f}). pH must be between 0.0 and 14.0."
            }
        elif val_f < 0.0:
            return {
                "is_valid": False,
                "prediction": "Invalid",
                "confidence": None,
                "probabilities": {},
                "error": f"Negative value not permitted for {f.upper()}: {val_f}"
            }

        row_values.append(val_f)

    try:
        model = load_water_model()
        input_data = pd.DataFrame([row_values], columns=WATER_FEATURES)

        prediction = model.predict(input_data)[0]
        confidence, prob_dict = extract_valid_confidence(model, input_data)

        return {
            "is_valid": True,
            "prediction": str(prediction),
            "confidence": confidence,
            "probabilities": prob_dict,
            "model_type": "Random Forest Quality Classifier",
            "features_used": WATER_FEATURES,
            "is_forecast": False,
            "description": "Category classification based on current parameter profile (does not forecast future conditions)."
        }
    except Exception as e:
        return {
            "is_valid": False,
            "prediction": "Error",
            "confidence": None,
            "probabilities": {},
            "error": f"Inference error in water quality model: {str(e)}"
        }
