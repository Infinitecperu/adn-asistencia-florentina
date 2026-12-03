import os, sqlite3, math, base64, uuid
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, Response

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "asistencia.db")
PHOTO_DIR = os.path.join(APP_DIR, "static", "fotos")
os.makedirs(PHOTO_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "CAMBIAR-ANTES-DE-PRODUCCION")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "cambiar123")

# Configuración inicial solicitada para Edificio Florentina.
WORKPLACE_NAME = os.environ.get("WORKPLACE_NAME", "Edificio Florentina")
WORKPLACE_LAT = float(os.environ.get("WORKPLACE_LAT", "-12.112179956923335"))
WORKPLACE_LON = float(os.environ.get("WORKPLACE_LON", "-77.03027622417059"))
GEOFENCE_METERS = float(os.environ.get("GEOFENCE_METERS", "50"))

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS workers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT DEFAULT '',
            active INTEGER DEFAULT 1
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id INTEGER NOT NULL,
            event TEXT NOT NULL,
            recorded_at TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            distance_m REAL NOT NULL,
            photo TEXT NOT NULL,
            FOREIGN KEY(worker_id) REFERENCES workers(id)
        )""")

def haversine(lat1, lon1, lat2, lon2):
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(a))

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapped

@app.route("/")
def index():
    return render_template("index.html", workplace=WORKPLACE_NAME, radius=int(GEOFENCE_METERS))

@app.post("/mark")
def mark():
    code = request.form.get("code", "").strip()
    event = request.form.get("event", "")
    photo_data = request.form.get("photo", "")
    try:
        lat = float(request.form.get("latitude", ""))
        lon = float(request.form.get("longitude", ""))
    except ValueError:
        flash("No se pudo obtener la ubicación GPS. Active los permisos de ubicación.", "error")
        return redirect(url_for("index"))

    if event not in ("ENTRADA", "SALIDA"):
        flash("Tipo de marcación no válido.", "error")
        return redirect(url_for("index"))
    if not photo_data.startswith("data:image/"):
        flash("Debe tomarse una fotografía para registrar la asistencia.", "error")
        return redirect(url_for("index"))
    if WORKPLACE_LAT == 0 or WORKPLACE_LON == 0:
        flash("El administrador debe configurar las coordenadas GPS reales del edificio antes de habilitar marcaciones.", "error")
        return redirect(url_for("index"))

    with db() as con:
        worker = con.execute("SELECT * FROM workers WHERE code=? AND active=1", (code,)).fetchone()
        if not worker:
            flash("Código de trabajador no válido o inactivo. Consulte con administración.", "error")
            return redirect(url_for("index"))

        distance = haversine(lat, lon, WORKPLACE_LAT, WORKPLACE_LON)
        if distance > GEOFENCE_METERS:
            flash(f"Marcación rechazada: está a {int(distance)} m del edificio. El límite permitido es {int(GEOFENCE_METERS)} m.", "error")
            return redirect(url_for("index"))

        try:
            header, encoded = photo_data.split(",", 1)
            raw = base64.b64decode(encoded, validate=True)
            if len(raw) > 5 * 1024 * 1024:
                raise ValueError()
            ext = "png" if "png" in header.lower() else "jpg"
            filename = f"{uuid.uuid4().hex}.{ext}"
            with open(os.path.join(PHOTO_DIR, filename), "wb") as f:
                f.write(raw)
        except Exception:
            flash("La fotografía no es válida. Intente nuevamente.", "error")
            return redirect(url_for("index"))

        now = datetime.now().astimezone().isoformat(timespec="seconds")
        con.execute("""INSERT INTO attendance
            (worker_id,event,recorded_at,latitude,longitude,distance_m,photo)
            VALUES (?,?,?,?,?,?,?)""",
            (worker["id"], event, now, lat, lon, distance, filename))

    flash(f"{event.title()} registrada correctamente para {worker['full_name']}.", "success")
    return redirect(url_for("index"))

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("dashboard"))
        flash("Contraseña incorrecta.", "error")
    return render_template("login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
@admin_required
def dashboard():
    with db() as con:
        workers = con.execute("SELECT * FROM workers ORDER BY full_name").fetchall()
        records = con.execute("""SELECT a.*, w.code, w.full_name, w.role
            FROM attendance a JOIN workers w ON w.id=a.worker_id
            ORDER BY a.id DESC LIMIT 500""").fetchall()
    return render_template("dashboard.html", workers=workers, records=records, workplace=WORKPLACE_NAME)

@app.post("/admin/workers")
@admin_required
def add_worker():
    code = request.form.get("code", "").strip()
    name = request.form.get("full_name", "").strip()
    role = request.form.get("role", "").strip()
    if not code or not name:
        flash("Complete código y nombre del trabajador.", "error")
    else:
        try:
            with db() as con:
                con.execute("INSERT INTO workers(code,full_name,role) VALUES(?,?,?)", (code,name,role))
            flash("Trabajador registrado.", "success")
        except sqlite3.IntegrityError:
            flash("Ese código ya existe.", "error")
    return redirect(url_for("dashboard"))

@app.post("/admin/worker/<int:worker_id>/toggle")
@admin_required
def toggle_worker(worker_id):
    with db() as con:
        con.execute("UPDATE workers SET active=CASE active WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (worker_id,))
    return redirect(url_for("dashboard"))

@app.route("/admin/export.csv")
@admin_required
def export_csv():
    import csv, io
    with db() as con:
        rows = con.execute("""SELECT w.code,w.full_name,w.role,a.event,a.recorded_at,
            a.latitude,a.longitude,round(a.distance_m,1) AS distance_m,a.photo
            FROM attendance a JOIN workers w ON w.id=a.worker_id ORDER BY a.id DESC""").fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Código","Trabajador","Cargo","Marcación","Fecha y hora","Latitud","Longitud","Distancia_m","Fotografía"])
    for row in rows:
        writer.writerow(list(row))
    return Response("\ufeff"+output.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition":"attachment; filename=asistencia_florentina.csv"})

@app.route("/photos/<path:filename>")
@admin_required
def photos(filename):
    return send_from_directory(PHOTO_DIR, filename)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)
