import os
from app import app
from models import db, User, Menu, MenuSub, DataPasien, DataVisit, JadwalOperasi, AsmDb1, AsmDb2, AsmDb3, AsmDb4, AsmDb5, NicDb, NocDb
from auth import bcrypt
from datetime import date, time

def run_setup():
    print("--- Memulai Setup Database HendiSoft OK-Sys 2026 ---")
    
    with app.app_context():
        # Clean Start
        if os.path.exists('sik.db'):
            os.remove('sik.db')
            print("[1] Database lama dibersihkan.")

        # Build All Tables
        db.create_all()
        print("[2] Seluruh tabel (User, Visit, ASM, NANDA) berhasil dibuat.")

        # --- SEEDING DATA ADMIN ---
        hashed_pw = bcrypt.generate_password_hash('admin123').decode('utf-8')
        admin = User(
            username='admin',
            password=hashed_pw,
            nama_user='Hendi Administrator',
            level='Super Admin',
            status='Aktif'
        )
        db.session.add(admin)

        # --- SEEDING DATA ASM (CONTOH) ---
        a1 = AsmDb1(asm_db1_code=1, asm_db1_name='Asesmen Pra Bedah')
        a2 = AsmDb5(asm_db5_code=101, asm_db5_name='Pilihan Jawaban Normal')
        db.session.add_all([a1, a2])

        # --- SEEDING DATA VISIT (CONTOH) ---
        v1 = DataVisit(
            visit_no='V20260121001',
            pv_prn='001122',
            nama='Ny. Siti',
            tanggal_register=date.today(),
            jam_register=time(8, 0),
            tipe_kunjungan='Rawat Inap',
            kode_unit='OK_01',
            status='Aktif',
            remark='Rencana Operasi Mayor'
        )
        db.session.add(v1)

        # Final Commit
        try:
            db.session.commit()
            print("[3] Seeding data awal (Admin, ASM, Visit) berhasil.")
            print("--- DATABASE SIAP! JALANKAN PYTHON APP.PY ---")
        except Exception as e:
            db.session.rollback()
            print(f"[!] Gagal: {e}")

if __name__ == "__main__":
    run_setup()