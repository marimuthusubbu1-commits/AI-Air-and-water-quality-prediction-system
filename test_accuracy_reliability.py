"""
Accuracy and Reliability Test Suite
AI Based Air and Water Quality Prediction System

Verifies:
1. US EPA AQI standard formula (40 CFR Part 58), STP unit conversions, and breakpoints.
2. Weighted Arithmetic WQI standard (Brown et al., CPCB/WHO) and dynamic weight re-normalization.
3. Parameter boundary validation (rejecting negative values, pH outside 0-14, missing data handling).
4. Open-Meteo Air API handling and network failure resilience (no random fallback data).
5. Water Service verified station registry vs. unmonitored locations (no synthetic trigonometric values).
6. Random Forest inference consistency, feature parity, and model metadata verification.
7. Database de-duplication and provenance logging.
"""

import sys
import unittest
import json
import os
from unittest.mock import patch, MagicMock

# Configure utf-8 encoding for Windows terminals
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from utils.aqi_calculator import calculate_aqi, calculate_sub_index, convert_to_epa_unit
from utils.wqi_calculator import calculate_wqi, STANDARDS, BASE_WEIGHTS
from utils.air_service import fetch_global_air_quality
from utils.water_service import get_location_water_quality
from utils.prediction import predict_air_quality, predict_water_quality, get_model_metadata
from utils.database import insert_air_record, insert_water_record, get_db_connection


class TestAQICalculationStandard(unittest.TestCase):
    """Test US EPA AQI calculation standard and unit conversions"""

    def test_unit_conversions_stp(self):
        # 1.0 mg/m3 CO at STP (25 deg C, 1 atm) converts to 0.8 ppm (truncated to 0.1 ppm per EPA)
        ppm_co = convert_to_epa_unit("co", 1.0, is_co_mg=True)
        self.assertAlmostEqual(ppm_co, 0.8, places=1)

        # 100 ug/m3 NO2 at STP (M = 46.01) -> 53 ppb (integer truncated per EPA)
        ppb_no2 = convert_to_epa_unit("no2", 100.0)
        self.assertEqual(ppb_no2, 53.0)

        # 50 ug/m3 SO2 at STP (M = 64.07) -> 19 ppb (integer truncated per EPA)
        ppb_so2 = convert_to_epa_unit("so2", 50.0)
        self.assertEqual(ppb_so2, 19.0)

    def test_epa_reference_inputs(self):
        """Tests exact reference examples from EPA Technical Assistance Document (EPA-454/B-18-007)"""
        # EPA Ref PM2.5 = 35.9 µg/m³ -> AQI 102
        res_pm25 = calculate_aqi({"pm25": 35.9})
        self.assertEqual(res_pm25["aqi"], 102)

        # EPA Ref PM10 = 65 µg/m³ -> AQI 56
        res_pm10 = calculate_aqi({"pm10": 65.0})
        self.assertEqual(res_pm10["aqi"], 56)

        # EPA Ref CO = 8.4 ppm -> AQI 90
        res_co = calculate_sub_index("co", 8.4)
        self.assertEqual(res_co, 90.0)

        # EPA Ref SO2 = 42 ppb -> AQI 59
        res_so2 = calculate_sub_index("so2", 42.0)
        self.assertEqual(round(res_so2), 59)

        # EPA Ref NO2 = 53 ppb -> AQI 50
        res_no2 = calculate_sub_index("no2", 53.0)
        self.assertEqual(res_no2, 50.0)

        # EPA Ref O3 (8-hr) = 87 ppb (0.087 ppm) -> AQI 154
        res_o3 = calculate_sub_index("o3", 87.0)
        self.assertEqual(round(res_o3), 154)

    def test_location_aqi_audit_kalugumalai(self):
        """Audits AQI calculation for Kalugumalai telemetry; verifies EPA truncated AQI 93 instead of un-truncated 97"""
        params = {"pm25": 21.1, "pm10": 24.0, "co": 0.26, "no2": 1.5, "so2": 3.1, "o3": 135.0}
        res = calculate_aqi(params)
        self.assertTrue(res["is_valid"])
        # With EPA 3-decimal ppm truncation (135.0 µg/m³ -> 0.068 ppm / 68 ppb):
        self.assertEqual(res["epa_concentrations"]["o3"], 68.0)
        self.assertEqual(res["aqi"], 93)
        self.assertEqual(res["category"], "Moderate")
        self.assertIn("Ozone", res["dominant_pollutant"])
        self.assertIn("averaging_periods", res)

    def test_pm25_epa_breakpoints(self):
        # EPA PM2.5 Breakpoints:
        # 0.0 - 12.0 -> AQI 0 - 50 (Good)
        # 12.1 - 35.4 -> AQI 51 - 100 (Moderate)
        # 35.5 - 55.4 -> AQI 101 - 150 (USG)
        # 55.5 - 150.4 -> AQI 151 - 200 (Unhealthy)
        res_good = calculate_aqi({"pm25": 12.0})
        self.assertTrue(res_good["is_valid"])
        self.assertEqual(res_good["aqi"], 50)
        self.assertEqual(res_good["category"], "Good")

        res_mod = calculate_aqi({"pm25": 35.4})
        self.assertEqual(res_mod["aqi"], 100)
        self.assertEqual(res_mod["category"], "Moderate")

        res_usg = calculate_aqi({"pm25": 55.4})
        self.assertEqual(res_usg["aqi"], 150)
        self.assertEqual(res_usg["category"], "Unhealthy for Sensitive Groups")

    def test_overall_aqi_governed_by_critical_pollutant(self):
        # Highest sub-index determines AQI
        params = {
            "pm25": 10.0,   # Sub-index ~42 (Good)
            "pm10": 200.0,  # Sub-index ~123 (USG)
            "co": 1.0,      # Low
            "no2": 20.0,    # Low
            "so2": 5.0,     # Low
            "o3": 30.0      # Low
        }
        res = calculate_aqi(params)
        self.assertTrue(res["is_valid"])
        self.assertIn("PM10", res["dominant_pollutant"])
        self.assertGreaterEqual(res["aqi"], 100)
        self.assertEqual(res["category"], "Unhealthy for Sensitive Groups")

    def test_invalid_and_negative_inputs(self):
        # Negative concentration must be rejected
        res_neg = calculate_aqi({"pm25": -15.0})
        self.assertFalse(res_neg["is_valid"])
        self.assertIn("Negative concentration", res_neg["error"])

        # Empty/missing parameters must not calculate silent zero
        res_empty = calculate_aqi({})
        self.assertFalse(res_empty["is_valid"])
        self.assertIn("No pollutant parameters provided", res_empty["error"])

        res_none = calculate_aqi(None)
        self.assertFalse(res_none["is_valid"])


