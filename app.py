"""
AI Based Air and Water Quality Prediction System
Main Flask Application

Workflow:
USER -> SELECT OR SEARCH LOCATION -> RESOLVE COORDINATES -> FETCH ENVIRONMENTAL DATA
     -> AQI & WQI CALCULATION -> AI MACHINE LEARNING PREDICTION -> LOCATION ANALYSIS DASHBOARD

Routes:
- /                   : Location Selection & Overview
- /location-analysis  : Automated Location Environmental Assessment
- /dashboard          : Telemetry Dashboard & Interactive Charts
- /air-quality        : Advanced Air Quality Simulator & Manual Parameter Evaluation
- /water-quality      : Advanced Water Quality Simulator & Manual Parameter Evaluation
- /history            : Auditing & Historical Records by Location
- /delete/<type>/<id> : Delete Record Action
- /upload             : Bulk CSV Environmental Dataset Processing
- /download-template  : Download Sample CSV Templates
- /about              : College Mini Project Documentation & Methodology
- /api/dashboard-data : JSON API for real-time Chart.js updates
- /api/search-locations: JSON API for live city search & autocomplete
"""

import os
import io
import math
from datetime import datetime
import pandas as pd
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, jsonify, Response
)

from utils.aqi_calculator import calculate_aqi
from utils.wqi_calculator import calculate_wqi
from utils.prediction import predict_air_quality, predict_water_quality
from utils.geocoding_service import (
    search_location,
    autocomplete_locations,
    POPULAR_GLOBAL_CITIES,
    get_country_flag,
    FALLBACK_GLOBAL_CITIES
)
from utils.air_service import fetch_global_air_quality
from utils.water_service import get_location_water_quality
from utils.location_service import (
    get_popular_cities,
    get_all_supported_cities,
    search_cities,
    get_city_details,
    fetch_location_environmental_data
)
from utils.database import (
    init_db,
    seed_initial_records_if_empty,
    insert_air_record,
    insert_water_record,
    get_air_records,
    get_water_records,
    delete_record,
    get_dashboard_stats
)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'eco_ai_environmental_prediction_key_2026')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5 MB max upload

# Automatically initialize database schema & realistic seeds on boot
with app.app_context():
    init_db()
    seed_initial_records_if_empty()


# ============================================================================
# Routes
# ============================================================================

@app.route('/')
def index():
    """
    Home Page: Worldwide location selection search component with autocomplete,
    popular international city quick-selectors, Leaflet world overview, and system workflow.
    """
    popular_cities = POPULAR_GLOBAL_CITIES
    all_cities = list(FALLBACK_GLOBAL_CITIES.values())
    return render_template(
        'index.html',
        active_page='home',
        popular_cities=popular_cities,
        all_cities=all_cities
    )


