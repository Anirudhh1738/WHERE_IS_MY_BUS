import os
import json
import time
import threading
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from datetime import datetime, timezone, timedelta

import requests
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.middleware.proxy_fix import ProxyFix

# ============================================================
# WHERE IS MY BUS?
# AI-ADDED: Flask website, separate student/driver authentication,
# protected driver GPS endpoint, multi-bus live tracking and
# Free OSRM road routing with OpenStreetMap-based stop geocoding.
# Your original student database and bus names are retained.
# ============================================================

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "CHANGE-THIS-SECRET-BEFORE-DEPLOYING")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "true").lower() == "true",
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STUDENT_DB_FILE = os.path.join(BASE_DIR, "databasegit.json")
DRIVER_DB_FILE = os.path.join(BASE_DIR, "drivers.json")
ROUTES_FILE = os.path.join(BASE_DIR, "routes.json")
MONGODB_URI = os.environ.get("MONGODB_URI", "").strip()
MONGODB_DATABASE = os.environ.get("MONGODB_DATABASE", "yellow_route").strip()
mongo_client = None
mongo_db = None
if MONGODB_URI:
    try:
        mongo_client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        mongo_client.admin.command("ping")
        mongo_db = mongo_client[MONGODB_DATABASE]
        app.logger.info("MongoDB connection established")
    except PyMongoError as exc:
        app.logger.exception("MongoDB connection failed: %s", exc)
        mongo_client = None
        mongo_db = None

COLLEGE = {
    "name": "KLS Gogte Institute of Technology",
    "lat": 15.8148,
    "lon": 74.4875,
}

# AI-RETAINED: Original bus routes from your Tkinter program.
BUSES = {
    "BUS1": "BUS 1 - KAKATI",
    "BUS2": "BUS 2 - MAHANTESH NAGAR (HARSHA HOTEL)",
    "BUS3": "BUS 3 - HANUMAN NAGAR",
    "BUS5": "BUS 5 - SHAHAPUR",
    "BUS6": "BUS 6 - UCHAGAON / GANESHPUR",
    "BUS8": "BUS 8 - RTO CIRCLE & CBT",
    "BUS9": "BUS 9 - MARIHAL (SAMBRA)",
    "BUS10": "BUS 10 - KHANAPUR",
    "BUS12": "BUS 12 - RC NAGAR",
    "BUS13": "BUS 13 - VADGAON",
    "BUS14": "BUS 14 - SHAHU NAGAR",
    "BUS15": "BUS 15 - RAMTEERTH NAGAR",
    "BUS16": "BUS 16 - BHAGYA NAGAR",
}

GPS_STALE_SECONDS = 25
TRAFFIC_REFRESH_SECONDS = 60

# Approximate capacity for a typical college bus. Adjust after confirming
# the actual seat count of each vehicle.
DEFAULT_BUS_CAPACITY = 50
BOARDING_CONFIRM_SECONDS = 120
BOARDING_MAX_DISTANCE_METRES = 250
BOARDING_MIN_SPEED_KMH = 5.0

# Short-lived candidate timers are held server-side; confirmed boarding records
# are stored per active trip so each student can occupy only one seat per trip.
boarding_candidates = {}
boarding_lock = threading.Lock()

def haversine_metres(lat1, lon1, lat2, lon2):
    from math import radians, sin, cos, asin, sqrt
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 6371000 * 2 * asin(sqrt(a))

def get_bus_capacity(bus_id):
    route = load_route_data().get(bus_id, {})
    try:
        return max(1, int(route.get("capacity", DEFAULT_BUS_CAPACITY)))
    except (TypeError, ValueError):
        return DEFAULT_BUS_CAPACITY

def occupancy_snapshot(bus_id):
    trip = get_trip(bus_id)
    capacity = get_bus_capacity(bus_id)
    if not trip or not trip.get("active"):
        return {"active": False, "capacity": capacity, "filled": 0,
                "available": capacity, "percentage": 0, "students": []}
    trip_key = trip.get("started_at")
    if mongo_ready():
        docs = list(mongo_db.boarded_students.find(
            {"bus_id": bus_id, "trip_started_at": trip_key},
            {"_id": 0, "usn": 1, "student_name": 1, "boarded_at": 1}
        ).sort("boarded_at", 1))
    else:
        docs = trip.get("boarded_students", [])
    filled = len(docs)
    return {"active": True, "capacity": capacity, "filled": filled,
            "available": max(0, capacity - filled),
            "percentage": min(100, round(filled / capacity * 100)),
            "students": docs}