class TestWQICalculationStandard(unittest.TestCase):
    """Test Weighted Arithmetic WQI calculation standard and bounds"""

    def test_pristine_water_sample(self):
        # Ideal/near-ideal values: pH 7.0, DO 8.0, BOD 1.0, COD 5.0, TDS 150, Turbidity 1.5
        params = {
            "ph": 7.0,
            "do": 8.0,
            "bod": 1.0,
            "cod": 5.0,
            "tds": 150.0,
            "turbidity": 1.5
        }
        res = calculate_wqi(params)
        self.assertTrue(res["is_valid"])
        self.assertLess(res["wqi"], 50.0)
        self.assertIn(res["category"], ["Excellent", "Good"])

    def test_heavily_polluted_sample(self):
        # Highly polluted sample: low DO, high BOD/COD/TDS/Turbidity
        params = {
            "ph": 4.5,
            "do": 1.5,
            "bod": 35.0,
            "cod": 120.0,
            "tds": 2500.0,
            "turbidity": 60.0
        }
        res = calculate_wqi(params)
        self.assertTrue(res["is_valid"])
        self.assertGreater(res["wqi"], 100.0)
        self.assertEqual(res["category"], "Unsuitable for Drinking")

    def test_ph_boundary_validation(self):
        # pH < 0 or > 14 must be rejected
        res_low = calculate_wqi({"ph": -1.0, "do": 7.0})
        self.assertFalse(res_low["is_valid"])
        self.assertIn("Invalid pH value", res_low["error"])

        res_high = calculate_wqi({"ph": 14.5, "do": 7.0})
        self.assertFalse(res_high["is_valid"])
        self.assertIn("Invalid pH value", res_high["error"])

    def test_missing_critical_parameters(self):
        # WQI requires at least one critical parameter (pH or DO)
        res = calculate_wqi({"tds": 200.0})
        self.assertFalse(res["is_valid"])
        self.assertIn("Insufficient parameters", res["error"])

    def test_dynamic_weight_renormalization(self):
        # If COD, TDS, Turbidity are missing, available weights (pH + DO + BOD) must re-normalize to 1.0
        params = {"ph": 7.2, "do": 7.5, "bod": 2.0}
        res = calculate_wqi(params)
        self.assertTrue(res["is_valid"])
        self.assertAlmostEqual(sum(res["weights"].values()), 1.0, places=2)
        self.assertIn(res["category"], ["Excellent", "Good"])


