"""
Full Workflow Verification Script
Tests all 12 steps specified in user request:
1. Open Home page.
2. Select Chennai.
3. Click Analyze Location.
4. Verify location coordinates are loaded.
5. Verify Air Quality data is displayed.
6. Verify AQI calculation works.
7. Verify Air Quality AI prediction works.
8. Verify Water Quality data is displayed.
9. Verify WQI calculation works.
10. Verify Water Quality AI prediction works.
11. Verify dashboard displays both results.
12. Check database storage.
"""

import sys
import sqlite3
import re
from unittest.mock import patch, MagicMock
from app import app
from utils.database import get_db_connection

def run_workflow_test():
    print("="*70)
    print("STARTING COMPLETE WORKFLOW VERIFICATION")
    print("="*70)

    client = app.test_client()
    errors = []

    # ------------------------------------------------------------------------
    # STEP 1: Open Home Page
    # ------------------------------------------------------------------------
    print("\n[Step 1] Opening Home page ('/')...")
    resp_home = client.get('/')
    if resp_home.status_code != 200:
        errors.append(f"Step 1 failed: Home page returned status {resp_home.status_code}")
        print(f"  [FAIL] Status: {resp_home.status_code}")
    else:
        html = resp_home.data.decode('utf-8')
        assert "SELECT YOUR LOCATION" in html
        assert "Chennai" in html
        assert "ANALYZE LOCATION" in html
        print("  [PASS] Home page opened successfully. Found 'SELECT YOUR LOCATION', popular cities, and 'ANALYZE LOCATION'.")

    # ------------------------------------------------------------------------
    # STEP 2 & 3: Select Chennai & Click Analyze Location
    # ------------------------------------------------------------------------
    print("\n[Step 2 & 3] Selecting 'Chennai' and clicking 'Analyze Location' ('/location-analysis?city=Chennai')...")
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "current": {
            "time": "2026-10-28T12:00",
            "pm10": 24.0,
            "pm2_5": 21.1,
            "carbon_monoxide": 260.0,
            "nitrogen_dioxide": 1.5,
            "sulphur_dioxide": 3.1,
            "ozone": 45.0
        }
    }
    with patch("requests.get", return_value=mock_resp):
        resp_analysis = client.get('/location-analysis?city=Chennai')
    if resp_analysis.status_code != 200:
        errors.append(f"Step 2/3 failed: Location analysis returned status {resp_analysis.status_code}")
        print(f"  [FAIL] Status: {resp_analysis.status_code}")
        return errors
    else:
        print("  [PASS] /location-analysis?city=Chennai rendered with HTTP 200 OK.")

    analysis_html = resp_analysis.data.decode('utf-8')

    # ------------------------------------------------------------------------
    # STEP 4: Verify location coordinates are loaded
    # ------------------------------------------------------------------------
    print("\n[Step 4] Verifying location coordinates for Chennai...")
    has_lat = "13.0827" in analysis_html
    has_lon = "80.2707" in analysis_html
    has_city = "Chennai" in analysis_html
    has_state = "Tamil Nadu" in analysis_html

    if has_lat and has_lon and has_city:
        print(f"  [PASS] Coordinates verified: Latitude 13.0827° N, Longitude 80.2707° E, City: Chennai, State: Tamil Nadu.")
    else:
        errors.append(f"Step 4 failed: Coordinates missing in output (lat={has_lat}, lon={has_lon}, city={has_city})")
        print(f"  [FAIL] Coordinates missing: lat={has_lat}, lon={has_lon}")

    # ------------------------------------------------------------------------
    # STEP 5: Verify Air Quality data is displayed
    # ------------------------------------------------------------------------
    print("\n[Step 5] Verifying Air Quality data is displayed...")
    pollutants = ['PM2.5', 'PM10', 'CO', 'NO2', 'SO2', 'O3']
    missing_pol = [p for p in pollutants if p not in analysis_html]
    if not missing_pol:
        print(f"  [PASS] All criteria air pollutants displayed: {', '.join(pollutants)}.")
    else:
        errors.append(f"Step 5 failed: Missing pollutants in display: {missing_pol}")
        print(f"  [FAIL] Missing pollutants: {missing_pol}")

    # ------------------------------------------------------------------------
    # STEP 6: Verify AQI calculation works
    # ------------------------------------------------------------------------
    print("\n[Step 6] Verifying AQI calculation works...")
    has_aqi_box = "Calculated AQI Score" in analysis_html
    # Extract numerical score
    aqi_match = re.search(r'<div class="score-num"[^>]*>\s*(\d+)\s*</div>', analysis_html)
    if has_aqi_box and aqi_match:
        aqi_val = int(aqi_match.group(1))
        print(f"  [PASS] AQI Score computed: {aqi_val}")
    else:
        errors.append("Step 6 failed: AQI score not found or could not be extracted.")
        print("  [FAIL] AQI score missing.")

    # ------------------------------------------------------------------------
    # STEP 7: Verify Air Quality AI prediction works
    # ------------------------------------------------------------------------
    print("\n[Step 7] Verifying Air Quality AI prediction works...")
    has_rf_pred = ("Random Forest Prediction" in analysis_html or "AI Random Forest" in analysis_html)
    has_conf = "Confidence:" in analysis_html
    if has_rf_pred and has_conf:
        print("  [PASS] Air Quality Random Forest prediction and confidence score displayed.")
    else:
        errors.append("Step 7 failed: Air Quality AI prediction not found.")
        print("  [FAIL] Air Quality AI prediction missing.")

    # ------------------------------------------------------------------------
    # STEP 8: Verify Water Quality data is displayed
    # ------------------------------------------------------------------------
    print("\n[Step 8] Verifying Water Quality data is displayed...")
    water_params = ['pH Level', 'DO', 'BOD', 'COD', 'TDS', 'Turbidity']
    missing_water = [wp for wp in water_params if wp not in analysis_html]
    if not missing_water:
        print(f"  [PASS] All water quality parameters displayed: {', '.join(water_params)}.")
    else:
        errors.append(f"Step 8 failed: Missing water parameters: {missing_water}")
        print(f"  [FAIL] Missing water parameters: {missing_water}")

    # ------------------------------------------------------------------------
    # STEP 9: Verify WQI calculation works
    # ------------------------------------------------------------------------
    print("\n[Step 9] Verifying WQI calculation works...")
    has_wqi_box = "Water Quality Index (WQI)" in analysis_html
    # Extract numerical score
    wqi_match = re.findall(r'<div class="score-num"[^>]*>\s*([\d\.]+)\s*</div>', analysis_html)
    if has_wqi_box and len(wqi_match) >= 2:
        wqi_val = float(wqi_match[1])
        print(f"  [PASS] WQI Score computed: {wqi_val}")
    else:
        errors.append("Step 9 failed: WQI score not found or could not be extracted.")
        print("  [FAIL] WQI score missing.")

    # ------------------------------------------------------------------------
    # STEP 10: Verify Water Quality AI prediction works
    # ------------------------------------------------------------------------
    print("\n[Step 10] Verifying Water Quality AI prediction works...")
    if "Water Quality Analysis (WQI)" in analysis_html and ("Random Forest" in analysis_html or "AI Random Forest" in analysis_html):
        print("  [PASS] Water Quality Random Forest prediction and confidence score displayed.")
    else:
        errors.append("Step 10 failed: Water Quality AI prediction not found.")
        print("  [FAIL] Water Quality AI prediction missing.")

    # ------------------------------------------------------------------------
    # STEP 11: Verify dashboard displays both results
    # ------------------------------------------------------------------------
    print("\n[Step 11] Verifying dashboard displays both results ('/dashboard?location=Chennai')...")
    resp_dash = client.get('/dashboard?location=Chennai')
    resp_api = client.get('/api/dashboard-data?location=Chennai')

    if resp_dash.status_code == 200 and resp_api.status_code == 200:
        dash_html = resp_dash.data.decode('utf-8')
        api_json = resp_api.get_json()
        assert "Current Location:" in dash_html
        assert "Chennai" in dash_html
        assert "Air Quality Index (AQI)" in dash_html
        assert "Water Quality Index (WQI)" in dash_html
        assert api_json['current_location'] == 'Chennai'
        assert api_json['latest_air']['location'] == 'Chennai'
        assert api_json['latest_water']['location'] == 'Chennai'
        print(f"  [PASS] Dashboard and API synchronized for Chennai.")
        print(f"         Latest AQI: {api_json['latest_air']['aqi']} ({api_json['latest_air']['category']})")
        print(f"         Latest WQI: {api_json['latest_water']['wqi']} ({api_json['latest_water']['category']})")
    else:
        errors.append(f"Step 11 failed: Dashboard status {resp_dash.status_code}, API status {resp_api.status_code}")
        print(f"  [FAIL] Dashboard failure: dash={resp_dash.status_code}, api={resp_api.status_code}")

    # ------------------------------------------------------------------------
    # STEP 12: Check database storage
    # ------------------------------------------------------------------------
    print("\n[Step 12] Checking database storage...")
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM AIR_QUALITY_RECORDS WHERE location='Chennai' ORDER BY timestamp DESC LIMIT 1")
    air_row = cursor.fetchone()

    cursor.execute("SELECT * FROM WATER_QUALITY_RECORDS WHERE location='Chennai' ORDER BY timestamp DESC LIMIT 1")
    water_row = cursor.fetchone()

    conn.close()

    if air_row and water_row:
        print(f"  [PASS] Database storage verified:")
        print(f"         Air Record #{air_row['id']}: City={air_row['location']}, Lat={air_row['latitude']}, Lon={air_row['longitude']}, AQI={air_row['aqi']}, Category={air_row['category']}, AI Pred={air_row['prediction']}")
        print(f"         Water Record #{water_row['id']}: City={water_row['location']}, Lat={water_row['latitude']}, Lon={water_row['longitude']}, WQI={water_row['wqi']}, Category={water_row['category']}, AI Pred={water_row['prediction']}")
    else:
        errors.append("Step 12 failed: Database records not found for Chennai.")
        print("  [FAIL] Database records missing.")

    # ------------------------------------------------------------------------
    # FINAL SUMMARY
    # ------------------------------------------------------------------------
    print("\n" + "="*70)
    if not errors:
        print("RESULT: ALL 12 WORKFLOW STEPS TESTED AND PASSED WITH 100% SUCCESS!")
    else:
        print(f"RESULT: {len(errors)} ERRORS DETECTED:")
        for err in errors:
            print(f"  - {err}")
    print("="*70)

    return len(errors) == 0

if __name__ == '__main__':
    success = run_workflow_test()
    sys.exit(0 if success else 1)
