from extensions import db
from flask_login import UserMixin
from datetime import datetime

# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================
def get_current_time():
    """Mengembalikan string waktu saat ini (untuk kolom tipe String)"""
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

# ==============================================================================
# 1. MASTER ASSESSMENT TABLES (asm_db1 - asm_db5) + LOGIC
# ==============================================================================

class AsmDb1(db.Model):
    __tablename__ = 'asm_db1'
    __table_args__ = {'extend_existing': True}
    
    asm_db1_code = db.Column(db.String(20), primary_key=True)
    asm_db1_name = db.Column(db.String(255))
    has_scoring = db.Column(db.Integer, default=0)
    access_group = db.Column(db.String(255)) 
    tipe_layanan = db.Column(db.String(50))
    
    sub_kategori = db.relationship('AsmDb2', backref='kategori', lazy=True)
    scoring_logic = db.relationship('AsmFormLogic', backref='header', lazy=True, cascade="all, delete-orphan")

class AsmDb2(db.Model):
    __tablename__ = 'asm_db2'
    __table_args__ = {'extend_existing': True}
    
    asm_db1_code = db.Column(db.String(20), db.ForeignKey('asm_db1.asm_db1_code'), primary_key=True)
    asm_db2_code = db.Column(db.String(20), primary_key=True) 
    asm_db2_name = db.Column(db.String(255))
    urutan = db.Column(db.Integer, default=0) 
    layout_mode = db.Column(db.Integer, default=1)

class AsmDb3(db.Model):
    __tablename__ = 'asm_db3'
    __table_args__ = {'extend_existing': True}
    
    asm_db2_code = db.Column(db.String(20), db.ForeignKey('asm_db2.asm_db2_code'), primary_key=True)
    asm_db3_code = db.Column(db.String(20), primary_key=True)
    asm_db3_name = db.Column(db.String(1000))
    datatype = db.Column(db.String(20))
    urutan = db.Column(db.Integer, default=0)

class AsmDb4(db.Model):
    __tablename__ = 'asm_db4'
    __table_args__ = {'extend_existing': True}
    
    asm_db3_code = db.Column(db.String(20), db.ForeignKey('asm_db3.asm_db3_code'), primary_key=True)
    asm_db4_code = db.Column(db.String(20), primary_key=True) 
    asm_db5_code = db.Column(db.Integer, db.ForeignKey('asm_db5.asm_db5_code'))
    
    jawaban = db.relationship('AsmDb5', backref='used_in_questions')

class AsmDb5(db.Model):
    __tablename__ = 'asm_db5'
    __table_args__ = {'extend_existing': True}
    
    asm_db5_code = db.Column(db.Integer, primary_key=True, autoincrement=True)
    asm_db5_name = db.Column(db.String(1000))
    asm_db5_value = db.Column(db.Integer, default=0)

class AsmFormLogic(db.Model):
    __tablename__ = 'asm_form_logic'
    
    logic_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    asm_db1_code = db.Column(db.String(20), db.ForeignKey('asm_db1.asm_db1_code'))
    target_total_field = db.Column(db.String(50))
    target_cat_field = db.Column(db.String(50))
    source_fields = db.Column(db.String(255))
    min_val = db.Column(db.Integer)
    max_val = db.Column(db.Integer)
    result_label = db.Column(db.String(100))
    result_color = db.Column(db.String(20))

    def to_dict(self):
        return {
            'logic_id': self.logic_id,
            'asm_db1_code': self.asm_db1_code,
            'target_total_field': self.target_total_field,
            'target_cat_field': self.target_cat_field,
            'source_fields': self.source_fields,
            'min_val': self.min_val,
            'max_val': self.max_val,
            'result_label': self.result_label,
            'result_color': self.result_color
        }

# ==============================================================================
# 2. DATA PASIEN & KUNJUNGAN
# ==============================================================================