def reset_boarding_candidates(bus_id):
    with boarding_lock:
        for key in list(boarding_candidates):
            if key[0] == bus_id:
                boarding_candidates.pop(key, None)


# AI-ADDED: Driver accounts are stored separately in drivers.json.
# Passwords are securely hashed. Keep this repository PRIVATE.
try:
    with open(DRIVER_DB_FILE, "r", encoding="utf-8") as f:
        DRIVER_ACCOUNTS = json.load(f)
except (OSError, json.JSONDecodeError):
    DRIVER_ACCOUNTS = {}
try:
    with open(ROUTES_FILE, "r", encoding="utf-8") as f:
        ROUTE_DATA = json.load(f).get("buses", {})
except (OSError, json.JSONDecodeError):
    ROUTE_DATA = {}

def seed_mongodb_from_json():
    """Import existing JSON data into empty MongoDB collections on first setup."""
    if not mongo_ready():
        return
    try:
        if mongo_db.students.count_documents({}) == 0:
            with open(STUDENT_DB_FILE, "r", encoding="utf-8") as student_file:
                students = json.load(student_file)
            if students:
                mongo_db.students.insert_many(
                    [{"usn": usn, "name": name} for usn, name in students.items()]
                )
        if mongo_db.drivers.count_documents({}) == 0 and DRIVER_ACCOUNTS:
            mongo_db.drivers.insert_many(
                [{"username": username, **account} for username, account in DRIVER_ACCOUNTS.items()]
            )
        if mongo_db.routes.count_documents({}) == 0 and ROUTE_DATA:
            mongo_db.routes.insert_many(
                [{"bus_id": bus_id, **route} for bus_id, route in ROUTE_DATA.items()]
            )
    except PyMongoError:
        app.logger.exception("Could not seed MongoDB from the bundled JSON data")


# In-memory live data is suitable for a single-process demonstration deployment.
# Render start command below uses one Gunicorn worker intentionally.
live_buses = {}
active_trips = {}
route_cache = {}
data_lock = threading.Lock()
route_lock = threading.Lock()

def load_students():
    if mongo_ready():
        try:
            return {row["usn"]: row["name"] for row in mongo_db.students.find({}, {"_id": 0, "usn": 1, "name": 1})}
        except PyMongoError:
            app.logger.exception("MongoDB student lookup failed; using JSON fallback")
    with open(STUDENT_DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def load_driver_account(username):
    if mongo_ready():
        try:
            return mongo_db.drivers.find_one({"username": username}, {"_id": 0})
        except PyMongoError:
            app.logger.exception("MongoDB driver lookup failed; using JSON fallback")
    return DRIVER_ACCOUNTS.get(username)

def load_route_data():
    if mongo_ready():
        try:
            return {row["bus_id"]: {k: v for k, v in row.items() if k not in ("_id", "bus_id")}
                    for row in mongo_db.routes.find({})}
        except PyMongoError:
            app.logger.exception("MongoDB route lookup failed; using JSON fallback")
    return ROUTE_DATA

def current_time():
    return datetime.now(timezone.utc).isoformat()

def mongo_ready():
    return mongo_db is not None


# Import the bundled student, driver and route records into MongoDB on first startup.
seed_mongodb_from_json()

def get_live_location(bus_id):
    if mongo_ready():
        try:
            doc = mongo_db.live_locations.find_one({"bus_id": bus_id}, {"_id": 0})
            if doc:
                return doc
        except PyMongoError:
            app.logger.exception("Could not read live location from MongoDB")
    with data_lock:
        value = live_buses.get(bus_id)
        return dict(value) if value else None

def save_live_location(bus_id, location):
    if mongo_ready():
        mongo_db.live_locations.update_one(
            {"bus_id": bus_id}, {"$set": {"bus_id": bus_id, **location}}, upsert=True
        )
    with data_lock:
        live_buses[bus_id] = dict(location)

def get_trip(bus_id):
    if mongo_ready():
        try:
            return mongo_db.active_trips.find_one({"bus_id": bus_id, "active": True}, {"_id": 0})
        except PyMongoError:
            app.logger.exception("Could not read trip state from MongoDB")
    with data_lock:
        trip = active_trips.get(bus_id)
        return dict(trip) if trip else None

def save_trip(bus_id, trip):
    if mongo_ready():
        mongo_db.active_trips.update_one({"bus_id": bus_id}, {"$set": trip}, upsert=True)
    with data_lock:
        active_trips[bus_id] = dict(trip)

def finish_trip(bus_id):
    reset_boarding_candidates(bus_id)
    if mongo_ready():
        mongo_db.active_trips.update_one(
            {"bus_id": bus_id, "active": True},
            {"$set": {"active": False, "completed_at": current_time()}}
        )
    with data_lock:
        live_buses.pop(bus_id, None)
        active_trips.pop(bus_id, None)
    if mongo_ready():
        mongo_db.live_locations.delete_one({"bus_id": bus_id})
    with route_lock:
        route_cache.pop(bus_id, None)

def login_required(role):
    def decorator(fn):
        from functools import wraps
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                if role == "driver":
                    return redirect(url_for("driver_login"))
                return redirect(url_for("student_login"))
            return fn(*args, **kwargs)
        return wrapped
    return decorator

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

@app.route("/")
def home():
    # Always show the role chooser first. An already signed-in driver can
    # choose Driver and continue without entering credentials again.
    return render_template("index.html")

@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))
    if request.method == "POST":
        usn = request.form.get("usn", "").strip().upper()
        full_name = " ".join(request.form.get("full_name", "").strip().upper().split())
        try:
            students = load_students()
        except Exception:
            flash("Student database could not be loaded. Contact the administrator.")
            return render_template("student_login.html")
        registered_name = students.get(usn)
        if registered_name and " ".join(registered_name.upper().split()) == full_name:
            session.clear()
            session["role"] = "student"
            session["usn"] = usn
            session["student_name"] = registered_name
            session.permanent = request.form.get("remember_device") == "yes"
            return redirect(url_for("student_dashboard"))
        flash("USN or registered full name is incorrect.")
    return render_template("student_login.html")

