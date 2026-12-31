"""
Deep Verification Script
Checks:
- Missing files
- Import errors
- Module errors
- Location service errors
- Template errors
- Database errors
- Machine learning model errors
- JavaScript & Static file errors
"""

import os
import sys
import sqlite3
import joblib
import pandas as pd
import numpy as np

print("="*70)
print("DEEP VERIFICATION OF AI AIR & WATER QUALITY PREDICTION SYSTEM")
print("Location-Driven Architecture Audit")
print("="*70)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
errors_found = []

# 1. Check Missing Files
print("\n[1] Checking required files and folders...")
required_files = [
    'app.py',
    'requirements.txt',
    'README.md',
    'train_models.py',
    'database/environmental.db',
    'datasets/air_quality.csv',
    'datasets/water_quality.csv',
    'models/air_quality_model.pkl',
    'models/water_quality_model.pkl',
    'utils/__init__.py',
    'utils/location_service.py',
    'utils/aqi_calculator.py',
    'utils/wqi_calculator.py',
    'utils/prediction.py',
    'utils/database.py',
    'static/css/style.css',
    'static/js/dashboard.js',
    'templates/base.html',
    'templates/index.html',
    'templates/location_analysis.html',
    'templates/air_quality.html',
    'templates/water_quality.html',
    'templates/dashboard.html',
    'templates/history.html',
    'templates/upload.html',
    'templates/about.html'
]

for rf in required_files:
    full_path = os.path.join(BASE_DIR, rf)
    if not os.path.exists(full_path):
        errors_found.append(f"Missing file: {rf}")
        print(f"  [FAIL] Missing: {rf}")
    else:
        size = os.path.getsize(full_path)
        print(f"  [OK] Found: {rf} ({size} bytes)")

# 2. Check Import Errors
print("\n[2] Checking module imports...")
try:
    import app as flask_app
    from utils.location_service import (
        get_popular_cities, get_all_supported_cities, search_cities,
        get_city_details, fetch_location_environmental_data
    )
    from utils.aqi_calculator import calculate_aqi, calculate_sub_index, get_aqi_category
    from utils.wqi_calculator import calculate_wqi, calculate_quality_score, get_wqi_category
    from utils.prediction import predict_air_quality, predict_water_quality, load_air_model, load_water_model
    from utils.database import (
        get_db_connection, init_db, insert_air_record, insert_water_record,
        get_air_records, get_water_records, delete_record, get_dashboard_stats
    )
    print("  [OK] All Python modules imported without errors.")
except Exception as e:
    errors_found.append(f"Import error: {str(e)}")
    print(f"  [FAIL] Import error: {e}")

# 3. Check Location Service
print("\n[3] Checking Location Service...")
try:
    popular = get_popular_cities()
    assert len(popular) >= 9
    print(f"  [OK] Popular Indian cities resolved: {len(popular)} locations.")
    
    air_p, water_p, info = fetch_location_environmental_data("Madurai")
    assert info['name'] == 'Madurai'
    assert 'latitude' in info and 'longitude' in info
    assert 'pm25' in air_p and 'ph' in water_p
    print(f"  [OK] Location fetch for Madurai: Lat={info['latitude']}, Lon={info['longitude']}")
except Exception as e:
    errors_found.append(f"Location service error: {str(e)}")
    print(f"  [FAIL] Location error: {e}")

# 4. Check ML Models
print("\n[4] Checking ML model structures & predictions...")
try:
    air_model = load_air_model()
    water_model = load_water_model()
    
    # Test Air Model
    air_input = {'pm25': 25.0, 'pm10': 60.0, 'co': 3.5, 'no2': 40.0, 'so2': 25.0, 'o3': 35.0}
    air_res = predict_air_quality(air_input)
    assert 'prediction' in air_res
    assert 'confidence' in air_res
    assert len(air_res['probabilities']) == 6
    print(f"  [OK] Air model prediction: {air_res['prediction']} (Confidence: {air_res['confidence']}%)")

    # Test Water Model
    water_input = {'ph': 7.4, 'do': 8.0, 'bod': 1.5, 'cod': 4.0, 'tds': 210.0, 'turbidity': 1.8}
    water_res = predict_water_quality(water_input)
    assert 'prediction' in water_res
    assert 'confidence' in water_res
    assert len(water_res['probabilities']) == 5
    print(f"  [OK] Water model prediction: {water_res['prediction']} (Confidence: {water_res['confidence']}%)")
except Exception as e:
    errors_found.append(f"ML error: {str(e)}")
    print(f"  [FAIL] ML model error: {e}")