@app.route('/location-analysis', methods=['GET', 'POST'])
def location_analysis():
    """
    Global Location-Driven Workflow:
    1. Geocodes city to worldwide coordinates (Latitude, Longitude, Country).
    2. Fetches live real-time air quality from Copernicus / Open-Meteo API.
    3. Evaluates water quality:
       - If real-time in-situ data is unavailable, explicitly informs the user
       - Employs historical monitoring station telemetry or ML-estimated water profile
       - Clearly labels output as 'Historical' or 'Predicted Water Quality'
    4. Computes standard EPA/CPCB AQI and Weighted Arithmetic WQI.
    5. Runs dual Random Forest ML classifiers for atmospheric and aquatic safety.
    6. Stores records in SQLite with country, coordinates, data_source, and data_type.
    7. Displays interactive Leaflet map and comprehensive assessment dashboard.
    """
    city = request.values.get('city', 'Chennai').strip()
    if not city:
        city = 'Chennai'

    # 1. Geocode location worldwide (or accept explicit coordinates if supplied by autocomplete)
    req_lat = request.values.get('lat')
    req_lon = request.values.get('lon')
    if req_lat is not None and req_lon is not None:
        try:
            lat_f = round(float(req_lat), 4)
            lon_f = round(float(req_lon), 4)
            country = request.values.get('country') or 'Global Site'
            geo = {
                "city": city,
                "country": country,
                "latitude": lat_f,
                "longitude": lon_f,
                "flag": get_country_flag(request.values.get('country_code', '')),
                "found": True
            }
        except (ValueError, TypeError):
            geo = search_location(city)
    else:
        geo = search_location(city)

    if not geo.get("found", True):
        flash(geo.get("error", f"Location '{city}' could not be resolved."), "warning")
        return redirect(url_for('index'))

    # 2. Fetch live atmospheric telemetry (Open-Meteo Air Quality API)
    air_params, air_source, air_timestamp = fetch_global_air_quality(
        geo['latitude'], geo['longitude'], geo['city']
    )

    # 3. Calculate AQI & ML inference if air data is available
    if air_params:
        air_result = calculate_aqi(air_params)
        air_ml = predict_air_quality(air_params)
        air_record_id = insert_air_record(
            location=geo['city'],
            country=geo['country'],
            latitude=geo['latitude'],
            longitude=geo['longitude'],
            pm25=air_params['pm25'],
            pm10=air_params['pm10'],
            co=air_params['co'],
            no2=air_params['no2'],
            so2=air_params['so2'],
            o3=air_params['o3'],
            aqi=air_result['aqi'],
            category=air_result['category'],
            prediction=air_ml['prediction'],
            data_source=air_source,
            data_type="Modelled Telemetry (Copernicus CAMS)"
        )
    else:
        air_result = None
        air_ml = None
        air_record_id = None

    # 4. Fetch water quality (Verified Monitoring Station Observations or Unavailable)
    water_info = get_location_water_quality(
        geo['city'], geo['country'], geo['latitude'], geo['longitude']
    )
    water_params = water_info.get('water_params')

    # 5. Calculate WQI & ML inference if verified water parameters are available
    if water_params and water_info.get("available", False):
        water_result = calculate_wqi(water_params)
        water_ml = predict_water_quality(water_params)
        water_record_id = insert_water_record(
            location=geo['city'],
            country=geo['country'],
            latitude=geo['latitude'],
            longitude=geo['longitude'],
            ph=water_params['ph'],
            do=water_params['do'],
            bod=water_params['bod'],
            cod=water_params['cod'],
            tds=water_params['tds'],
            turbidity=water_params['turbidity'],
            wqi=water_result['wqi'],
            category=water_result['category'],
            prediction=water_ml['prediction'],
            data_source=water_info['data_source'],
            data_type=water_info['data_type']
        )
    else:
        water_result = None
        water_ml = None
        water_record_id = None

    now_str = datetime.now().strftime("%B %d, %Y - %I:%M %p")

    # City info structure for template compatibility
    city_info = {
        "name": geo['city'],
        "country": geo['country'],
        "country_code": geo.get('country_code', 'XX'),
        "flag": geo.get('flag', '🌍'),
        "state": geo.get('admin1') or geo['country'],
        "latitude": geo['latitude'],
        "longitude": geo['longitude'],
        "description": f"Global environmental monitoring node in {geo['city']}, {geo['country']}."
    }

    return render_template(
        'location_analysis.html',
        active_page='location',
        geo=geo,
        city_info=city_info,
        popular_cities=POPULAR_GLOBAL_CITIES,
        air_params=air_params,
        air_result=air_result,
        air_ml=air_ml,
        air_source=air_source,
        air_timestamp=air_timestamp,
        water_params=water_params,
        water_result=water_result,
        water_ml=water_ml,
        water_info=water_info,
        air_record_id=air_record_id,
        water_record_id=water_record_id,
        timestamp=now_str
    )


@app.route('/dashboard')
def dashboard():
    """
    Dashboard: Displays current location context, KPI metrics,
    and Chart.js visualizations (filterable by city).
    """
    location = request.args.get('location', '').strip()
    stats = get_dashboard_stats(location=location or None)
    return render_template('dashboard.html', active_page='dashboard', stats=stats)