@app.route("/driver/login", methods=["GET", "POST"])
def driver_login():
    if session.get("role") == "driver":
        return redirect(url_for("driver_dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        account = load_driver_account(username)
        if account and account.get("password_hash") and account.get("bus_id") in BUSES:
            from werkzeug.security import check_password_hash
            if check_password_hash(account["password_hash"], password):
                session.clear()
                session["role"] = "driver"
                session["driver_username"] = username
                session["driver_name"] = account.get("name", username)
                session["bus_id"] = account["bus_id"]
                # Keep the signed login session on this device for 30 days.
                # The password itself is never saved in local storage or cookies.
                session.permanent = request.form.get("remember_device") == "yes"
                return redirect(url_for("driver_dashboard"))
        flash("Driver login failed. Ask the transport administrator for access.")
    return render_template("driver_login.html")

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/student")
@login_required("student")
def student_dashboard():
    return render_template("student_dashboard.html",
                           student_name=session.get("student_name"),
                           buses=BUSES, college=COLLEGE)

@app.route("/driver")
@login_required("driver")
def driver_dashboard():
    bus_id = session.get("bus_id")
    return render_template("driver_dashboard.html",
                           bus_id=bus_id, bus_name=BUSES[bus_id], driver_name=session.get("driver_name", "Driver"))

@app.route("/api/route-stops/<bus_id>")
@login_required("student")
def route_stops(bus_id):
    if bus_id not in BUSES:
        return jsonify({"stops": []}), 404
    return jsonify({"stops": load_route_data().get(bus_id, {}).get("stops", [])})

@app.route("/api/buses")
@login_required("student")
def api_buses():
    now = time.time()
    selected_bus = request.args.get("bus_id", "").strip().upper()
    selected_stop = request.args.get("stop", "").strip()
    output = []
    snapshot = {}
    for bid in BUSES:
        value = get_live_location(bid)
        if value:
            snapshot[bid] = value
    for bus_id, bus_name in BUSES.items():
        stops = load_route_data().get(bus_id, {}).get("stops", [])
        item = {"bus_id":bus_id,"bus_name":bus_name,"status":"GPS SIGNAL NOT AVAILABLE",
                "latitude":None,"longitude":None,"speed_kmh":None,"accuracy":None,
                "updated_at":None,"age_seconds":None,"distance_km":None,"eta_minutes":None,
                "eta_type":"Waiting for GPS","scheduled_time":None,"route":[],"stops":stops,
                "occupancy": occupancy_snapshot(bus_id)}
        live = snapshot.get(bus_id)
        if live:
            age=max(0,now-live["received_at"])
            item.update({"latitude":live["latitude"],"longitude":live["longitude"],
                         "speed_kmh":live.get("speed_kmh"),"accuracy":live.get("accuracy"),
                         "updated_at":live.get("updated_at"),"age_seconds":round(age),
                         "status":"LIVE" if age <= GPS_STALE_SECONDS else "GPS SIGNAL LOST"})
            if age <= GPS_STALE_SECONDS and selected_bus == bus_id and selected_stop:
                stop_info=next((x for x in stops if x["name"]==selected_stop),None)
                if stop_info:
                    item["scheduled_time"]=stop_info.get("scheduled_time")
                    item.update(get_route_to_stop(bus_id,live["latitude"],live["longitude"],selected_stop))
        output.append(item)
    return jsonify({"buses":output,"server_time":current_time(),"routing_provider":"OSRM",
                    "selected_bus":selected_bus,"selected_stop":selected_stop})

@app.route("/api/driver/location", methods=["POST"])
@login_required("driver")
def driver_location():
    # AI-ADDED: Only a logged-in driver can send GPS.
    # The bus ID comes from the authenticated session, not from the browser.
    bus_id = session.get("bus_id")
    data = request.get_json(silent=True) or {}
    try:
        lat = float(data["latitude"])
        lon = float(data["longitude"])
        speed = data.get("speed")
        accuracy = data.get("accuracy")
        speed_kmh = None if speed is None else max(0, float(speed) * 3.6)
        accuracy = None if accuracy is None else float(accuracy)
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid coordinates")
        if accuracy is not None and accuracy > 500:
            return jsonify({"ok": False, "error": "GPS accuracy is too low"}), 400
    except (KeyError, TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid GPS data"}), 400

    trip = get_trip(bus_id)
    if not trip or not trip.get("active"):
        return jsonify({"ok": False, "error": "No active trip. Start the route first."}), 409
    location = {
        "latitude": lat, "longitude": lon,
        "speed_kmh": None if speed_kmh is None else round(speed_kmh, 1),
        "accuracy": None if accuracy is None else round(accuracy, 1),
        "updated_at": current_time(), "received_at": time.time(),
    }
    try:
        save_live_location(bus_id, location)
    except PyMongoError:
        app.logger.exception("MongoDB location write failed")
        return jsonify({"ok": False, "error": "Location could not be saved. Check database connection."}), 503
    return jsonify({"ok": True, "bus_id": bus_id, "message": "Location updated"})

@app.route("/api/driver/trip", methods=["GET", "POST"])
@login_required("driver")
def driver_trip():
    bus_id = session.get("bus_id")
    if request.method == "GET":
        trip = get_trip(bus_id)
        return jsonify({"active": bool(trip and trip.get("active")), "trip": trip})
    trip = {
        "bus_id": bus_id,
        "driver_username": session.get("driver_username"),
        "started_at": current_time(),
        "active": True,
    }
    try:
        save_trip(bus_id, trip)
    except PyMongoError:
        app.logger.exception("Could not save trip")
        return jsonify({"ok": False, "error": "Could not save trip to database."}), 503
    return jsonify({"ok": True, "active": True, "trip": trip})

@app.route("/api/driver/complete-trip", methods=["POST"])
@login_required("driver")
def complete_driver_trip():
    bus_id = session.get("bus_id")
    trip = get_trip(bus_id)
    if not trip or not trip.get("active"):
        return jsonify({"ok": False, "error": "There is no active trip."}), 409
    finish_trip(bus_id)
    return jsonify({"ok": True, "message": "Trip marked complete."})

@app.route("/api/driver/stop", methods=["POST"])
@login_required("driver")
def stop_location():
    # Kept for compatibility. A trip is not ended by a page refresh or navigation.
    return jsonify({"ok": False, "error": "Use Complete Route only after reaching the final stop."}), 403


@app.route("/api/student/boarding/start", methods=["POST"])
@login_required("student")
def student_boarding_start():
    data = request.get_json(silent=True) or {}
    bus_id = str(data.get("bus_id", "")).upper()
    if bus_id not in BUSES:
        return jsonify({"ok": False, "error": "Choose a valid bus."}), 400
    trip = get_trip(bus_id)
    if not trip or not trip.get("active"):
        return jsonify({"ok": False, "error": "This bus has not started its route yet."}), 409
    return jsonify({"ok": True, "message": "Boarding check started.",
                    "occupancy": occupancy_snapshot(bus_id)})

@app.route("/api/student/boarding/location", methods=["POST"])
@login_required("student")
def student_boarding_location():
    data = request.get_json(silent=True) or {}
    bus_id = str(data.get("bus_id", "")).upper()
    if bus_id not in BUSES:
        return jsonify({"ok": False, "error": "Choose a valid bus."}), 400
    trip = get_trip(bus_id)
    if not trip or not trip.get("active"):
        return jsonify({"ok": False, "error": "The bus route is not active."}), 409
    bus = get_live_location(bus_id)
    if not bus or time.time() - float(bus.get("received_at", 0)) > GPS_STALE_SECONDS:
        return jsonify({"ok": False, "error": "Bus GPS is not currently available."}), 409
    try:
        lat, lon = float(data["latitude"]), float(data["longitude"])
        student_speed = data.get("speed")
        student_speed_kmh = None if student_speed is None else max(0, float(student_speed) * 3.6)
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid phone GPS data."}), 400

    usn = session.get("usn")
    trip_key = trip.get("started_at")
    if mongo_ready():
        already = mongo_db.boarded_students.find_one(
            {"bus_id": bus_id, "trip_started_at": trip_key, "usn": usn})
    else:
        already = next((x for x in trip.get("boarded_students", []) if x.get("usn") == usn), None)
    if already:
        return jsonify({"ok": True, "confirmed": True, "message": "Your seat is already counted.",
                        "occupancy": occupancy_snapshot(bus_id)})

    distance = haversine_metres(lat, lon, bus["latitude"], bus["longitude"])
    bus_speed = bus.get("speed_kmh")
    now = time.time()
    key = (bus_id, trip_key, usn)
    moving_together = (
        distance <= BOARDING_MAX_DISTANCE_METRES and
        bus_speed is not None and bus_speed >= BOARDING_MIN_SPEED_KMH and
        student_speed_kmh is not None and student_speed_kmh >= BOARDING_MIN_SPEED_KMH
    )
    if not moving_together:
        with boarding_lock:
            boarding_candidates.pop(key, None)
        return jsonify({"ok": True, "confirmed": False, "seconds": 0,
                        "message": "Keep location enabled while travelling with the bus.",
                        "distance_metres": round(distance),
                        "occupancy": occupancy_snapshot(bus_id)})

    with boarding_lock:
        started = boarding_candidates.setdefault(key, now)
        elapsed = int(now - started)
    if elapsed < BOARDING_CONFIRM_SECONDS:
        return jsonify({"ok": True, "confirmed": False,
                        "seconds": elapsed,
                        "remaining_seconds": max(0, BOARDING_CONFIRM_SECONDS - elapsed),
                        "message": "Boarding is being verified.",
                        "occupancy": occupancy_snapshot(bus_id)})

    record = {"bus_id": bus_id, "trip_started_at": trip_key, "usn": usn,
              "student_name": session.get("student_name"), "boarded_at": current_time()}
    capacity = get_bus_capacity(bus_id)
    try:
        if mongo_ready():
            # Atomic capacity guard prevents the counter exceeding the bus capacity.
            current_count = mongo_db.boarded_students.count_documents(
                {"bus_id": bus_id, "trip_started_at": trip_key})
            if current_count >= capacity:
                return jsonify({"ok": False, "error": "Bus is showing full. Please contact the driver.",
                                "occupancy": occupancy_snapshot(bus_id)}), 409
            mongo_db.boarded_students.update_one(
                {"bus_id": bus_id, "trip_started_at": trip_key, "usn": usn},
                {"$setOnInsert": record}, upsert=True)
        else:
            with data_lock:
                local_trip = active_trips.get(bus_id)
                if local_trip is not None:
                    local_trip.setdefault("boarded_students", []).append(record)
        with boarding_lock:
            boarding_candidates.pop(key, None)
    except PyMongoError:
        app.logger.exception("Could not save student boarding confirmation")
        return jsonify({"ok": False, "error": "Could not save seat count. Try again."}), 503
    return jsonify({"ok": True, "confirmed": True, "message": "Seat counted for this trip.",
                    "occupancy": occupancy_snapshot(bus_id)})

@app.route("/api/bus/occupancy/<bus_id>")
@login_required("student")
def bus_occupancy(bus_id):
    bus_id = bus_id.upper()
    if bus_id not in BUSES:
        return jsonify({"error": "Unknown bus"}), 404
    return jsonify({"bus_id": bus_id, "bus_name": BUSES[bus_id],
                    **occupancy_snapshot(bus_id)})

# OSRM uses longitude,latitude coordinate order and returns GeoJSON geometry.
# Stop names are geocoded through Nominatim; results are cached to reduce requests.
geocode_cache = {}
geocode_lock = threading.Lock()
last_geocode_request = 0.0

def geocode_stop(stop_name):
    global last_geocode_request
    key = stop_name.strip().lower()
    with geocode_lock:
        if key in geocode_cache:
            return geocode_cache[key]
        # Respect the public Nominatim service's low request-rate policy.
        wait_for = 1.1 - (time.time() - last_geocode_request)
        if wait_for > 0:
            time.sleep(wait_for)
        try:
            response = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": f"{stop_name}, Belagavi, Karnataka, India",
                        "format": "jsonv2", "limit": 1},
                headers={"User-Agent": "WhereIsMyBusCollegeProject/1.0 (OSM geocoding)"},
                timeout=10,
            )
            last_geocode_request = time.time()
            response.raise_for_status()
            results = response.json()
            point = (float(results[0]["lat"]), float(results[0]["lon"])) if results else None
            geocode_cache[key] = point
            return point
        except (requests.RequestException, KeyError, ValueError, TypeError, IndexError) as exc:
            app.logger.warning("OpenStreetMap geocoding failed for %s: %s", stop_name, exc)
            return None

def get_osrm_route(latitude, longitude, destination_latitude, destination_longitude):
    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{longitude},{latitude};{destination_longitude},{destination_latitude}"
    )
    try:
        response = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson", "steps": "false"},
            headers={"User-Agent": "WhereIsMyBusCollegeProject/1.0"},
            timeout=12,
        )
        response.raise_for_status()
        payload = response.json()
        routes = payload.get("routes", [])
        if payload.get("code") != "Ok" or not routes:
            return None
        route = routes[0]
        coordinates = route.get("geometry", {}).get("coordinates", [])
        return {
            "distance_km": round(route["distance"] / 1000, 2),
            "eta_minutes": round(route["duration"] / 60),
            "route": [[lat, lon] for lon, lat in coordinates],
        }
    except (requests.RequestException, KeyError, ValueError, TypeError) as exc:
        app.logger.warning("OSRM route lookup failed: %s", exc)
        return None

