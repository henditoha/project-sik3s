import os
import sys
import logging
from datetime import datetime, timedelta
from flask import Flask, render_template, redirect, url_for, request, session, flash
from flask_login import LoginManager, login_required, current_user
from sqlalchemy import func
from dotenv import load_dotenv

# ==============================================================================
# 0. MENCEGAH CRASH DI MODE NO CONSOLE (SANGAT PENTING)
# ==============================================================================
# Jika aplikasi berjalan tanpa terminal, Flask akan crash saat mencoba print log.
# Kita arahkan semua print/log ke os.devnull (dibuang/disenyapkan).
if sys.stdout is None:
    sys.stdout = open(os.devnull, 'w')
if sys.stderr is None:
    sys.stderr = open(os.devnull, 'w')

# Matikan log bawaan dari Flask/Werkzeug
log = logging.getLogger('werkzeug')
log.setLevel(logging.ERROR)

# --- IMPORT MODULE SENDIRI ---
import license_check 
from extensions import db, bcrypt
from models import (
    User, JadwalOperasi, DataPasien, 
    Menu, MenuSub, MenuUser
)

# --- IMPORT BLUEPRINTS ---
from auth import auth_bp
from pasien import pasien_bp
from visit import visit_bp
from jadwal_ot import jadwal_ot_bp
from asesmen_db import asesmen_db_bp
from user_mgmt import user_mgmt_bp
from menu_mgmt import menu_mgmt_bp
from ncp import ncp_bp
from careplan import careplan_bp
from score import score_bp

load_dotenv()

# ==============================================================================
# 1. KONFIGURASI PATH (SANGAT PENTING UNTUK EXE/APP)
# ==============================================================================
def get_app_paths():
    """Menentukan path aplikasi berdasarkan mode (Frozen/Script)."""
    if getattr(sys, 'frozen', False):
        # Mode EXE / APP Mac: Aset web (HTML/CSS) ada di temp folder (_MEIPASS)
        content_dir = sys._MEIPASS
        
        # Deteksi bundle Mac (.app)
        if sys.platform == 'darwin' and 'Contents/MacOS' in sys.executable:
            # Keluar dari bundle .app ke folder tempat .app berada
            base_dir = os.path.abspath(os.path.join(os.path.dirname(sys.executable), '..', '..', '..'))
        else:
            base_dir = os.path.dirname(sys.executable)
    else:
        current_dir = os.path.abspath(os.path.dirname(__file__))
        content_dir = current_dir
        base_dir = current_dir
        
    return content_dir, base_dir

CONTENT_DIR, BASE_DIR = get_app_paths()

# Pastikan folder instance ada di base_dir (bukan di temp)
INSTANCE_FOLDER = os.path.join(BASE_DIR, 'instance')
os.makedirs(INSTANCE_FOLDER, exist_ok=True)

DB_PATH = os.path.join(INSTANCE_FOLDER, 'sik.db')

# ==============================================================================
# 2. INISIALISASI FLASK & LISENSI
# ==============================================================================
license_check.init_license()
GLOBAL_MACHINE_ID = license_check.get_machine_id()

app = Flask(__name__,
            template_folder=os.path.join(CONTENT_DIR, 'templates'),
            static_folder=os.path.join(CONTENT_DIR, 'static'))

app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_PATH}'
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'Kunci_Rahasia_Jawara_System_2026')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {"connect_args": {"timeout": 30}}
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=12)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# ==============================================================================
# 3. EXTENSIONS & BLUEPRINTS
# ==============================================================================
db.init_app(app)
bcrypt.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = "Sesi Anda telah berakhir. Silakan login kembali."
login_manager.session_protection = "strong"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, user_id)

blueprints = [
    auth_bp, pasien_bp, visit_bp, jadwal_ot_bp, asesmen_db_bp,
    user_mgmt_bp, menu_mgmt_bp, ncp_bp, careplan_bp, score_bp
]

for bp in blueprints:
    try:
        app.register_blueprint(bp)
    except Exception as e:
        pass # Disenyapkan agar tidak crash di windowed mode

# ==============================================================================
# 4. GATEKEEPER & LOGIC
# ==============================================================================
def is_whitelisted_endpoint():
    """Cek apakah endpoint saat ini boleh diakses tanpa lisensi/login."""
    if not request.endpoint: 
        return False
        
    whitelist = ['static', 'aktivasi_halaman', 'reset_lisensi', 'auth.', 'cek_db']
    return any(w in request.endpoint for w in whitelist)