class DataPasien(db.Model):
    __tablename__ = 'data_pasien'
    id_pasien = db.Column(db.Integer, primary_key=True, autoincrement=True)
    prn = db.Column(db.String(10), nullable=False, unique=True)
    nik = db.Column(db.String(16), unique=True)
    nama = db.Column(db.String(500), nullable=False)
    tempat_lahir = db.Column(db.String(100))
    tgl_lahir = db.Column(db.Date)
    jenis_kelamin = db.Column(db.String(20))
    agama = db.Column(db.String(20))
    alamat = db.Column(db.String(255))
    kelurahan = db.Column(db.String(100))
    kecamatan = db.Column(db.String(100))
    kabupaten = db.Column(db.String(100))
    provinsi = db.Column(db.String(100))

class DataVisit(db.Model):
    __tablename__ = 'data_visit'
    id_visit = db.Column(db.Integer, primary_key=True)
    visit_no = db.Column(db.String(20), nullable=False)
    pv_prn = db.Column(db.String(20), nullable=False)
    user = db.Column(db.String(20))
    nama = db.Column(db.String(100))
    tanggal_register = db.Column(db.Date, nullable=False)
    jam_register = db.Column(db.Time, nullable=False)
    tipe_kunjungan = db.Column(db.String(20), nullable=False)
    kode_unit = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    remark = db.Column(db.String(255), nullable=False)
    tanggal_keluar = db.Column(db.Date)
    jam_keluar = db.Column(db.Time)
    tanggal_pindah_kamar = db.Column(db.Date)
    jam_pindah_kamar = db.Column(db.Time)
    no_kamar = db.Column(db.String(20))

# ==============================================================================
# 3. JADWAL OPERASI, DIAGNOSA & INTERVENSI
# ==============================================================================

class JadwalOperasi(db.Model):
    __tablename__ = 'jadwal_operasi'
    id = db.Column(db.Integer, primary_key=True)
    id_visit = db.Column(db.String(50), nullable=True)
    prn = db.Column(db.String(10), nullable=False)
    tgl_operasi = db.Column(db.Date)
    jam_mulai = db.Column(db.Time)      
    jam_selesai_op = db.Column(db.Time)   
    jam_start_op = db.Column(db.Time)     
    jam_stop_op = db.Column(db.Time)   
    operator = db.Column(db.String(100))
    tindakan = db.Column(db.Text)
    status = db.Column(db.String(20))
    no_kamar_ot = db.Column(db.String(10))

    id_visit = db.Column(db.Integer, db.ForeignKey('data_visit.id_visit'), nullable=True)
    visit = db.relationship('DataVisit', backref='jadwal_ops', foreign_keys=[id_visit])

class DxKeperawatan(db.Model):
    __tablename__ = 'dx_keperawatan'
    kd_kunjungan = db.Column(db.String(14), primary_key=True)
    tanggal_dx = db.Column(db.Date, primary_key=True)
    jam_dx = db.Column(db.String(12), primary_key=True)
    kd_diagnosa = db.Column(db.String(10), primary_key=True)
    nama_diagnosa = db.Column(db.String(255))

class NicDb(db.Model):
    __tablename__ = 'nicdb'
    seqno = db.Column(db.Integer, primary_key=True)
    kd_nic = db.Column(db.String(10))
    kd_diagnosa = db.Column(db.String(255))
    intervensi = db.Column(db.String(255))
    implementasi = db.Column(db.Text)

class NocDb(db.Model):
    __tablename__ = 'nocdb'
    seqno = db.Column(db.Integer, primary_key=True)
    kd_noc = db.Column(db.String(10))
    kd_diagnosa = db.Column(db.String(10))
    noc = db.Column(db.String(255))

# ==============================================================================
# 4. USER, SECURITY & NAVIGASI
# ==============================================================================

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    username = db.Column(db.String(20), primary_key=True)
    password = db.Column(db.String(255))
    nama_user = db.Column(db.String(255))
    level = db.Column(db.String(255))
    unit = db.Column(db.String(100))
    status = db.Column(db.String(20))
    failed_login_attempts = db.Column(db.Integer, default=0)
    lockout_until = db.Column(db.DateTime, nullable=True)

    def get_id(self):
        return self.username

class LoginLog(db.Model):
    __tablename__ = 'login_log'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(20))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(255))
    status = db.Column(db.String(20))     
    machine_id = db.Column(db.String(100)) 

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

