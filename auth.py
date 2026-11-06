import subprocess
import platform
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from flask_login import login_user, logout_user, current_user
from flask_bcrypt import Bcrypt
from models import db, User, LoginLog

auth_bp = Blueprint('auth', __name__)
bcrypt = Bcrypt()

def get_machine_code():
    """
    Mengambil ID unik hardware. 
    Mencoba mendapatkan Serial Number Motherboard, jika gagal menggunakan UUID BIOS.
    """
    try:
        system = platform.system()
        if system == "Windows":
            # Cara 1: Serial Number Motherboard
            cmd = 'wmic baseboard get serialnumber'
            serial = subprocess.check_output(cmd, shell=True).decode().split('\n')[1].strip()
            
            if not serial or "None" in serial or "Default" in serial:
                # Cara 2: UUID System (Fallback)
                cmd = 'wmic csproduct get uuid'
                serial = subprocess.check_output(cmd, shell=True).decode().split('\n')[1].strip()
            return serial
        else:
            # Fallback untuk pengembangan di OS lain (Linux/Mac)
            return "NON-WINDOWS-DEV-ID"
    except Exception as e:
        current_app.logger.error(f"Gagal mengambil Machine ID: {str(e)}")
        return "ID-TIDAK-TERDETEKSI"

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Jika sudah login, langsung ke dashboard
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    machine_id = get_machine_code()

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        ip_addr = request.remote_addr
        user_agent = request.headers.get('User-Agent')

        user = User.query.filter_by(username=username).first()

        # 1. CEK LOCKOUT (Proteksi Brute Force)
        if user and user.lockout_until and user.lockout_until > datetime.now():
            time_left = (user.lockout_until - datetime.now()).seconds // 60
            current_app.logger.warning(f"Akses ditolak: Akun {username} terkunci. IP: {ip_addr}")
            flash(f'Akun terkunci sementara. Coba lagi dalam {time_left + 1} menit.', 'danger')
            return render_template('login.html', machine_id=machine_id)

        # 2. VERIFIKASI USER & PASSWORD
        if user and bcrypt.check_password_hash(user.password, password):
            # Cek apakah akun aktif (Penting untuk keamanan Rumah Sakit)
            if user.status != 'Aktif':
                flash('Akun Anda dinonaktifkan. Hubungi Administrator.', 'warning')
                return render_template('login.html', machine_id=machine_id)

            # Reset percobaan login jika sukses
            user.failed_login_attempts = 0
            user.lockout_until = None
            
            # Catat Audit Log (Success)
            log = LoginLog(
                username=username, 
                ip_address=ip_addr, 
                status='Success',
                user_agent=user_agent[:255] # Batasi panjang string
            )
            db.session.add(log)
            db.session.commit()
            
            # Set Sesi Permanen (Sesuai config PERMANENT_SESSION_LIFETIME)
            session.permanent = True
            login_user(user)
            
            current_app.logger.info(f"Login Berhasil: {username} [{user.nama_user}] dari IP {ip_addr}")
            return redirect(url_for('dashboard'))
        
        # 3. LOGIKA GAGAL LOGIN
        else:
            if user:
                user.failed_login_attempts += 1
                # Kunci akun jika salah 5 kali (Configurable)
                max_attempts = int(current_app.config.get('MAX_LOGIN_ATTEMPTS', 5))
                
                if user.failed_login_attempts >= max_attempts:
                    user.lockout_until = datetime.now() + timedelta(minutes=15)
                    current_app.logger.critical(f"AKUN TERKUNCI: {username} mencapai limit percobaan dari IP {ip_addr}")
                    flash('Terlalu banyak percobaan gagal. Akun dikunci 15 menit.', 'danger')
                else:
                    flash(f'Username atau Password salah! (Sisa percobaan: {max_attempts - user.failed_login_attempts})', 'warning')
                
                # Catat Audit Log (Failed)
                log = LoginLog(username=username, ip_address=ip_addr, status='Failed', user_agent=user_agent[:255])
                db.session.add(log)
                db.session.commit()
            else:
                # Jangan beri tahu jika username tidak ada (Mencegah Username Enumeration)
                flash('Username atau Password salah!', 'danger')
            
            current_app.logger.warning(f"Percobaan login GAGAL untuk user: {username} dari IP {ip_addr}")
            
    return render_template('login.html', machine_id=machine_id)

@auth_bp.route('/logout')
def logout():
    username = current_user.username if current_user.is_authenticated else "Unknown"
    current_app.logger.info(f"User Logout: {username}")
    logout_user()
    flash('Anda telah keluar dari sistem.', 'info')
    return redirect(url_for('auth.login'))