class TestAirQualityAPIReliability(unittest.TestCase):
    """Test Open-Meteo Air Quality API handling and resilient error paths"""

    def test_real_coordinates_fetch(self):
        # London coordinates: 51.5074, -0.1278
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "current": {
                "time": "2026-10-28T12:00",
                "pm10": 18.5,
                "pm2_5": 11.2,
                "carbon_monoxide": 280.0,
                "nitrogen_dioxide": 22.4,
                "sulphur_dioxide": 4.1,
                "ozone": 45.0
            }
        }
        with patch("requests.get", return_value=mock_response):
            air_params, src, ts = fetch_global_air_quality(51.5074, -0.1278, "London")
            self.assertIsNotNone(air_params)
            self.assertIn("pm25", air_params)
            self.assertEqual(air_params["pm25"], 11.2)
            self.assertEqual(air_params["pm10"], 18.5)
            self.assertEqual(air_params["co"], 0.28)  # 280.0 µg/m³ converted to 0.28 mg/m³
            self.assertIn("no2", air_params)
            self.assertIn("so2", air_params)
            self.assertIn("o3", air_params)
            self.assertIn("Open-Meteo", src)
            self.assertIsNotNone(ts)

    def test_api_failure_no_random_fallback(self):
        # Simulate network or HTTP error: must return None without invented data
        with patch("requests.get") as mock_get:
            mock_get.side_effect = Exception("Simulated network timeout")
            air_params, src, ts = fetch_global_air_quality(13.0827, 80.2707, "Chennai")
            self.assertIsNone(air_params)
            self.assertIn("Data Unavailable", src)
            self.assertIn("Simulated network timeout", src)


class TestWaterServiceStationIntegrity(unittest.TestCase):
    """Test Water Service station registry and eradication of synthetic data"""

    def test_verified_station_locations(self):
        # Chennai has verified station records from TNPCB
        res_chennai = get_location_water_quality("Chennai", "India", 13.0827, 80.2707)
        self.assertTrue(res_chennai["available"])
        self.assertEqual(res_chennai["data_type"], "Verified Historical Observation")
        self.assertIsNotNone(res_chennai["station_id"])
        self.assertIsNotNone(res_chennai["agency"])
        self.assertIn("TNPCB", res_chennai["agency"])
        self.assertIn("water_params", res_chennai)
        self.assertGreater(res_chennai["water_params"]["ph"], 0)

        # London has verified Thames EA records
        res_london = get_location_water_quality("London", "United Kingdom", 51.5074, -0.1278)
        self.assertTrue(res_london["available"])
        self.assertEqual(res_london["data_type"], "Verified Historical Observation")
        self.assertIn("Environment Agency", res_london["agency"])

    def test_unmonitored_location_returns_unavailable(self):
        # Sydney has no station in our verified historical registry:
        # Must return available=False with clear notice, NEVER synthetic sin/cos data
        res_sydney = get_location_water_quality("Sydney", "Australia", -33.8688, 151.2093)
        self.assertFalse(res_sydney["available"])
        self.assertIsNone(res_sydney["water_params"])
        self.assertEqual(res_sydney["data_type"], "Unavailable")
        self.assertIn("No verified water-quality measurement available", res_sydney["availability_message"])
        self.assertIn("You may enter laboratory test parameters manually", res_sydney["availability_message"])