class Menu(db.Model):
    __tablename__ = 'menu'
    kd_menu = db.Column(db.String(12), primary_key=True)
    nama_menu = db.Column(db.String(100))
    judul_menu = db.Column(db.String(100))
    urutan = db.Column(db.Integer, default=0)
    icon = db.Column(db.String(20))
    kategori = db.Column(db.String(50), default='UTAMA')
    tipe_layanan = db.Column(db.String(50))
    
    subs = db.relationship('MenuSub', backref='parent', lazy=True, cascade="all, delete-orphan")

class MenuSub(db.Model):
    __tablename__ = 'menu_sub'
    kd_sub_menu = db.Column(db.String(12), primary_key=True)
    kd_menu = db.Column(db.String(12), db.ForeignKey('menu.kd_menu'))
    nama_sub_menu = db.Column(db.String(100))
    link = db.Column(db.String(255))
    icon = db.Column(db.String(40))

class MenuUser(db.Model):
    __tablename__ = 'menu_user'
    username = db.Column(db.String(100), primary_key=True)
    kd_menu = db.Column(db.String(12), primary_key=True)
    kd_sub_menu = db.Column(db.String(12), primary_key=True)

# ==============================================================================
# 5. TRANSAKSI PENGKAJIAN
# ==============================================================================

class Pengkajian(db.Model):
    __tablename__ = 'pengkajian'
    __table_args__ = {'extend_existing': True}

    autonumber = db.Column(db.String(50), primary_key=True)
    seqno = db.Column(db.Integer, primary_key=True)
    kd_kunjungan = db.Column(db.String(50), nullable=False)
    tanggal = db.Column(db.Date, nullable=False)
    jam = db.Column(db.Time)
    nik = db.Column(db.String(50))
    asm_db1 = db.Column(db.String(20)) 
    asm_db2 = db.Column(db.String(20)) 
    asm_db3 = db.Column(db.String(20), nullable=False)
    asm_db4 = db.Column(db.Text)
    update_date = db.Column(db.Date)
    update_time = db.Column(db.Time)
    update_user = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50))

class Autonumber(db.Model):
    __tablename__ = 'autonumber'
    __table_args__ = {'extend_existing': True}

    seqno = db.Column(db.Integer, primary_key=True, autoincrement=True)
    var = db.Column(db.String(100))
    nilai = db.Column(db.String(20))

# ==============================================================================
# 6. MASTER MAPPING AI
# ==============================================================================

class NcpAiMapping(db.Model):
    __tablename__ = 'ncp_ai_mapping'
    
    id = db.Column(db.Integer, primary_key=True)
    asm_db3_code = db.Column(db.String(50), nullable=False) 
    ai_label = db.Column(db.String(100), nullable=False)    
    kategori = db.Column(db.String(50))                     
    is_active = db.Column(db.Integer, default=1)

# ==============================================================================
# 7. MODEL NCP (MASTER DATA: SDKI, SLKI, SIKI, SAKI)
# ==============================================================================

# 1. SDKI (INDUK)
class SdkiDb(db.Model):
    __tablename__ = 'sdki_db'
    
    kd_sdki = db.Column(db.String(20), primary_key=True)
    nama = db.Column(db.String(255), nullable=False)
    kategori = db.Column(db.String(50))
    subkategori = db.Column(db.String(50))
    definisi = db.Column(db.Text)
    
    tgl_aktif = db.Column(db.String, default=get_current_time)
    tgl_inaktif = db.Column(db.String)
    user_create = db.Column(db.String(50))
    user_update = db.Column(db.String(50))
    user_delete = db.Column(db.String(50))
    is_deleted = db.Column(db.Integer, default=0)

    # RELASI
    gejala_childs = db.relationship('SdkiGejalaRef', backref='sdki_ref', lazy=True)
    slki_childs = db.relationship('SlkiDb', backref='sdki_ref', lazy=True)
    siki_childs = db.relationship('SikiDb', backref='sdki_ref', lazy=True)

    def __repr__(self):
        return f'<SDKI {self.kd_sdki}>'

