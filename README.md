# AI Based Air and Water Quality Prediction System
### Global Environmental Monitoring & Predictive Intelligence Platform

**Department of Artificial Intelligence and Data Science Engineering**  
*College Mini Project &bull; Academic Year 2025–2026*

---

## 📌 Project Overview

The **AI Based Air and Water Quality Prediction System** is a worldwide environmental intelligence platform that provides global geocoding, real-time atmospheric telemetry feeds, index calculations, machine learning classification, and aquatic quality audits for any location on Earth.

By connecting live satellite and numerical atmospheric models (Copernicus CAMS & NOAA via Open-Meteo) with standardized EPA/CPCB Breakpoints and Weighted Arithmetic Water Quality Index equations alongside ensemble Machine Learning classifiers (`RandomForestClassifier`), this system provides actionable intelligence, interactive Leaflet world mapping, and clear distinctions between real-time telemetry and machine learning predictions.

---

## 🚀 Key Features

1. **Global Location Search & Geocoding**:
   - Search any city or location worldwide (e.g. *Chennai, London, Tokyo, New York, Dubai, Paris, Singapore, Sydney, Toronto*).
   - Dynamic real-time AJAX autocomplete suggestions with national flags and coordinates.
   - Powered by Open-Meteo Global Geocoding API with instant curated offline fallback caching.

2. **Real-Time Global Air Quality Telemetry**:
   - Integrates live global atmospheric data (Copernicus CAMS & NOAA global models).
   - Criteria criteria pollutants tracked: $\text{PM}_{2.5}$, $\text{PM}_{10}$, $\text{CO}$, $\text{NO}_2$, $\text{SO}_2$, and $\text{O}_3$.
   - Converts CO units from $\mu g/m^3$ to $mg/m^3$ for US EPA / Indian CPCB standard compliance.
   - Prominently displays green **REAL-TIME DATA** badge and provider attribution.

3. **Water Quality Availability Tracking & Honest Distinction**:
   - Addresses real-world in-situ sensor limitations: does **not** fabricate fake live sensor feeds.
   - Displays clear notification: *"Real-time water quality data is currently unavailable for this location."*
   - Uses verified historical hydrological station telemetry (e.g. River Thames for London, Hudson River for NYC, Sumida River for Tokyo, Dubai Creek for Dubai, Adyar/Cooum for Chennai).
   - If historical station data is unavailable, generates a geographically calibrated ML prediction clearly labeled as **"Predicted Water Quality"**.
   - Persistence classifies records as `Historical` or `ML Prediction`.

4. **Interactive Leaflet.js World Map**:
   - Embedded world map powered by Leaflet.js and OpenStreetMap standard tiles (no API keys required).
   - Auto-centers on selected global coordinates with smooth flight animation.
   - Custom glowing markers and interactive status popups showing City, Country, Lat/Lon, AQI, and WQI.

5. **Scientific Index Calculators**:
   - **AQI**: Piecewise linear breakpoint interpolation formula with dominant pollutant identification.
   - **WQI**: Weighted Arithmetic Index method (Brown et al.) with weights normalized to 1.00.

6. **Dual Random Forest Machine Learning Models**:
   - Pre-trained multi-class classifiers trained on extensive environmental datasets with confidence scores.

7. **Global Analytics Dashboard (`/dashboard`)**:
   - Interactive world overview map displaying all recorded nodes worldwide.
   - Distinct sections separating **REAL-TIME ATMOSPHERIC TELEMETRY** vs. **WATER QUALITY & PREDICTIVE ML**.
   - Global city filter switcher, temporal trend line charts, and category distribution doughnuts.

8. **Upgraded SQLite Persistence Layer**:
   - `AIR_QUALITY_RECORDS`: `id, location, country, latitude, longitude, timestamp, pm25, pm10, co, no2, so2, o3, aqi, category, prediction, data_source`
   - `WATER_QUALITY_RECORDS`: `id, location, country, latitude, longitude, timestamp, ph, do, bod, cod, tds, turbidity, wqi, category, prediction, data_source, data_type`
   - Automated zero-downtime database migration with `PRAGMA table_info` and `ALTER TABLE`.

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3, FontAwesome 6 |
| **Mapping Engine** | Leaflet.js 1.9.4, OpenStreetMap standard tiles |
| **Backend** | Python 3.10+, Flask 2.3+ |
| **APIs** | Open-Meteo Geocoding API, Copernicus CAMS & NOAA Air Quality API |
| **Machine Learning** | Scikit-learn (Random Forest Classifier), Joblib |
| **Data Processing** | Pandas, NumPy |
| **Database** | SQLite 3 (Location, Country & Telemetry Indexed) |
| **Visualizations** | Chart.js 4.4 |