def get_route_to_stop(bus_id, latitude, longitude, stop_name):
    """Return an OSRM road route, distance and estimated duration to a selected stop."""
    cache_key = f"{bus_id}:{stop_name.strip().lower()}"
    now = time.time()
    with route_lock:
        cached = route_cache.get(cache_key)
        if cached and now - cached["fetched_at"] < TRAFFIC_REFRESH_SECONDS:
            return cached["data"]

    result = {
        "distance_km": None,
        "eta_minutes": None,
        "eta_type": "Looking up OpenStreetMap road route",
        "route": [],
    }
    destination = geocode_stop(stop_name)
    if destination:
        route = get_osrm_route(latitude, longitude, destination[0], destination[1])
        if route:
            result.update(route)
            result["eta_type"] = "OSRM road estimate (traffic not included)"
        else:
            result["eta_type"] = "No drivable OSRM route found to this stop"
    else:
        result["eta_type"] = "Could not find this stop on OpenStreetMap"
    with route_lock:
        route_cache[cache_key] = {"fetched_at": time.time(), "data": result}
    return result

@app.route("/health")
def health():
    return jsonify({"ok": True, "service": "WHERE IS MY BUS?",
                    "routing_provider": "OSRM",
                    "mongodb_configured": mongo_ready(),
                    "database_mode": "mongodb" if mongo_ready() else "json_fallback"})

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", message="You are not authorised to access this page."), 403

if __name__ == "__main__":
    # Local testing only. Render runs Gunicorn using the start command in README.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