@app.route('/air-quality', methods=['GET', 'POST'])
def air_quality():
    """
    Advanced Air Quality Simulator / Manual Entry:
    Retained for advanced testing, manual parameter experimentation, and laboratory calibration.
    """
    result = None
    ml_prediction = None
    record_id = None
    city = request.values.get('city', 'Chennai (Manual Test)').strip()

    if request.method == 'POST':
        try:
            params = {}
            for field in ['pm25', 'pm10', 'co', 'no2', 'so2', 'o3']:
                raw_val = request.form.get(field, '').strip()
                if not raw_val:
                    flash(f"Please provide a valid value for {field.upper()}.", "warning")
                    return render_template('air_quality.html', active_page='air')

                val = float(raw_val)
                if val < 0:
                    flash(f"Negative concentration not permitted for {field.upper()}.", "danger")
                    return render_template('air_quality.html', active_page='air')

                params[field] = val

            city = request.form.get('location', 'Manual Input').strip() or 'Manual Input'
            city_details = get_city_details(city)

            result = calculate_aqi(params)
            ml_prediction = predict_air_quality(params)

            record_id = insert_air_record(
                location=city,
                latitude=city_details['latitude'],
                longitude=city_details['longitude'],
                pm25=params['pm25'],
                pm10=params['pm10'],
                co=params['co'],
                no2=params['no2'],
                so2=params['so2'],
                o3=params['o3'],
                aqi=result['aqi'],
                category=result['category'],
                prediction=ml_prediction['prediction']
            )

            flash(f"Air quality analysis complete. Recorded as entry #{record_id} for {city}.", "success")

        except ValueError:
            flash("Invalid input format. Please enter numeric concentrations.", "danger")
        except Exception as e:
            flash(f"An unexpected error occurred during processing: {str(e)}", "danger")

    return render_template(
        'air_quality.html',
        active_page='air',
        result=result,
        ml_prediction=ml_prediction,
        record_id=record_id,
        current_city=city
    )


@app.route('/water-quality', methods=['GET', 'POST'])
def water_quality():
    """
    Advanced Water Quality Simulator / Manual Entry:
    Retained for advanced testing, manual parameter experimentation, and laboratory calibration.
    """
    result = None
    ml_prediction = None
    record_id = None
    city = request.values.get('city', 'Chennai (Manual Test)').strip()

    if request.method == 'POST':
        try:
            params = {}
            for field in ['ph', 'do', 'bod', 'cod', 'tds', 'turbidity']:
                raw_val = request.form.get(field, '').strip()
                if not raw_val:
                    flash(f"Please provide a valid value for {field.upper()}.", "warning")
                    return render_template('water_quality.html', active_page='water')

                val = float(raw_val)
                if val < 0:
                    flash(f"Negative value not permitted for {field.upper()}.", "danger")
                    return render_template('water_quality.html', active_page='water')

                if field == 'ph' and (val < 0 or val > 14):
                    flash("pH must be on the scale between 0.0 and 14.0.", "danger")
                    return render_template('water_quality.html', active_page='water')

                params[field] = val

            city = request.form.get('location', 'Manual Input').strip() or 'Manual Input'
            city_details = get_city_details(city)

            result = calculate_wqi(params)
            ml_prediction = predict_water_quality(params)

            record_id = insert_water_record(
                location=city,
                latitude=city_details['latitude'],
                longitude=city_details['longitude'],
                ph=params['ph'],
                do=params['do'],
                bod=params['bod'],
                cod=params['cod'],
                tds=params['tds'],
                turbidity=params['turbidity'],
                wqi=result['wqi'],
                category=result['category'],
                prediction=ml_prediction['prediction']
            )

            flash(f"Water quality analysis complete. Recorded as entry #{record_id} for {city}.", "success")

        except ValueError:
            flash("Invalid input format. Please enter numeric measurements.", "danger")
        except Exception as e:
            flash(f"An unexpected error occurred during processing: {str(e)}", "danger")

    return render_template(
        'water_quality.html',
        active_page='water',
        result=result,
        ml_prediction=ml_prediction,
        record_id=record_id,
        current_city=city
    )


@app.route('/history')
def history():
    """
    Historical Records View:
    - Tabbed navigation (Air / Water)
    - Search by ID, Location, or Category keyword
    - Filter by specific Category or Location
    - Filter by Date range
    - Pagination support (10 entries per page)
    """
    tab = request.args.get('tab', 'air').lower()
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    location = request.args.get('location', '').strip()
    start_date = request.args.get('start_date', '').strip()
    end_date = request.args.get('end_date', '').strip()
    
    try:
        page = max(1, int(request.args.get('page', 1)))
    except ValueError:
        page = 1

    limit = 10
    offset = (page - 1) * limit

    if tab == 'water':
        records, total_count = get_water_records(
            limit=limit, offset=offset, search=search,
            category=category, location=location,
            start_date=start_date, end_date=end_date
        )
    else:
        tab = 'air'
        records, total_count = get_air_records(
            limit=limit, offset=offset, search=search,
            category=category, location=location,
            start_date=start_date, end_date=end_date
        )

    total_pages = max(1, math.ceil(total_count / limit))

    return render_template(
        'history.html',
        active_page='history',
        active_tab=tab,
        records=records,
        total_count=total_count,
        page=page,
        total_pages=total_pages,
        search=search,
        category=category,
        location=location,
        start_date=start_date,
        end_date=end_date
    )


