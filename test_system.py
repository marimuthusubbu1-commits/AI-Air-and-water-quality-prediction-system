"""
Automated Test Suite for AI Based Air and Water Quality Prediction System
Validates location service, calculators, ML models, SQLite operations, and Flask web endpoints.
"""

import io
import unittest
from app import app
from utils.aqi_calculator import calculate_aqi, calculate_sub_index, get_aqi_category
from utils.wqi_calculator import calculate_wqi, get_wqi_category
from utils.prediction import predict_air_quality, predict_water_quality
from utils.location_service import (
    get_popular_cities,
    get_all_supported_cities,
    search_cities,
    get_city_details,
    fetch_location_environmental_data
)
from utils.database import (
    get_db_connection,
    insert_air_record,
    insert_water_record,
    get_air_records,
    get_water_records,
    delete_record,
    get_dashboard_stats
)


class EnvironmentalSystemTestSuite(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

    # ------------------------------------------------------------------------
    # 1. Location Service Tests
    # ------------------------------------------------------------------------
    def test_location_service_popular_cities(self):
        popular = get_popular_cities()
        self.assertGreaterEqual(len(popular), 9)
        names = [c['name'] for c in popular]
        for expected in ['Chennai', 'Madurai', 'Coimbatore', 'Tirunelveli', 'Bangalore', 'Delhi', 'Mumbai', 'Hyderabad', 'Kolkata']:
            self.assertIn(expected, names)

    def test_location_service_coordinates(self):
        chennai = get_city_details('Chennai')
        self.assertAlmostEqual(chennai['latitude'], 13.0827, places=3)
        self.assertAlmostEqual(chennai['longitude'], 80.2707, places=3)

        delhi = get_city_details('Delhi')
        self.assertAlmostEqual(delhi['latitude'], 28.6139, places=3)
        self.assertAlmostEqual(delhi['longitude'], 77.2090, places=3)

    def test_location_service_data_fetch(self):
        air_params, water_params, city_info = fetch_location_environmental_data('Madurai')
        self.assertEqual(city_info['name'], 'Madurai')
        self.assertIn('pm25', air_params)
        self.assertIn('pm10', air_params)
        self.assertIn('ph', water_params)
        self.assertIn('tds', water_params)
        self.assertGreater(air_params['pm25'], 0)
        self.assertGreater(water_params['ph'], 0)

    def test_location_service_search(self):
        matches = search_cities('Coim')
        self.assertTrue(any(c['name'] == 'Coimbatore' for c in matches))

    # ------------------------------------------------------------------------
    # 2. AQI Calculator Tests
    # ------------------------------------------------------------------------
    def test_aqi_calculator_good_range(self):
        sample = {'pm25': 8.0, 'pm10': 20.0, 'co': 1.0, 'no2': 15.0, 'so2': 10.0, 'o3': 20.0}
        res = calculate_aqi(sample)
        self.assertEqual(res['category'], 'Good')
        self.assertLessEqual(res['aqi'], 50)
        self.assertFalse(res['alert']['is_alert'])

    def test_aqi_calculator_hazardous_range(self):
        sample = {'pm25': 320.0, 'pm10': 450.0, 'co': 32.0, 'no2': 1300.0, 'so2': 650.0, 'o3': 250.0}
        res = calculate_aqi(sample)
        self.assertEqual(res['category'], 'Hazardous')
        self.assertGreaterEqual(res['aqi'], 301)
        self.assertTrue(res['alert']['is_alert'])
        self.assertEqual(res['alert']['level'], 'danger')

    # ------------------------------------------------------------------------
    # 3. WQI Calculator Tests
    # ------------------------------------------------------------------------
    def test_wqi_calculator_excellent_range(self):
        sample = {'ph': 7.1, 'do': 10.0, 'bod': 0.8, 'cod': 2.0, 'tds': 120.0, 'turbidity': 0.8}
        res = calculate_wqi(sample)
        self.assertEqual(res['category'], 'Excellent')
        self.assertLessEqual(res['wqi'], 25.0)

    def test_wqi_calculator_unsuitable_range(self):
        sample = {'ph': 9.2, 'do': 1.5, 'bod': 12.0, 'cod': 28.0, 'tds': 950.0, 'turbidity': 18.0}
        res = calculate_wqi(sample)
        self.assertEqual(res['category'], 'Unsuitable for Drinking')
        self.assertGreater(res['wqi'], 100.0)
        self.assertTrue(res['alert']['is_alert'])

    # ------------------------------------------------------------------------
    # 4. Machine Learning Model Inference Tests
    # ------------------------------------------------------------------------
    def test_air_quality_ml_prediction(self):
        sample = {'pm25': 10.0, 'pm10': 25.0, 'co': 1.2, 'no2': 20.0, 'so2': 12.0, 'o3': 22.0}
        pred = predict_air_quality(sample)
        self.assertIn('prediction', pred)
        self.assertIn('confidence', pred)
        self.assertGreater(pred['confidence'], 50.0)

    def test_water_quality_ml_prediction(self):
        sample = {'ph': 7.2, 'do': 8.5, 'bod': 1.2, 'cod': 3.5, 'tds': 180.0, 'turbidity': 1.5}
        pred = predict_water_quality(sample)
        self.assertIn('prediction', pred)
        self.assertIn('confidence', pred)
        self.assertGreater(pred['confidence'], 50.0)

    # ------------------------------------------------------------------------
    # 5. Database CRUD & Location Tests
    # ------------------------------------------------------------------------
    def test_database_crud(self):
        rec_id = insert_air_record(
            location="Madurai", latitude=9.9252, longitude=78.1198,
            pm25=15.0, pm10=35.0, co=2.0, no2=25.0, so2=15.0, o3=30.0,
            aqi=52, category='Moderate', prediction='Moderate'
        )
        self.assertIsInstance(rec_id, int)

        rows, count = get_air_records(limit=5, location="Madurai")
        self.assertGreaterEqual(count, 1)
        self.assertEqual(rows[0]['location'], 'Madurai')

        deleted = delete_record('air', rec_id)
        self.assertTrue(deleted)

        stats = get_dashboard_stats(location="Chennai")
        self.assertIn('total_air', stats)
        self.assertIn('total_water', stats)
        self.assertIn('current_location', stats)

    # ------------------------------------------------------------------------
    # 6. Flask Route HTTP Endpoints Tests
    # ------------------------------------------------------------------------
    def test_http_routes(self):
        # Home
        resp = self.client.get('/')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'SELECT YOUR LOCATION', resp.data)

        # Location Analysis
        resp_loc = self.client.get('/location-analysis?city=Chennai')
        self.assertEqual(resp_loc.status_code, 200)
        self.assertIn(b'Chennai', resp_loc.data)
        self.assertIn(b'Latitude:', resp_loc.data)

        # Dashboard with location
        resp_dash = self.client.get('/dashboard?location=Chennai')
        self.assertEqual(resp_dash.status_code, 200)
        self.assertIn(b'Current Location:', resp_dash.data)

        # Air Quality Simulator
        resp_air = self.client.get('/air-quality')
        self.assertEqual(resp_air.status_code, 200)

        # Water Quality Simulator
        resp_water = self.client.get('/water-quality')
        self.assertEqual(resp_water.status_code, 200)

        # History GET
        resp_hist = self.client.get('/history?tab=air&location=Chennai')
        self.assertEqual(resp_hist.status_code, 200)

        # Upload GET
        resp_up = self.client.get('/upload')
        self.assertEqual(resp_up.status_code, 200)

        # About GET
        resp_abt = self.client.get('/about')
        self.assertEqual(resp_abt.status_code, 200)

        # API Dashboard Data GET
        resp_api = self.client.get('/api/dashboard-data?location=Delhi')
        self.assertEqual(resp_api.status_code, 200)
        data = resp_api.get_json()
        self.assertIn('total_air', data)
        self.assertIn('air_distribution', data)

        # API Search Locations
        resp_srch = self.client.get('/api/search-locations?q=Chen')
        self.assertEqual(resp_srch.status_code, 200)
        self.assertTrue(len(resp_srch.get_json()) > 0)

        # Template download routes
        self.assertEqual(self.client.get('/download-template/air').status_code, 200)
        self.assertEqual(self.client.get('/download-template/water').status_code, 200)

    # ------------------------------------------------------------------------
    # 7. CSV Upload Batch Ingestion Test
    # ------------------------------------------------------------------------
    def test_csv_upload_batch(self):
        sample_csv = "location,pm25,pm10,co,no2,so2,o3\nChennai,10.5,25.0,1.2,18.0,12.0,22.0\nDelhi,45.0,95.0,8.0,65.0,40.0,60.0\n"
        data = {
            'dataset_type': 'air',
            'file': (io.BytesIO(sample_csv.encode('utf-8')), 'test_air.csv')
        }
        resp = self.client.post('/upload', data=data, content_type='multipart/form-data', follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Batch Processing Summary', resp.data)


if __name__ == '__main__':
    unittest.main()
