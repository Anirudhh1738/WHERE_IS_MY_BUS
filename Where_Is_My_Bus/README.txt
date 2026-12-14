WHERE IS MY BUS? - UPDATED WEB DEPLOYMENT PACKAGE

WHAT IS INCLUDED
- Student login using the existing databasegit.json (unchanged).
- Separate driver login using drivers.json with hashed passwords.
- 13 buses and stops copied from the supplied KLS GIT morning pickup timetable (Monday-Saturday, 8:55 AM-9:50 AM).
- Student selects a bus and a pickup stop and sees live driver speed, distance to that stop, and ETA when the driver is sharing GPS.
- Driver can share GPS only for their assigned bus.
- Leaflet / OpenStreetMap map.

IMPORTANT: EXACT ARRIVAL ESTIMATES

DRIVER LOGIN
Open drivers.json for usernames. Passwords are intentionally stored as hashes, not readable text. Demo passwords follow the format AREA DRIVER (for example KAKATI DRIVER). These are weak demonstration passwords; replace them with unique strong passwords before real use. Use the included password reset helper or ask for a regenerated drivers.json if you want stronger credentials.

DEPLOY TO RENDER
1. Upload the contents of this folder to the root of your PRIVATE GitHub repository. Do not upload the outer ZIP.
2. Render -> New -> Web Service -> connect the repository. Root Directory: blank.
3. Runtime Python 3. Build: pip install -r requirements.txt
4. Start: gunicorn --workers 1 --threads 8 --timeout 120 app:app
6. Deploy. Check /health.

SECURITY AND LIMITATIONS
- Keep GitHub repository PRIVATE because databasegit.json contains student USNs and names.
- Driver passwords in this demonstration are simple. Replace them before public use.
- Keep the driver browser page open with location permission. Background GPS may be paused by the phone.
- Live GPS is held in server memory. A Render restart clears current live positions. This is a demo deployment, not production-grade fleet infrastructure.
- Driver phone contacts from the paper timetable are not exposed on the student website.
- The exact original yellow_route.py was not included in the available project files. See ORIGINAL_CODE_PRESERVATION.txt.


LOGIN UPDATE
------------
The home page first asks the visitor to choose Student or Driver.
Driver login now includes "Remember this device" (checked by default).
When selected, the driver remains signed in on that browser for up to 30 days.
The app stores a signed session cookie, NOT the driver's password.
Uncheck the option on a shared/public phone. Use Logout to end the session.
After logout, the home page shows the Student / Driver choice again.


MONGODB ATLAS + GOOGLE MAPS SETUP
---------------------------------
1. Create a MongoDB Atlas cluster and a database user.
2. In Atlas, allow network access from your hosting service. For a quick demo,
   Atlas can allow 0.0.0.0/0, but use strong credentials and least privilege.
3. Copy the Atlas connection string. Replace <password> with the database
   user's password, URL-encode special characters, and set Render environment
   variable MONGODB_URI to that value.
4. Set MONGODB_DATABASE to yellow_route.
5. The app uses these MongoDB collections:
   - live_locations: latest GPS point for each bus
   - active_trips: current trip state, retained across reloads/restarts
   - students: student USN and registered name (seeded from databasegit.json)
   - drivers: driver account hashes and assigned bus (seeded from drivers.json)
   - routes: bus stops and timetable (seeded from routes.json)
6. On first connection to an empty database, the app imports student, driver
   and route records from the bundled JSON files. Existing MongoDB collections
   are not overwritten on later restarts. After migration, MongoDB is used
   for these lookups; JSON files remain as a fallback if MongoDB is not set.
7. Set SECRET_KEY to a long random secret on Render.
   add billing, and restrict the key to the required APIs and server IP policy.
9. Redeploy. Check /health; mongodb_configured and google_routes_configured
   should both be true.

LOGIN AND SESSION
-----------------
Student and driver can tick "Remember this device". The app stores a signed,
HTTP-only session cookie for up to 30 days. It does NOT save raw passwords.
Use this only on a personal, trusted phone. Logout clears the session.

GPS / TRIP BEHAVIOUR AND LIMITS
-------------------------------
Starting a route creates an active trip record in MongoDB. The driver dashboard
checks this record on page load and tries to resume GPS after a reload. GPS
updates are saved to MongoDB, so the latest position survives a server restart.
The Complete Route action is intended to be used only at the final stop.

IMPORTANT BROWSER LIMIT:
A normal mobile browser cannot guarantee GPS updates after its tab is closed,
the browser is force-stopped, the phone restarts, or the OS suspends it.
A page reload can restore the trip state, but the browser must still be open
and able to access GPS. To track continuously with the screen off or app closed,
build a native Android app using a foreground location service, or install a
dedicated GPS tracker in the bus. The website cannot technically prevent a
driver from closing the browser or disabling location permissions.

DATABASE NOTE:
This package adds MongoDB persistence for live locations and active trips.
Student records, driver credentials and route definitions are still loaded
from the existing JSON files for compatibility. They can be migrated to
MongoDB in a separate step. Do not upload real student data or credentials
to a public repository.


FREE ROAD ROUTING (OSRM)
------------------------
This version uses the public OSRM demo routing server and OpenStreetMap
Nominatim to find selected stop coordinates. No Google Maps API key or
Google billing setup is required.

The map tiles use OpenStreetMap and the road route/distance/duration are
requested from OSRM. The duration is an estimate based on routing data;
it does NOT include live traffic conditions.

IMPORTANT SERVICE LIMITS:
The public OSRM and Nominatim demo services are shared community services,
not production hosting guarantees. They have usage policies, rate limits
and availability limits. This project caches stop geocoding results, but
a large number of users or frequent route requests may still be limited.
For sustained production use, host your own routing/geocoding services or
use a provider with an appropriate service plan.

Render environment variables:
SECRET_KEY, COOKIE_SECURE=true, MONGODB_URI, MONGODB_DATABASE=yellow_route


NEW FEATURE: AUTOMATIC BUS SEAT OCCUPANCY (DEMONSTRATION)
- Default estimated capacity: 50 seats per bus. Change DEFAULT_BUS_CAPACITY in app.py,
  or add "capacity": <number> to a bus entry in routes.json.
- A student selects the bus and taps "I'm on this bus", then grants browser location.
- The browser sends the student's GPS coordinates while the page remains active.
- The server confirms a seat only after the student's phone remains within 250 metres
  of the bus and both GPS speeds indicate at least 5 km/h for 120 continuous seconds.
- One student USN is counted once per active trip. A new driver trip starts a new count.
- Students can view filled/available seats and a 50-seat visual grid.
- HTTPS is required for browser geolocation. Keep the page open and location permission
  enabled during verification.
- This is an estimate, not proof of physical boarding. GPS drift or a phone travelling
  beside the bus can cause false counts. For reliable use, add driver confirmation,
  QR/NFC check-in, or passenger-counting hardware.
- Runtime verification still requires a deployed website, real phones, and a working
  MongoDB connection. Source syntax checks alone do not prove live GPS/database behavior.