@app.route('/delete/<record_type>/<int:record_id>', methods=['POST'])
def delete_record_route(record_type, record_id):
    """
    Deletes an air or water record from the database.
    """
    if record_type not in ['air', 'water']:
        flash("Invalid record type specified.", "danger")
        return redirect(url_for('history'))

    success = delete_record(record_type, record_id)
    if success:
        flash(f"Successfully deleted {record_type.capitalize()} record #{record_id}.", "success")
    else:
        flash(f"Could not find or delete record #{record_id}.", "warning")

    return redirect(url_for('history', tab=record_type))


@app.route('/upload', methods=['GET', 'POST'])
def upload():
    """
    CSV Bulk Upload:
    - Validates file format and required column headers
    - Iterates rows and validates numerical values
    - Calculates AQI/WQI and runs Random Forest inference
    - Persists every row into SQLite
    - Displays processing summary
    """
    batch_results = None
    dataset_type = request.form.get('dataset_type', 'air')

    if request.method == 'POST':
        if 'file' not in request.files:
            flash("No file part provided in the upload request.", "danger")
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            flash("Please select a valid CSV file to upload.", "warning")
            return redirect(request.url)

        if not file.filename.lower().endswith('.csv'):
            flash("Only CSV (.csv) files are supported for bulk ingestion.", "danger")
            return redirect(request.url)

        try:
            df = pd.read_csv(file)
            rename_map = {col: col.strip().lower().replace('.', '') for col in df.columns}
            df.rename(columns=rename_map, inplace=True)

            if dataset_type == 'air':
                required_cols = {'pm25', 'pm10', 'co', 'no2', 'so2', 'o3'}
                missing = required_cols - set(df.columns)
                if missing:
                    flash(f"CSV missing required columns: {', '.join(missing)}", "danger")
                    return redirect(request.url)

                batch_results = []
                for _, row in df.iterrows():
                    params = {
                        'pm25': max(0.0, float(row['pm25'])),
                        'pm10': max(0.0, float(row['pm10'])),
                        'co': max(0.0, float(row['co'])),
                        'no2': max(0.0, float(row['no2'])),
                        'so2': max(0.0, float(row['so2'])),
                        'o3': max(0.0, float(row['o3']))
                    }
                    loc = str(row.get('location', 'Batch Import')).strip() or 'Batch Import'
                    city_details = get_city_details(loc)

                    calc_res = calculate_aqi(params)
                    pred_res = predict_air_quality(params)

                    insert_air_record(
                        location=loc,
                        latitude=city_details['latitude'],
                        longitude=city_details['longitude'],
                        pm25=params['pm25'],
                        pm10=params['pm10'],
                        co=params['co'],
                        no2=params['no2'],
                        so2=params['so2'],
                        o3=params['o3'],
                        aqi=calc_res['aqi'],
                        category=calc_res['category'],
                        prediction=pred_res['prediction']
                    )

                    batch_results.append({
                        **params,
                        'aqi': calc_res['aqi'],
                        'category': calc_res['category'],
                        'prediction': pred_res['prediction']
                    })

                flash(f"Successfully processed and stored {len(batch_results)} air quality records!", "success")

            else:  # water
                required_cols = {'ph', 'do', 'bod', 'cod', 'tds', 'turbidity'}
                missing = required_cols - set(df.columns)
                if missing:
                    flash(f"CSV missing required columns: {', '.join(missing)}", "danger")
                    return redirect(request.url)

                batch_results = []
                for _, row in df.iterrows():
                    params = {
                        'ph': max(0.0, float(row['ph'])),
                        'do': max(0.0, float(row['do'])),
                        'bod': max(0.0, float(row['bod'])),
                        'cod': max(0.0, float(row['cod'])),
                        'tds': max(0.0, float(row['tds'])),
                        'turbidity': max(0.0, float(row['turbidity']))
                    }
                    loc = str(row.get('location', 'Batch Import')).strip() or 'Batch Import'
                    city_details = get_city_details(loc)

                    calc_res = calculate_wqi(params)
                    pred_res = predict_water_quality(params)

                    insert_water_record(
                        location=loc,
                        latitude=city_details['latitude'],
                        longitude=city_details['longitude'],
                        ph=params['ph'],
                        do=params['do'],
                        bod=params['bod'],
                        cod=params['cod'],
                        tds=params['tds'],
                        turbidity=params['turbidity'],
                        wqi=calc_res['wqi'],
                        category=calc_res['category'],
                        prediction=pred_res['prediction']
                    )

                    batch_results.append({
                        **params,
                        'wqi': calc_res['wqi'],
                        'category': calc_res['category'],
                        'prediction': pred_res['prediction']
                    })

                flash(f"Successfully processed and stored {len(batch_results)} water quality records!", "success")

        except Exception as e:
            flash(f"Failed to process CSV: {str(e)}", "danger")

    return render_template(
        'upload.html',
        active_page='upload',
        batch_results=batch_results,
        dataset_type=dataset_type
    )