---

## 📂 Project Structure

```text
AI_Air_Water_Quality_Prediction/
│
├── app.py                         # Main Flask Application & Global Route Handlers
├── requirements.txt               # Python Dependencies
├── README.md                      # Project Documentation
├── train_models.py                # ML Model Training Pipeline
├── test_global_workflow.py        # 5-City Worldwide Verification Test Suite
├── test_system.py                 # Core Unit Tests
├── test_workflow.py               # 12-Step Location Workflow Verification
├── verify_deep.py                 # Full Architecture Integrity Audit
│
├── database/
│   └── environmental.db           # SQLite Database (with Country, Source & Type metadata)
│
├── datasets/
│   ├── air_quality.csv            # Atmospheric Criteria Pollutant Dataset
│   └── water_quality.csv          # Aquatic Physicochemical Dataset
│
├── models/
│   ├── air_quality_model.pkl      # Trained Air Quality Random Forest Model
│   └── water_quality_model.pkl    # Trained Water Quality Random Forest Model
│
├── static/
│   ├── css/
│   │   └── style.css              # Custom Dark-Mode Modern Environmental Styling
│   └── js/
│       ├── dashboard.js           # Real-Time Chart.js Visualizations
│       └── location_map.js        # Leaflet Interactive World Map Implementation
│
├── templates/
│   ├── base.html                  # Base Template with Navigation & Leaflet CDN
│   ├── index.html                 # Worldwide Search with Autocomplete & Map
│   ├── location_analysis.html     # Live Telemetry, Leaflet Map, Real-Time & AI Badges
│   ├── location_map.html          # Reusable Leaflet Map Container Component
│   ├── dashboard.html             # Global World Map & Synchronized Visualizations
│   ├── history.html               # Auditing Logs with Country, Source & Type Filters
│   ├── air_quality.html           # Advanced Manual Atmospheric Simulator
│   ├── water_quality.html         # Advanced Manual Aquatic Simulator
│   ├── upload.html                # Batch CSV Data Ingestion
│   └── about.html                 # College Mini Project Documentation
│
└── utils/
    ├── __init__.py                # Package Initialization
    ├── aqi_calculator.py          # US EPA / CPCB AQI Breakpoint Formula
    ├── wqi_calculator.py          # Weighted Arithmetic Water Quality Index Formula
    ├── prediction.py              # ML Inference and Confidence Estimation
    ├── geocoding_service.py       # Global Geocoding & Worldwide Autocomplete
    ├── air_service.py             # Live Copernicus / Open-Meteo Air Telemetry
    ├── water_service.py           # Water Availability, Historical Stations & ML Estimate
    ├── location_service.py        # Indian Metropolitan Baselines (Backward Compatible)
    └── database.py                # SQLite Persistence & Schema Migration Engine
```

---

## ⚡ Quick Start & Verification

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Verification Test Suites
```bash
# Verify 5 Target Cities: Chennai, London, Tokyo, New York, Dubai
python test_global_workflow.py

# Verify 12-Step Location Workflow
python test_workflow.py

# Run Full Architecture Audit
python verify_deep.py
```

### 3. Launch the Web Application
```bash
python app.py
```
Open your browser and navigate to: `http://127.0.0.1:5000`

---

## 🌐 Verified Global Test Locations

| Location | Country | Coordinates | Air Data Status | Water Data Status |
| :--- | :--- | :--- | :--- | :--- |
| **Chennai** | India 🇮🇳 | 13.0827° N, 80.2707° E | Live Copernicus CAMS | Historical Station (Adyar/Cooum) |
| **London** | United Kingdom 🇬🇧 | 51.5074° N, -0.1278° E | Live Copernicus CAMS | Historical Station (River Thames) |
| **Tokyo** | Japan 🇯🇵 | 35.6895° N, 139.6917° E | Live Copernicus CAMS | Historical Station (Sumida River) |
| **New York** | United States 🇺🇸 | 40.7128° N, -74.0060° E | Live Copernicus CAMS | Historical Station (Hudson River) |
| **Dubai** | United Arab Emirates 🇦🇪 | 25.2048° N, 55.2708° E | Live Copernicus CAMS | Historical Station (Dubai Creek) |

---

*Designed and Developed for the Department of Artificial Intelligence and Data Science Engineering.*