@app.before_request
def global_check():
    """Gatekeeper utama: Cek Whitelist -> Cek Lisensi -> Cek Login."""
    if is_whitelisted_endpoint():
        return

    is_valid, info = license_check.check_license_validity()
    
    if 'machine_id' not in session:
        session['machine_id'] = GLOBAL_MACHINE_ID
    
    lic_type = info.get('type', 'TRIAL')
    session['license_status'] = lic_type
    session['license_days'] = info.get('days_left', 0)

    if not is_valid:
        msg = "Masa berlaku lisensi 1 tahun telah habis." if lic_type == 'EXPIRED_FULL' else "Masa percobaan telah habis."
        flash(f"{msg} Silakan aktivasi.", "danger")
        return redirect(url_for('aktivasi_halaman'))

    session.permanent = True
    if not current_user.is_authenticated:
        return redirect(url_for('auth.login', next=request.url))

# ==============================================================================
# 5. ROUTES UTAMA & AKTIVASI
# ==============================================================================
@app.route('/aktivasi', methods=['GET', 'POST'])
def aktivasi_halaman():
    _, info = license_check.check_license_validity()
    status_view = info.get('type', 'TRIAL')

    if request.method == 'POST':
        kode = request.form.get('kode_aktivasi')
        sukses, pesan = license_check.activate_license(kode)
        
        if sukses:
            flash(pesan, "success")
            session.pop('license_status', None)
            session.pop('license_days', None)
            return redirect(url_for('dashboard')) 
        
        flash(pesan, "danger")
            
    return render_template('aktivasi.html', machine_id=GLOBAL_MACHINE_ID, status=status_view)

@app.route('/reset_lisensi')
@login_required 
def reset_lisensi():
    sukses, pesan = license_check.reset_license()
    
    session.pop('license_status', None)
    session.pop('license_days', None)
    
    if sukses:
        flash("RESET BERHASIL: Status kembali ke Trial Hari ke-1.", "warning")
    else:
        flash("RESET GAGAL: " + pesan, "danger")
        
    return redirect(url_for('dashboard'))

@app.route('/')
@app.route('/dashboard')
@login_required
def dashboard():
    date_str = request.args.get('date', datetime.today().strftime('%Y-%m-%d'))
    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        selected_date = datetime.today().date()

    try:
        results = db.session.query(JadwalOperasi, DataPasien.nama)\
            .outerjoin(DataPasien, JadwalOperasi.prn == DataPasien.prn)\
            .filter(JadwalOperasi.tgl_operasi == selected_date)\
            .order_by(JadwalOperasi.jam_mulai.asc()).all()
        
        jadwal_data = []
        for jadwal, nama_pasien in results:
            jadwal.nama_pasien = nama_pasien if nama_pasien else "Pasien Tidak Ditemukan"
            jadwal_data.append(jadwal)
            
    except Exception:
        jadwal_data = []

    return render_template('dashboard.html', jadwal=jadwal_data, current_date=date_str)

# --- CONTEXT PROCESSOR ---
def get_user_menus(username):
    """Helper function to fetch menus from DB."""
    username_lower = func.lower(username)
    
    menus = db.session.query(Menu).join(
        MenuUser, Menu.kd_menu == MenuUser.kd_menu
    ).filter(func.lower(MenuUser.username) == username_lower)\
     .distinct().order_by(Menu.urutan.asc()).all()
    
    submenus = db.session.query(MenuSub).join(
        MenuUser, MenuSub.kd_sub_menu == MenuUser.kd_sub_menu
    ).filter(func.lower(MenuUser.username) == username_lower).distinct().all()
    
    return menus, submenus

@app.context_processor
def inject_menu():
    """Injects menu data into all templates."""
    context_data = {
        'menus': [],
        'submenus': [],
        'machine_id': GLOBAL_MACHINE_ID
    }

    if not current_user.is_authenticated:
        return context_data
    
    try:
        menus, submenus = get_user_menus(current_user.username)
        context_data['menus'] = menus
        context_data['submenus'] = submenus
        return context_data
    except Exception:
        return context_data

# --- ERROR HANDLERS ---
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

# ==============================================================================
# 6. MAIN EXECUTION & AUTO OPEN BROWSER
# ==============================================================================
import threading
import webbrowser
import time

def open_browser(port):
    """Memberi jeda 1 detik agar Flask siap, lalu membuka browser.."""
    time.sleep(1)
    webbrowser.open_new(f'http://127.0.0.1:{port}/')

if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
        except Exception:
            pass # Disenyapkan agar tidak crash

    app_port = 5009
    
    # Hanya buka browser jika ini adalah proses utama (bukan reloader Werkzeug)
    if not os.environ.get("WERKZEUG_RUN_MAIN"):
        threading.Thread(target=open_browser, args=(app_port,), daemon=True).start()

    # Debug wajib False untuk produksi
    app.run(debug=False, host='127.0.0.1', port=app_port)