class TestMachineLearningIntegrity(unittest.TestCase):
    """Test Machine Learning models, metadata, and prediction contracts"""

    def test_metadata_file_exists_and_accurate(self):
        metadata = get_model_metadata()
        self.assertIsNotNone(metadata)
        self.assertIn("air_quality_model", metadata)
        self.assertIn("water_quality_model", metadata)

        air_meta = metadata["air_quality_model"]
        self.assertGreaterEqual(air_meta["test_accuracy"], 0.95)
        self.assertIn("pm25", air_meta["features"])

        water_meta = metadata["water_quality_model"]
        self.assertGreaterEqual(water_meta["test_accuracy"], 0.90)
        self.assertIn("ph", water_meta["features"])

    def test_air_prediction_scope(self):
        params = {"pm25": 12.0, "pm10": 25.0, "co": 0.5, "no2": 15.0, "so2": 4.0, "o3": 25.0}
        pred = predict_air_quality(params)
        self.assertTrue(pred["is_valid"])
        self.assertEqual(pred["prediction"], "Good")
        self.assertIsNotNone(pred["confidence"])
        self.assertTrue(0.0 <= pred["confidence"] <= 100.0)
        self.assertGreater(pred["confidence"], 50.0)
        # Verify classification scope note (not forecast)
        self.assertFalse(pred["is_forecast"])
        self.assertIn("does not forecast", pred["description"])

    def test_water_prediction_scope(self):
        params = {"ph": 7.4, "do": 7.8, "bod": 1.5, "cod": 8.0, "tds": 220.0, "turbidity": 2.1}
        pred = predict_water_quality(params)
        self.assertTrue(pred["is_valid"])
        self.assertIn(pred["prediction"], ["Excellent", "Good"])
        self.assertIsNotNone(pred["confidence"])
        self.assertTrue(0.0 <= pred["confidence"] <= 100.0)
        self.assertFalse(pred["is_forecast"])
        self.assertIn("does not forecast", pred["description"])

    def test_confidence_validation_guards_against_abnormal_scores(self):
        """Verifies confidence is strictly between 0% and 100%, and abnormal scores set confidence to None"""
        from utils.prediction import extract_valid_confidence
        import numpy as np

        class MockAbnormalModel:
            classes_ = ['Good', 'Moderate', 'Unhealthy']
            def predict_proba(self, X):
                return np.array([[187.46, 0.0, 0.0]])

        conf, _ = extract_valid_confidence(MockAbnormalModel(), None)
        self.assertIsNone(conf, "Out-of-range probabilities must return None rather than inflated percentages")

        class MockPercentageModel:
            classes_ = ['Good', 'Moderate', 'Unhealthy']
            def predict_proba(self, X):
                return np.array([[85.0, 15.0, 0.0]])

        conf_pct, _ = extract_valid_confidence(MockPercentageModel(), None)
        self.assertEqual(conf_pct, 85.0, "Pre-scaled percentages must not be multiplied by 100 again")

    def test_prediction_rejects_empty_parameters(self):
        pred = predict_air_quality({})
        self.assertFalse(pred["is_valid"])
        self.assertIn("No air pollutant features", pred["error"])


class TestDatabaseDeduplication(unittest.TestCase):
    """Test SQLite database insertion de-duplication within 15-minute window"""

    def test_air_record_deduplication(self):
        test_city = "DeduplicationTestCity_Air"
        res1 = insert_air_record(
            location=test_city,
            country="Testland",
            pm25=15.0,
            pm10=30.0,
            co=0.8,
            no2=20.0,
            so2=5.0,
            o3=35.0,
            aqi=55,
            category="Moderate",
            prediction="Moderate",
            data_source="Test Feeder",
            data_type="Modelled Telemetry"
        )
        self.assertTrue(res1)

        # Immediate repeat insert with identical values should be deduplicated (return False)
        res2 = insert_air_record(
            location=test_city,
            country="Testland",
            pm25=15.0,
            pm10=30.0,
            co=0.8,
            no2=20.0,
            so2=5.0,
            o3=35.0,
            aqi=55,
            category="Moderate",
            prediction="Moderate",
            data_source="Test Feeder",
            data_type="Modelled Telemetry"
        )
        self.assertEqual(res1, res2, "Identical record within 15-minute window should return existing record ID (deduplicated)")


if __name__ == "__main__":
    unittest.main()
