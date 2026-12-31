"""
Database Layer for AI Based Air and Water Quality Prediction System
Manages SQLite database initialization, global location tracking, CRUD operations,
filtering, and dashboard analytics.
"""

import os
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'database')
DB_PATH = os.path.join(DB_DIR, 'environmental.db')


def get_db_connection():
    """
    Establishes and returns an SQLite database connection with row factory.
    """
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Creates the required tables and indexes, and automatically migrates
    existing tables to support location, country, coordinates, data_source, and data_type.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create AIR_QUALITY_RECORDS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS AIR_QUALITY_RECORDS (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL DEFAULT 'Chennai',
            country TEXT NOT NULL DEFAULT 'India',
            latitude REAL NOT NULL DEFAULT 13.0827,
            longitude REAL NOT NULL DEFAULT 80.2707,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            pm25 REAL NOT NULL,
            pm10 REAL NOT NULL,
            co REAL NOT NULL,
            no2 REAL NOT NULL,
            so2 REAL NOT NULL,
            o3 REAL NOT NULL,
            aqi INTEGER NOT NULL,
            category TEXT NOT NULL,
            prediction TEXT NOT NULL,
            data_source TEXT NOT NULL DEFAULT 'Copernicus CAMS / Open-Meteo',
            data_type TEXT NOT NULL DEFAULT 'Modelled Telemetry'
        )
    ''')

    # Create WATER_QUALITY_RECORDS table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS WATER_QUALITY_RECORDS (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL DEFAULT 'Chennai',
            country TEXT NOT NULL DEFAULT 'India',
            latitude REAL NOT NULL DEFAULT 13.0827,
            longitude REAL NOT NULL DEFAULT 80.2707,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            ph REAL NOT NULL,
            do REAL NOT NULL,
            bod REAL NOT NULL,
            cod REAL NOT NULL,
            tds REAL NOT NULL,
            turbidity REAL NOT NULL,
            wqi REAL NOT NULL,
            category TEXT NOT NULL,
            prediction TEXT NOT NULL,
            data_source TEXT NOT NULL DEFAULT 'Historical Station Telemetry',
            data_type TEXT NOT NULL DEFAULT 'Verified Historical Observation'
        )
    ''')

    # Migration check for existing databases: add country, data_source, data_type if missing
    cursor.execute("PRAGMA table_info(AIR_QUALITY_RECORDS)")
    air_cols = [r[1] for r in cursor.fetchall()]
    if 'location' not in air_cols:
        cursor.execute("ALTER TABLE AIR_QUALITY_RECORDS ADD COLUMN location TEXT NOT NULL DEFAULT 'Chennai'")
    if 'country' not in air_cols:
        cursor.execute("ALTER TABLE AIR_QUALITY_RECORDS ADD COLUMN country TEXT NOT NULL DEFAULT 'India'")
    if 'latitude' not in air_cols:
        cursor.execute("ALTER TABLE AIR_QUALITY_RECORDS ADD COLUMN latitude REAL NOT NULL DEFAULT 13.0827")
    if 'longitude' not in air_cols:
        cursor.execute("ALTER TABLE AIR_QUALITY_RECORDS ADD COLUMN longitude REAL NOT NULL DEFAULT 80.2707")
    if 'data_source' not in air_cols:
        cursor.execute("ALTER TABLE AIR_QUALITY_RECORDS ADD COLUMN data_source TEXT NOT NULL DEFAULT 'Copernicus CAMS / Open-Meteo'")
    if 'data_type' not in air_cols:
        cursor.execute("ALTER TABLE AIR_QUALITY_RECORDS ADD COLUMN data_type TEXT NOT NULL DEFAULT 'Modelled Telemetry'")

    cursor.execute("PRAGMA table_info(WATER_QUALITY_RECORDS)")
    water_cols = [r[1] for r in cursor.fetchall()]
    if 'location' not in water_cols:
        cursor.execute("ALTER TABLE WATER_QUALITY_RECORDS ADD COLUMN location TEXT NOT NULL DEFAULT 'Chennai'")
    if 'country' not in water_cols:
        cursor.execute("ALTER TABLE WATER_QUALITY_RECORDS ADD COLUMN country TEXT NOT NULL DEFAULT 'India'")
    if 'latitude' not in water_cols:
        cursor.execute("ALTER TABLE WATER_QUALITY_RECORDS ADD COLUMN latitude REAL NOT NULL DEFAULT 13.0827")
    if 'longitude' not in water_cols:
        cursor.execute("ALTER TABLE WATER_QUALITY_RECORDS ADD COLUMN longitude REAL NOT NULL DEFAULT 80.2707")
    if 'data_source' not in water_cols:
        cursor.execute("ALTER TABLE WATER_QUALITY_RECORDS ADD COLUMN data_source TEXT NOT NULL DEFAULT 'Historical Station Telemetry'")
    if 'data_type' not in water_cols:
        cursor.execute("ALTER TABLE WATER_QUALITY_RECORDS ADD COLUMN data_type TEXT NOT NULL DEFAULT 'Historical'")

    # Indexes for rapid filtering and dashboard generation
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_air_timestamp ON AIR_QUALITY_RECORDS(timestamp DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_water_timestamp ON WATER_QUALITY_RECORDS(timestamp DESC)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_air_category ON AIR_QUALITY_RECORDS(category)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_water_category ON WATER_QUALITY_RECORDS(category)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_air_location ON AIR_QUALITY_RECORDS(location)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_water_location ON WATER_QUALITY_RECORDS(location)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_air_country ON AIR_QUALITY_RECORDS(country)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_water_country ON WATER_QUALITY_RECORDS(country)')

    conn.commit()
    conn.close()


def insert_air_record(pm25: float, pm10: float, co: float, no2: float, so2: float, o3: float,
                      aqi: int, category: str, prediction: str, location: str = "Chennai",
                      country: str = "India", latitude: float = 13.0827, longitude: float = 80.2707,
                      data_source: str = "Copernicus CAMS / Open-Meteo",
                      data_type: str = "Modelled Telemetry",
                      timestamp: Optional[str] = None) -> int:
    """
    Inserts an air quality record into the database with worldwide location metadata, source, and data_type.
    Prevents duplicate insertions for identical measurements recorded within a 15-minute window.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    ts = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # De-duplication check: if identical record for location exists in recent history, return its ID
    cursor.execute('''
        SELECT id, timestamp FROM AIR_QUALITY_RECORDS
        WHERE location = ? AND pm25 = ? AND pm10 = ? AND co = ? AND no2 = ? AND so2 = ? AND o3 = ?
        ORDER BY id DESC LIMIT 1
    ''', (location, pm25, pm10, co, no2, so2, o3))
    existing = cursor.fetchone()
    if existing:
        try:
            prev_time = datetime.strptime(existing['timestamp'], "%Y-%m-%d %H:%M:%S")
            now_time = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S") if timestamp else datetime.now()
            if abs((now_time - prev_time).total_seconds()) < 900:  # 15 minutes
                conn.close()
                return existing['id']
        except Exception:
            pass

    cursor.execute('''
        INSERT INTO AIR_QUALITY_RECORDS (
            location, country, latitude, longitude, timestamp,
            pm25, pm10, co, no2, so2, o3, aqi, category, prediction, data_source, data_type
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (location, country, latitude, longitude, ts, pm25, pm10, co, no2, so2, o3, aqi, category, prediction, data_source, data_type))

    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def insert_water_record(ph: float, do: float, bod: float, cod: float, tds: float, turbidity: float,
                        wqi: float, category: str, prediction: str, location: str = "Chennai",
                        country: str = "India", latitude: float = 13.0827, longitude: float = 80.2707,
                        data_source: str = "Historical Station Telemetry",
                        data_type: str = "Verified Historical Observation",
                        timestamp: Optional[str] = None) -> int:
    """
    Inserts a water quality record into the database with worldwide location metadata, source, and data_type.
    Prevents duplicate insertions for identical measurements recorded within a 15-minute window.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    ts = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # De-duplication check: if identical record for location exists in recent history, return its ID
    cursor.execute('''
        SELECT id, timestamp FROM WATER_QUALITY_RECORDS
        WHERE location = ? AND ph = ? AND do = ? AND bod = ? AND cod = ? AND tds = ? AND turbidity = ?
        ORDER BY id DESC LIMIT 1
    ''', (location, ph, do, bod, cod, tds, turbidity))
    existing = cursor.fetchone()
    if existing:
        try:
            prev_time = datetime.strptime(existing['timestamp'], "%Y-%m-%d %H:%M:%S")
            now_time = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S") if timestamp else datetime.now()
            if abs((now_time - prev_time).total_seconds()) < 900:  # 15 minutes
                conn.close()
                return existing['id']
        except Exception:
            pass

    cursor.execute('''
        INSERT INTO WATER_QUALITY_RECORDS (
            location, country, latitude, longitude, timestamp,
            ph, do, bod, cod, tds, turbidity, wqi, category, prediction, data_source, data_type
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (location, country, latitude, longitude, ts, ph, do, bod, cod, tds, turbidity, wqi, category, prediction, data_source, data_type))

    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def get_air_records(limit: int = 10, offset: int = 0, search: str = "",
                    category: str = "", location: str = "", country: str = "",
                    start_date: str = "", end_date: str = "") -> Tuple[List[Dict[str, Any]], int]:
    """
    Retrieves air quality records with search, date filter, location filter, country filter, category filter, and pagination.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM AIR_QUALITY_RECORDS WHERE 1=1"
    count_query = "SELECT COUNT(*) FROM AIR_QUALITY_RECORDS WHERE 1=1"
    params = []

    if location:
        query += " AND location LIKE ?"
        count_query += " AND location LIKE ?"
        params.append(f"%{location}%")

    if country:
        query += " AND country LIKE ?"
        count_query += " AND country LIKE ?"
        params.append(f"%{country}%")

    if category:
        query += " AND category = ?"
        count_query += " AND category = ?"
        params.append(category)

    if start_date:
        query += " AND date(timestamp) >= date(?)"
        count_query += " AND date(timestamp) >= date(?)"
        params.append(start_date)

    if end_date:
        query += " AND date(timestamp) <= date(?)"
        count_query += " AND date(timestamp) <= date(?)"
        params.append(end_date)

    if search:
        search_param = f"%{search}%"
        query += " AND (location LIKE ? OR country LIKE ? OR category LIKE ? OR prediction LIKE ? OR id LIKE ?)"
        count_query += " AND (location LIKE ? OR country LIKE ? OR category LIKE ? OR prediction LIKE ? OR id LIKE ?)"
        params.extend([search_param, search_param, search_param, search_param, search_param])

    cursor.execute(count_query, params)
    total_count = cursor.fetchone()[0]

    query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows, total_count


def get_water_records(limit: int = 10, offset: int = 0, search: str = "",
                      category: str = "", location: str = "", country: str = "",
                      start_date: str = "", end_date: str = "") -> Tuple[List[Dict[str, Any]], int]:
    """
    Retrieves water quality records with search, date filter, location filter, country filter, category filter, and pagination.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM WATER_QUALITY_RECORDS WHERE 1=1"
    count_query = "SELECT COUNT(*) FROM WATER_QUALITY_RECORDS WHERE 1=1"
    params = []

    if location:
        query += " AND location LIKE ?"
        count_query += " AND location LIKE ?"
        params.append(f"%{location}%")

    if country:
        query += " AND country LIKE ?"
        count_query += " AND country LIKE ?"
        params.append(f"%{country}%")

    if category:
        query += " AND category = ?"
        count_query += " AND category = ?"
        params.append(category)

    if start_date:
        query += " AND date(timestamp) >= date(?)"
        count_query += " AND date(timestamp) >= date(?)"
        params.append(start_date)

    if end_date:
        query += " AND date(timestamp) <= date(?)"
        count_query += " AND date(timestamp) <= date(?)"
        params.append(end_date)

    if search:
        search_param = f"%{search}%"
        query += " AND (location LIKE ? OR country LIKE ? OR category LIKE ? OR prediction LIKE ? OR id LIKE ?)"
        count_query += " AND (location LIKE ? OR country LIKE ? OR category LIKE ? OR prediction LIKE ? OR id LIKE ?)"
        params.extend([search_param, search_param, search_param, search_param, search_param])

    cursor.execute(count_query, params)
    total_count = cursor.fetchone()[0]

    query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows, total_count


def delete_record(record_type: str, record_id: int) -> bool:
    """
    Deletes an air or water quality record by ID.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    table = "AIR_QUALITY_RECORDS" if record_type == "air" else "WATER_QUALITY_RECORDS"
    cursor.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def get_dashboard_stats(location: Optional[str] = None) -> Dict[str, Any]:
    """
    Gathers metrics for the global summary dashboard and Leaflet/Chart.js visualizations.
    Supports location-filtered metrics when location is specified.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    loc_filter_air = " WHERE location LIKE ?" if location else ""
    loc_filter_water = " WHERE location LIKE ?" if location else ""
    loc_params = [f"%{location}%"] if location else []

    # Total counts
    cursor.execute(f"SELECT COUNT(*) FROM AIR_QUALITY_RECORDS{loc_filter_air}", loc_params)
    total_air = cursor.fetchone()[0]

    cursor.execute(f"SELECT COUNT(*) FROM WATER_QUALITY_RECORDS{loc_filter_water}", loc_params)
    total_water = cursor.fetchone()[0]

    # Latest Air record
    cursor.execute(f"SELECT * FROM AIR_QUALITY_RECORDS{loc_filter_air} ORDER BY timestamp DESC LIMIT 1", loc_params)
    latest_air_row = cursor.fetchone()
    latest_air = dict(latest_air_row) if latest_air_row else {
        "location": location or "Chennai",
        "country": "India",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "aqi": "--",
        "category": "No Data",
        "prediction": "--",
        "data_source": "Copernicus CAMS / Open-Meteo",
        "timestamp": "--"
    }

    # Latest Water record
    cursor.execute(f"SELECT * FROM WATER_QUALITY_RECORDS{loc_filter_water} ORDER BY timestamp DESC LIMIT 1", loc_params)
    latest_water_row = cursor.fetchone()
    latest_water = dict(latest_water_row) if latest_water_row else {
        "location": location or "Chennai",
        "country": "India",
        "latitude": 13.0827,
        "longitude": 80.2707,
        "wqi": "--",
        "category": "No Data",
        "prediction": "--",
        "data_source": "Historical Station Telemetry",
        "data_type": "Historical",
        "timestamp": "--"
    }

    # Historical timeline data (last 12 records for line charts)
    cursor.execute(f"SELECT id, location, country, latitude, longitude, timestamp, aqi, category, pm25, pm10, co, no2, so2, o3, data_source FROM AIR_QUALITY_RECORDS{loc_filter_air} ORDER BY timestamp DESC LIMIT 12", loc_params)
    air_trend = [dict(r) for r in cursor.fetchall()]
    air_trend.reverse()

    cursor.execute(f"SELECT id, location, country, latitude, longitude, timestamp, wqi, category, ph, do, bod, cod, tds, turbidity, data_source, data_type FROM WATER_QUALITY_RECORDS{loc_filter_water} ORDER BY timestamp DESC LIMIT 12", loc_params)
    water_trend = [dict(r) for r in cursor.fetchall()]
    water_trend.reverse()

    # Category distribution for Air
    air_categories = ["Good", "Moderate", "Unhealthy for Sensitive Groups", "Unhealthy", "Very Unhealthy", "Hazardous"]
    air_distribution = {cat: 0 for cat in air_categories}
    cursor.execute(f"SELECT category, COUNT(*) as count FROM AIR_QUALITY_RECORDS{loc_filter_air} GROUP BY category", loc_params)
    for row in cursor.fetchall():
        if row["category"] in air_distribution:
            air_distribution[row["category"]] = row["count"]

    # Category distribution for Water
    water_categories = ["Excellent", "Good", "Poor", "Very Poor", "Unsuitable for Drinking"]
    water_distribution = {cat: 0 for cat in water_categories}
    cursor.execute(f"SELECT category, COUNT(*) as count FROM WATER_QUALITY_RECORDS{loc_filter_water} GROUP BY category", loc_params)
    for row in cursor.fetchall():
        if row["category"] in water_distribution:
            water_distribution[row["category"]] = row["count"]

    # Distinct locations list for switcher and map pins
    cursor.execute("""
        SELECT DISTINCT location, country, latitude, longitude FROM (
            SELECT location, country, latitude, longitude FROM AIR_QUALITY_RECORDS
            UNION
            SELECT location, country, latitude, longitude FROM WATER_QUALITY_RECORDS
        ) WHERE location IS NOT NULL AND location != ''
    """)
    locations_list = [dict(r) for r in cursor.fetchall()]

    conn.close()

    return {
        "current_location": location or latest_air.get("location", "Chennai"),
        "country": latest_air.get("country", "India"),
        "latitude": latest_air.get("latitude", 13.0827),
        "longitude": latest_air.get("longitude", 80.2707),
        "total_air": total_air,
        "total_water": total_water,
        "latest_air": latest_air,
        "latest_water": latest_water,
        "air_trend": air_trend,
        "water_trend": water_trend,
        "air_distribution": air_distribution,
        "water_distribution": water_distribution,
        "locations_list": locations_list
    }


def seed_initial_records_if_empty():
    """
    Seeds realistic location-based multi-city records if the database is fresh.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM AIR_QUALITY_RECORDS")
    air_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM WATER_QUALITY_RECORDS")
    water_count = cursor.fetchone()[0]
    conn.close()

    if air_count == 0:
        base_time = datetime.now() - timedelta(days=4)
        sample_air = [
            ("Chennai", "India", 13.0827, 80.2707, 38.0, 75.0, 3.5, 42.0, 25.0, 40.0, 107, "Unhealthy for Sensitive Groups", "Unhealthy for Sensitive Groups", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")),
            ("London", "United Kingdom", 51.5074, -0.1278, 9.5, 16.2, 0.35, 21.0, 2.5, 48.0, 40, "Good", "Good", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(hours=10)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Tokyo", "Japan", 35.6895, 139.6917, 11.2, 22.0, 0.42, 24.5, 3.1, 42.0, 47, "Good", "Good", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(hours=16)).strftime("%Y-%m-%d %H:%M:%S")),
            ("New York", "United States", 40.7128, -74.0060, 10.5, 18.4, 0.38, 22.0, 4.2, 51.0, 44, "Good", "Good", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(days=1, hours=4)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Dubai", "United Arab Emirates", 25.2048, 55.2708, 48.0, 115.0, 1.25, 38.0, 14.5, 62.0, 131, "Unhealthy for Sensitive Groups", "Unhealthy for Sensitive Groups", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(days=1, hours=14)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Madurai", "India", 9.9252, 78.1198, 28.0, 62.0, 2.4, 32.0, 18.0, 38.0, 85, "Moderate", "Moderate", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(days=2, hours=4)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Coimbatore", "India", 11.0168, 76.9558, 18.0, 42.0, 1.5, 22.0, 14.0, 28.0, 63, "Moderate", "Moderate", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(days=2, hours=14)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Delhi", "India", 28.6139, 77.2090, 142.0, 265.0, 12.0, 115.0, 68.0, 85.0, 196, "Unhealthy", "Unhealthy", "Copernicus CAMS (Open-Meteo)", (base_time + timedelta(days=3, hours=4)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Paris", "France", 48.8566, 2.3522, 12.0, 20.5, 0.40, 26.0, 3.0, 46.0, 50, "Good", "Good", "Copernicus CAMS (Open-Meteo)", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        ]
        for row in sample_air:
            insert_air_record(
                location=row[0], country=row[1], latitude=row[2], longitude=row[3],
                pm25=row[4], pm10=row[5], co=row[6], no2=row[7], so2=row[8], o3=row[9],
                aqi=row[10], category=row[11], prediction=row[12], data_source=row[13], timestamp=row[14]
            )

    if water_count == 0:
        base_time = datetime.now() - timedelta(days=4)
        sample_water = [
            ("Chennai", "India", 13.0827, 80.2707, 7.6, 6.8, 2.8, 6.5, 380.0, 2.6, 42.4, "Good", "Good", "TNPCB (Adyar River Basin)", "Historical", (base_time + timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S")),
            ("London", "United Kingdom", 51.5074, -0.1278, 7.5, 8.6, 1.8, 4.1, 240.0, 1.8, 24.5, "Excellent", "Excellent", "UK Environment Agency (River Thames)", "Historical", (base_time + timedelta(hours=11)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Tokyo", "Japan", 35.6895, 139.6917, 7.3, 8.8, 1.5, 3.6, 195.0, 1.4, 21.2, "Excellent", "Excellent", "Tokyo Bureau of Environment (Sumida River)", "Historical", (base_time + timedelta(hours=17)).strftime("%Y-%m-%d %H:%M:%S")),
            ("New York", "United States", 40.7128, -74.0060, 7.4, 8.2, 2.1, 4.8, 220.0, 2.1, 28.6, "Good", "Good", "NYC DEP / USGS (Hudson River)", "Historical", (base_time + timedelta(days=1, hours=5)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Dubai", "United Arab Emirates", 25.2048, 55.2708, 7.9, 6.5, 2.9, 7.8, 460.0, 3.1, 48.2, "Good", "Good", "Dubai Municipality Environment Dept", "Historical", (base_time + timedelta(days=1, hours=15)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Madurai", "India", 9.9252, 78.1198, 7.4, 7.1, 2.4, 5.2, 290.0, 2.2, 34.6, "Good", "Good", "TNPCB (Vaigai River Basin)", "Historical", (base_time + timedelta(days=2, hours=5)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Coimbatore", "India", 11.0168, 76.9558, 7.1, 8.4, 1.2, 3.0, 160.0, 1.1, 19.8, "Excellent", "Excellent", "TWAD Board (Siruvani Catchment)", "Historical", (base_time + timedelta(days=2, hours=15)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Delhi", "India", 28.6139, 77.2090, 8.4, 4.2, 6.8, 15.2, 620.0, 7.8, 88.5, "Very Poor", "Very Poor", "DPCC (Yamuna River Basin)", "Historical", (base_time + timedelta(days=3, hours=5)).strftime("%Y-%m-%d %H:%M:%S")),
            ("Paris", "France", 48.8566, 2.3522, 7.6, 7.8, 2.2, 5.0, 280.0, 2.3, 31.0, "Good", "Good", "Eau de Paris (River Seine)", "Historical", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        ]
        for row in sample_water:
            insert_water_record(
                location=row[0], country=row[1], latitude=row[2], longitude=row[3],
                ph=row[4], do=row[5], bod=row[6], cod=row[7], tds=row[8], turbidity=row[9],
                wqi=row[10], category=row[11], prediction=row[12], data_source=row[13], data_type=row[14], timestamp=row[15]
            )