# 2. GEJALA
class SdkiGejalaRef(db.Model):
    __tablename__ = 'sdki_gejala_ref'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    kd_sdki = db.Column(db.String(20), db.ForeignKey('sdki_db.kd_sdki'))
    jenis = db.Column(db.String(20))
    kategori = db.Column(db.String(20))
    gejala = db.Column(db.String(255))
    tgl_aktif = db.Column(db.String, default=get_current_time)
    tgl_inaktif = db.Column(db.String)
    user_create = db.Column(db.String(50))
    user_update = db.Column(db.String(50))
    user_delete = db.Column(db.String(50))
    is_deleted = db.Column(db.Integer, default=0)

# 3. SLKI
class SlkiDb(db.Model):
    __tablename__ = 'slki_db'
    
    id_slki = db.Column(db.Integer, primary_key=True, autoincrement=True)
    kd_slki = db.Column(db.String(10)) 
    kd_sdki = db.Column(db.String(10), db.ForeignKey('sdki_db.kd_sdki')) 
    nama = db.Column(db.String(255), nullable=False)
    ekspektasi = db.Column(db.String(50))
    definisi = db.Column(db.Text)
    tgl_aktif = db.Column(db.String, default=get_current_time)
    tgl_inaktif = db.Column(db.String)
    user_create = db.Column(db.String(50))
    user_update = db.Column(db.String(50))
    user_delete = db.Column(db.String(50))
    is_deleted = db.Column(db.Integer, default=0)

# 4. SIKI
class SikiDb(db.Model):
    __tablename__ = 'siki_db'
    
    kd_siki = db.Column(db.String(10), primary_key=True) 
    kd_sdki = db.Column(db.String(10), db.ForeignKey('sdki_db.kd_sdki'), primary_key=True)
    nama = db.Column(db.String(255), nullable=False)
    kategori = db.Column(db.String(50))
    definisi = db.Column(db.Text)
    tgl_aktif = db.Column(db.String, default=get_current_time)
    tgl_inaktif = db.Column(db.String)
    user_create = db.Column(db.String(50))
    user_update = db.Column(db.String(50))
    user_delete = db.Column(db.String(50))
    is_deleted = db.Column(db.Integer, default=0)

    saki_childs = db.relationship('SakiDb', backref='siki_ref', lazy=True)

# 5. SAKI (Aktivitas)
class SakiDb(db.Model):
    __tablename__ = 'saki_db'
    id_saki = db.Column(db.Integer, primary_key=True, autoincrement=True)
    kd_saki = db.Column(db.String(10))
    kd_siki = db.Column(db.String(10), db.ForeignKey('siki_db.kd_siki'))
    nama = db.Column(db.String(255), nullable=False)
    kategori = db.Column(db.String(255)) 
    definisi = db.Column(db.Text)
    tgl_aktif = db.Column(db.String, default=get_current_time)
    tgl_inaktif = db.Column(db.String)
    user_create = db.Column(db.String(50))
    user_update = db.Column(db.String(50))
    user_delete = db.Column(db.String(50))
    is_deleted = db.Column(db.Integer, default=0)

# ==============================================================================
# 8. TRANSAKSI NCP (CARE PLAN) & IMPLEMENTASI
# ==============================================================================
class NcpHeader(db.Model):
    __tablename__ = 'ncp_header'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    kd_kunjungan = db.Column(db.String(50))
    tgl_input = db.Column(db.DateTime, default=datetime.now) 
    
    kd_sdki = db.Column(db.String(10))
    nama_diagnosa = db.Column(db.String(255))
    user_create = db.Column(db.String(50))
    status = db.Column(db.String(20), default='Open')
    
    gejala_details = db.relationship('NcpDetailGejala', backref='header', lazy=True, cascade="all, delete-orphan")
    slki_details = db.relationship('NcpDetailSlki', backref='header', lazy=True, cascade="all, delete-orphan")
    siki_details = db.relationship('NcpDetailSiki', backref='header', lazy=True, cascade="all, delete-orphan")
    saki_details = db.relationship('NcpDetailSaki', backref='header', lazy=True, cascade="all, delete-orphan")
    eval_details = db.relationship('NcpDetailEval', backref='header', lazy=True, cascade="all, delete-orphan")