@app.route('/download-template/<template_type>')
def download_template(template_type):
    """
    Generates and downloads sample CSV templates for instant user testing.
    """
    if template_type == 'air':
        csv_data = (
            "location,pm25,pm10,co,no2,so2,o3\n"
            "Chennai,9.5,24.0,1.5,20.0,12.0,28.0\n"
            "Madurai,28.0,75.0,6.5,58.0,42.0,52.0\n"
            "Coimbatore,18.0,42.0,1.5,22.0,14.0,28.0\n"
            "Delhi,140.0,260.0,12.0,110.0,65.0,85.0\n"
            "Bangalore,32.0,68.0,3.2,38.0,20.0,35.0\n"
        )
        filename = "sample_air_quality.csv"
    elif template_type == 'water':
        csv_data = (
            "location,ph,do,bod,cod,tds,turbidity\n"
            "Chennai,7.6,6.8,2.8,6.5,380.0,2.6\n"
            "Madurai,7.4,7.1,2.4,5.2,290.0,2.2\n"
            "Coimbatore,7.1,8.4,1.2,3.0,160.0,1.1\n"
            "Delhi,8.4,4.2,6.8,15.2,620.0,7.8\n"
            "Bangalore,7.3,7.2,2.2,5.4,270.0,2.0\n"
        )
        filename = "sample_water_quality.csv"
    else:
        return "Invalid template type", 400

    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={filename}"}
    )


@app.route('/about')
def about():
    """
    About Project: Documentation, mathematical formulas, ML architecture, credits.
    """
    return render_template('about.html', active_page='about')


@app.route('/api/dashboard-data')
def api_dashboard_data():
    """
    REST API endpoint for real-time dashboard Chart.js asynchronous updates.
    Accepts optional ?location= query parameter.
    """
    location = request.args.get('location', '').strip()
    stats = get_dashboard_stats(location=location or None)
    return jsonify(stats)


@app.route('/api/search-locations')
def api_search_locations():
    """
    REST API endpoint for worldwide location search and autocomplete.
    """
    query = request.args.get('q', '').strip()
    results = autocomplete_locations(query)
    return jsonify(results)


@app.route('/api/model-metrics')
def api_model_metrics():
    """
    REST API endpoint exposing verified Random Forest model accuracy and training evaluation metrics.
    """
    from utils.prediction import get_model_metadata
    return jsonify(get_model_metadata())


# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def page_not_found(e):
    return render_template('base.html', content="""
        <div class="text-center py-5">
            <h1 class="display-1 text-danger fw-bold">404</h1>
            <h3 class="text-white mb-3">Environmental Node Not Found</h3>
            <p class="text-muted">The requested page or route does not exist.</p>
            <a href="/" class="btn btn-eco-primary">Return to Home</a>
        </div>
    """), 404


@app.errorhandler(500)
def internal_server_error(e):
    return render_template('base.html', content="""
        <div class="text-center py-5">
            <h1 class="display-1 text-warning fw-bold">500</h1>
            <h3 class="text-white mb-3">Internal Server Processing Error</h3>
            <p class="text-muted">An error occurred while calculating or predicting quality.</p>
            <a href="/" class="btn btn-eco-primary">Return to Home</a>
        </div>
    """), 500


if __name__ == '__main__':
    print("\n" + "="*60)
    print("AI BASED AIR AND WATER QUALITY PREDICTION SYSTEM")
    print("Department of Artificial Intelligence and Data Science Engineering")
    print("Location-Driven Architecture & Predictive Intelligence")
    print("="*60)
    print("[*] Starting Flask application server...")
    print("[*] Server running at: http://127.0.0.1:5000\n")
    app.run(host='127.0.0.1', port=5000, debug=True)
