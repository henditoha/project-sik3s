from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from models import db, DataPasien
from datetime import datetime

pasien_bp = Blueprint('pasien', __name__)

def get_list_pasien(q=''):
    """Helper untuk mengambil data pasien (agar tidak tulis ulang query)"""
    if q:
        search = f"%{q}%"
        return DataPasien.query.filter(
            (DataPasien.nama.ilike(search)) | 
            (DataPasien.prn.ilike(search)) | 
            (DataPasien.nik.ilike(search))
        ).limit(100).all()
    else:
        return DataPasien.query.order_by(DataPasien.id_pasien.desc()).limit(50).all()

@pasien_bp.route('/pasien', methods=['GET'])
@login_required
def index():
    q = request.args.get('q', '')
    data_pasien = get_list_pasien(q)
    return render_template('pasien.html', data_pasien=data_pasien, q=q)

@pasien_bp.route('/pasien/tambah', methods=['POST'])
@login_required
def tambah():
    # Ambil data form
    form_data = request.form
    prn = form_data.get('prn')
    nik = form_data.get('nik')
    nama = form_data.get('nama')
    
    # --- VALIDASI ---
    error_msg = None

    # 1. Validasi Wajib Isi
    if not prn or not nama:
        error_msg = 'Gagal! No RM dan Nama wajib diisi.'

    # 2. Cek Duplikasi No RM
    elif DataPasien.query.filter_by(prn=prn).first():
        error_msg = f'Gagal! No RM {prn} sudah terdaftar.'

    # 3. Cek Duplikasi NIK
    elif nik and DataPasien.query.filter_by(nik=nik).first():
        error_msg = f'Gagal! NIK {nik} sudah digunakan pasien lain.'

    # --- JIKA ADA ERROR ---
    if error_msg:
        flash(error_msg, 'error') # Kirim pesan error (SweetAlert Merah)
        
        # Ambil data tabel lagi supaya background tidak kosong
        data_pasien = get_list_pasien()
        
        # RENDER ULANG (Bukan Redirect) agar modal tetap terbuka & data tidak hilang
        return render_template(
            'pasien.html', 
            data_pasien=data_pasien, 
            show_modal=True,        # Sinyal untuk JS buka modal
            form_data=form_data     # Kirim balik data yang diketik user
        )

    # --- JIKA SUKSES ---
    try:
        tgl_lahir_str = form_data.get('tgl_lahir')
        tgl_lahir_obj = datetime.strptime(tgl_lahir_str, '%Y-%m-%d').date() if tgl_lahir_str else None

        pasien_baru = DataPasien(
            prn=prn,
            nik=nik,
            nama=nama,
            tempat_lahir=form_data.get('tempat_lahir'),
            tgl_lahir=tgl_lahir_obj,
            jenis_kelamin=form_data.get('jenis_kelamin'),
            agama=form_data.get('agama'),
            alamat=form_data.get('alamat'),
            kelurahan=form_data.get('kelurahan'),
            kecamatan=form_data.get('kecamatan'),
            kabupaten=form_data.get('kabupaten'),
            provinsi=form_data.get('provinsi')
        )
        
        db.session.add(pasien_baru)
        db.session.commit()
        flash('Data Pasien Berhasil Disimpan.', 'success')
        return redirect(url_for('pasien.index'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error System: {str(e)}', 'error')
        # Jika error system, tetap buka modal
        return render_template('pasien.html', data_pasien=get_list_pasien(), show_modal=True, form_data=form_data)

@pasien_bp.route('/pasien/hapus/<int:id>', methods=['GET'])
@login_required
def hapus(id):
    p = DataPasien.query.get_or_404(id)
    try:
        db.session.delete(p)
        db.session.commit()
        flash('Data pasien berhasil dihapus.', 'success')
    except Exception as e:
        flash('Gagal hapus (Data sedang digunakan).', 'error')
    return redirect(url_for('pasien.index'))

# Tambahkan di dalam pasien.py

@pasien_bp.route('/pasien/update', methods=['POST'])
@login_required
def update():
    id_pasien = request.form.get('id_pasien')
    p = DataPasien.query.get_or_404(id_pasien)
    
    # Ambil data dari form
    nik_baru = request.form.get('nik')
    nama_baru = request.form.get('nama')
    # PRN biasanya tidak boleh diubah sembarangan, tapi jika perlu bisa ditambahkan validasi
    
    try:
        # Cek Validasi NIK (Jika NIK berubah & sudah dipakai orang lain)
        if nik_baru and nik_baru != p.nik:
            cek_nik = DataPasien.query.filter_by(nik=nik_baru).first()
            if cek_nik:
                flash(f'Gagal Update! NIK {nik_baru} sudah digunakan pasien lain.', 'error')
                return redirect(url_for('pasien.index'))

        # Update Field
        p.prn = request.form.get('prn')
        p.nik = nik_baru
        p.nama = nama_baru
        p.tempat_lahir = request.form.get('tempat_lahir')
        
        tgl_str = request.form.get('tgl_lahir')
        if tgl_str:
            p.tgl_lahir = datetime.strptime(tgl_str, '%Y-%m-%d').date()
            
        p.jenis_kelamin = request.form.get('jenis_kelamin')
        p.agama = request.form.get('agama')
        p.alamat = request.form.get('alamat')
        
        db.session.commit()
        flash('Data Pasien Berhasil Diperbarui.', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal Update: {str(e)}', 'error')

    return redirect(url_for('pasien.index'))