class NcpDetailGejala(db.Model):
    __tablename__ = 'ncp_detail_gejala'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    header_id = db.Column(db.Integer, db.ForeignKey('ncp_header.id'), nullable=False)
    jenis = db.Column(db.String(20))
    isi_gejala = db.Column(db.Text)


class NcpDetailSlki(db.Model):
    __tablename__ = 'ncp_detail_slki'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    header_id = db.Column(db.Integer, db.ForeignKey('ncp_header.id'), nullable=False)
    kd_slki = db.Column(db.String(10))
    nama_luaran = db.Column(db.String(255))
    ekspektasi = db.Column(db.String(50))
    waktu_target = db.Column(db.Integer) 


class NcpDetailSiki(db.Model):
    __tablename__ = 'ncp_detail_siki'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    header_id = db.Column(db.Integer, db.ForeignKey('ncp_header.id'), nullable=False)
    kd_siki = db.Column(db.String(10))
    nama_intervensi = db.Column(db.String(255))
    instruksi_khusus = db.Column(db.Text) 


class NcpDetailSaki(db.Model):
    __tablename__ = 'ncp_detail_saki'
    
    id_saki = db.Column(db.Integer, primary_key=True, autoincrement=True)
    header_id = db.Column(db.Integer, db.ForeignKey('ncp_header.id'), nullable=False)
    kd_saki = db.Column(db.String(10))        
    nama_aktivitas = db.Column(db.String(255)) 
    
    # Kolom ini penting untuk pencatatan implementasi
    tgl_aktivitas = db.Column(db.DateTime, nullable=True) 
    status = db.Column(db.String(10), default='draft') # draft = rencana, final = sudah dilakukan
    
    # [PENTING] HAPUS DEFINISI header = db.relationship(...) KARENA SUDAH ADA DI NcpHeader


class Implementasi(db.Model):
    __tablename__ = 'implementasi'
    id = db.Column(db.Integer, primary_key=True)
    ncp_id = db.Column(db.Integer, db.ForeignKey('ncp_header.id'), nullable=False) 
    tgl_implementasi = db.Column(db.DateTime, default=datetime.now)
    user_create = db.Column(db.String(50))
    catatan_tambahan = db.Column(db.Text, nullable=True) 
    
    # Relasi ke detail tindakan
    # Ganti backref='header' jadi 'implementasi_parent' agar tidak bentrok
    details = db.relationship('ImplementasiDetail', backref='implementasi_parent', lazy=True, cascade="all, delete-orphan")
    
    # Relasi ke NCP Header (optional, jika butuh akses balik)
    ncp_header = db.relationship('NcpHeader', backref='riwayat_implementasi')


class ImplementasiDetail(db.Model):
    __tablename__ = 'implementasi_detail'
    id = db.Column(db.Integer, primary_key=True)
    implementasi_id = db.Column(db.Integer, db.ForeignKey('implementasi.id'), nullable=False)
    kd_siki = db.Column(db.String(20)) 
    tindakan = db.Column(db.Text)


class NcpDetailEval(db.Model):
    __tablename__ = 'ncp_detail_eval'
    
    id_eval = db.Column(db.Integer, primary_key=True, autoincrement=True)
    header_id = db.Column(db.Integer, db.ForeignKey('ncp_header.id'), nullable=False)
    id_slki = db.Column(db.Integer, db.ForeignKey('ncp_detail_slki.id'), nullable=False)
    
    kd_slki = db.Column(db.String(10))
    tanggal = db.Column(db.Date, nullable=False, default=datetime.now().date)
    jam = db.Column(db.Time, nullable=False, default=datetime.now().time)
    subjektif = db.Column(db.Text)
    objektif = db.Column(db.Text)
    asesmen = db.Column(db.Text)
    plan = db.Column(db.Text)
    skor = db.Column(db.Integer)  # Penilaian 0-5
    user_create = db.Column(db.String(50))
    keterangan = db.Column(db.Text)