# 5. Check Calculators
print("\n[5] Checking mathematical calculators edge cases...")
try:
    zero_aqi = calculate_aqi({'pm25': 0, 'pm10': 0, 'co': 0, 'no2': 0, 'so2': 0, 'o3': 0})
    assert zero_aqi['aqi'] == 0
    assert zero_aqi['category'] == 'Good'
    
    extreme_aqi = calculate_aqi({'pm25': 500, 'pm10': 600, 'co': 50, 'no2': 2000, 'so2': 1000, 'o3': 400})
    assert extreme_aqi['aqi'] >= 400
    assert extreme_aqi['category'] == 'Hazardous'
    assert extreme_aqi['alert']['is_alert'] is True
    print("  [OK] AQI calculator passed standard & extreme edge cases.")

    pristine_wqi = calculate_wqi({'ph': 7.0, 'do': 14.6, 'bod': 0, 'cod': 0, 'tds': 0, 'turbidity': 0})
    assert pristine_wqi['wqi'] == 0.0
    assert pristine_wqi['category'] == 'Excellent'

    bad_wqi = calculate_wqi({'ph': 3.0, 'do': 0.5, 'bod': 25.0, 'cod': 60.0, 'tds': 2000.0, 'turbidity': 50.0})
    assert bad_wqi['wqi'] > 100.0
    assert bad_wqi['category'] == 'Unsuitable for Drinking'
    assert bad_wqi['alert']['is_alert'] is True
    print("  [OK] WQI calculator passed pristine & severe pollution edge cases.")
except Exception as e:
    errors_found.append(f"Calculator error: {str(e)}")
    print(f"  [FAIL] Calculator error: {e}")

# 6. Check Database Integrity with Location
print("\n[6] Checking database tables and schemas with location metadata...")
try:
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r[0] for r in c.fetchall()]
    assert 'AIR_QUALITY_RECORDS' in tables
    assert 'WATER_QUALITY_RECORDS' in tables

    c.execute("PRAGMA table_info(AIR_QUALITY_RECORDS)")
    air_cols = [r[1] for r in c.fetchall()]
    for col in ['id', 'location', 'latitude', 'longitude', 'timestamp', 'pm25', 'pm10', 'co', 'no2', 'so2', 'o3', 'aqi', 'category', 'prediction']:
        assert col in air_cols

    c.execute("PRAGMA table_info(WATER_QUALITY_RECORDS)")
    water_cols = [r[1] for r in c.fetchall()]
    for col in ['id', 'location', 'latitude', 'longitude', 'timestamp', 'ph', 'do', 'bod', 'cod', 'tds', 'turbidity', 'wqi', 'category', 'prediction']:
        assert col in water_cols

    conn.close()
    print("  [OK] Database schema verified with location, latitude, longitude columns.")
except Exception as e:
    errors_found.append(f"Database error: {str(e)}")
    print(f"  [FAIL] Database schema error: {e}")

# 7. Check Flask Web App Routes via Test Client
print("\n[7] Checking Flask routes & Jinja templates rendering...")
test_routes = [
    ('/', 'GET', 200),
    ('/location-analysis?city=Chennai', 'GET', 200),
    ('/location-analysis?city=Madurai', 'GET', 200),
    ('/location-analysis?city=Coimbatore', 'GET', 200),
    ('/location-analysis?city=Delhi', 'GET', 200),
    ('/dashboard', 'GET', 200),
    ('/dashboard?location=Chennai', 'GET', 200),
    ('/air-quality', 'GET', 200),
    ('/water-quality', 'GET', 200),
    ('/history', 'GET', 200),
    ('/history?tab=air&location=Chennai', 'GET', 200),
    ('/history?tab=water&location=Chennai', 'GET', 200),
    ('/upload', 'GET', 200),
    ('/about', 'GET', 200),
    ('/api/dashboard-data?location=Chennai', 'GET', 200),
    ('/api/search-locations?q=Chen', 'GET', 200),
    ('/download-template/air', 'GET', 200),
    ('/download-template/water', 'GET', 200),
    ('/nonexistent-page', 'GET', 404)
]

tc = flask_app.app.test_client()
for path, method, expected_code in test_routes:
    try:
        resp = tc.get(path)
        assert resp.status_code == expected_code, f"Expected {expected_code}, got {resp.status_code}"
        print(f"  [OK] {method} {path} -> {resp.status_code}")
    except Exception as e:
        errors_found.append(f"Route error for {path}: {str(e)}")
        print(f"  [FAIL] Route {path} error: {e}")

# Summary
print("\n" + "="*70)
if not errors_found:
    print("RESULT: ALL AUDITS PASSED WITH ZERO ERRORS!")
    print("Location-Driven Architecture is 100% verified and operational.")
else:
    print(f"RESULT: {len(errors_found)} ERRORS FOUND:")
    for err in errors_found:
        print(f" - {err}")
print("="*70)
