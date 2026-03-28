import os
import sys
import json
import base64
import hashlib
import subprocess
import platform
import uuid
from datetime import datetime, timedelta

# ==============================================================================
# 1. KONFIGURASI SISTEM LISENSI
# ==============================================================================
SECRET_SALT = "Jawara_System_Super_Secure_V2_2026_Banten" 
APP_NAME = "JawaraSystem"

# Penentuan direktori penyimpanan lisensi berdasarkan OS
if os.name == 'nt':
    DATA_DIR = os.path.join(os.getenv('APPDATA'), APP_NAME)
else:
    # Untuk macOS dan Linux, simpan di folder hidden user (~/.JawaraSystem)
    DATA_DIR = os.path.join(os.path.expanduser('~'), '.' + APP_NAME)

LICENSE_FILE = os.path.join(DATA_DIR, 'sys_config.dat')


# ==============================================================================
# 2. FUNGSI HARDWARE ID (CROSS-PLATFORM & SILENT)
# ==============================================================================
def get_machine_id():
    """
    Mengambil UUID Hardware secara SILENT (Tanpa Popup CMD) dan Lintas OS.
    """
    system = platform.system()
    machine_uuid = ""

    try:
        if system == 'Windows':
            # --- WINDOWS: Sembunyikan jendela CMD ---
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            cmd = 'wmic csproduct get uuid'
            output = subprocess.check_output(cmd, startupinfo=startupinfo).decode()
            machine_uuid = output.split('\n')[1].strip()
            
        elif system == 'Darwin':
            # --- MAC OS: Ambil IOPlatformUUID ---
            cmd = "ioreg -rd1 -c IOPlatformExpertDevice | grep IOPlatformUUID"
            output = subprocess.check_output(cmd, shell=True).decode()
            # Hasil output: "IOPlatformUUID" = "XXXX-XXXX-XXXX-XXXX"
            machine_uuid = output.split('=')[1].strip().replace('"', '')
            
        elif system == 'Linux':
            # --- LINUX: Ambil dari machine-id ---
            with open('/etc/machine-id', 'r') as f:
                machine_uuid = f.read().strip()
        else:
            # Fallback OS tidak dikenal
            machine_uuid = str(uuid.getnode())

        # Enkripsi UUID asli agar formatnya rapi dan tidak terlalu panjang di UI
        hashed_id = hashlib.md5(machine_uuid.encode('utf-8')).hexdigest().upper()
        return hashed_id[:12]

    except Exception as e:
        print(f"[!] Warning pembacaan ID: {e}")
        # Fallback Darurat jika gagal membaca hardware (menggunakan MAC Address)
        fallback_id = hashlib.md5(str(uuid.getnode()).encode('utf-8')).hexdigest().upper()
        return f"{fallback_id[:8]}"


def generate_key_from_id(machine_id):
    """
    Membuat Kode Aktivasi (16 Karakter) berdasarkan Machine ID + Salt.
    """
    raw_string = f"{machine_id}{SECRET_SALT}FULL_VERSION"
    hashed = hashlib.sha256(raw_string.encode()).hexdigest().upper()
    return hashed[:16]


# ==============================================================================
# 3. FUNGSI MANAJEMEN LISENSI (BACA, TULIS, VALIDASI)
# ==============================================================================
def init_license():
    """Inisialisasi file lisensi saat aplikasi pertama kali dijalankan."""
    if not os.path.exists(DATA_DIR): 
        os.makedirs(DATA_DIR)
        
    if not os.path.exists(LICENSE_FILE):
        data = {
            "install_date": datetime.now().strftime("%Y-%m-%d"), 
            "status": "trial",
            "activation_date": None 
        }
        _write_license(data)


def check_license_validity():
    """
    Mengecek status lisensi saat ini.
    Return: (IsValid [Boolean], Info [Dictionary])
    """
    if not os.path.exists(LICENSE_FILE): 
        init_license()
    
    try:
        data = _read_license()
        today = datetime.now()
        
        # --- LOGIKA FULL VERSION (1 TAHUN) ---
        if data.get("status") == "full":
            act_date_str = data.get("activation_date")
            
            # Fallback ke install_date jika aktivasi dilakukan di versi sebelumnya
            if not act_date_str: 
                act_date = datetime.strptime(data.get("install_date"), "%Y-%m-%d")
            else:
                act_date = datetime.strptime(act_date_str, "%Y-%m-%d")
            
            # Hitung Expired 365 Hari sejak Aktivasi
            expiry_date = act_date + timedelta(days=365)
            days_left = (expiry_date - today).days
            
            if days_left < 0:
                return False, {'type': 'EXPIRED_FULL', 'days_left': 0}
            
            return True, {'type': 'FULL', 'days_left': days_left}

        # --- LOGIKA TRIAL (30 HARI) ---
        else:
            start_date = datetime.strptime(data.get("install_date"), "%Y-%m-%d")
            days_used = (today - start_date).days
            MAX_TRIAL = 30
            
            if days_used > MAX_TRIAL:
                return False, {'type': 'EXPIRED_TRIAL', 'days_left': 0}
            
            return True, {'type': 'TRIAL', 'days_left': (MAX_TRIAL - days_used)}
            
    except Exception as e:
        print(f"[!] Error pengecekan lisensi: {e}")
        return False, {'type': 'ERROR', 'days_left': 0}


def activate_license(input_key):
    """
    Memvalidasi input kode aktivasi dari user.
    """
    my_id = get_machine_id()
    expected_key = generate_key_from_id(my_id)
    clean_input = input_key.strip().upper().replace("-", "")
    
    if clean_input == expected_key:
        current_data = _read_license()
        current_data['status'] = 'full'
        current_data['activation_date'] = datetime.now().strftime("%Y-%m-%d") 
        _write_license(current_data)
        return True, "Aktivasi Berhasil! Lisensi Jawara System berlaku selama 1 tahun."
    else:
        return False, "Kode Aktivasi Salah. Silakan periksa kembali."


def reset_license():
    """Mereset lisensi (Hanya untuk keperluan developer/testing)."""
    if os.path.exists(LICENSE_FILE):
        os.remove(LICENSE_FILE)
        return True, "File lisensi berhasil dihapus (Reset ke Trial)."
    return False, "File lisensi tidak ditemukan."


# ==============================================================================
# 4. FUNGSI ENKRIPSI I/O (INTERNAL)
# ==============================================================================
def _write_license(data):
    """Menyimpan data JSON ke file dengan Base64 Encoding."""
    encoded = base64.b64encode(json.dumps(data).encode())
    with open(LICENSE_FILE, 'wb') as f: 
        f.write(encoded)


def _read_license():
    """Membaca dan men-decode data dari file lisensi."""
    with open(LICENSE_FILE, 'rb') as f: 
        return json.loads(base64.b64decode(f.read()).decode())