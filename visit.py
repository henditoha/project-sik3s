from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from models import db, DataVisit, DataPasien
from flask_login import login_required, current_user
from datetime import datetime, date, time

visit_bp = Blueprint('visit', __name__)

# --- 1. ROUTE UTAMA ---
@visit_bp.route('/visit')
@login_required
def index():
    return render_template('visit.html')

# --- 2. API ENDPOINT (DATA UTAMA) ---
@visit_bp.route('/api/visits')
@login_required
def get_visits_api():
    # Ambil tanggal dari parameter URL (Default: Hari Ini)
    date_str = request.args.get('date')
    try:
        if date_str:
            selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        else:
            selected_date = datetime.today().date()
    except ValueError:
        selected_date = datetime.today().date()

    # Query Database
    visits = DataVisit.query.filter(DataVisit.tanggal_register == selected_date)\
        .order_by(DataVisit.jam_register.desc())\
        .all()
    
    data = []
    for v in visits:
        # --- LOGIKA FORMAT JAM (ANTI-CRASH) ---
        jam_raw = v.jam_register
        jam_formatted = "00:00"
        
        try:
            if isinstance(jam_raw, str):
                jam_formatted = jam_raw[:5] 
            elif isinstance(jam_raw, (datetime, time)):
                jam_formatted = jam_raw.strftime('%H:%M')
            else:
                jam_formatted = str(jam_raw)[:5]
        except:
            jam_formatted = "-"

        # --- HANDLING NAMA & TANGGAL ---
        nama_pasien = v.nama if v.nama else ""
        tgl_formatted = v.tanggal_register.strftime('%d-%m-%Y') if v.tanggal_register else '-'

        data.append({
            'id_visit': v.id_visit,
            'visit_no': v.visit_no,
            'prn': v.pv_prn,
            'nama': nama_pasien, 
            'tanggal_register': tgl_formatted, # FIELD PENTING
            'jam_register': jam_formatted,
            'tipe_kunjungan': v.tipe_kunjungan,
            'kode_unit': v.kode_unit,
            'status': v.status,
            'remark': v.remark or ''
        })
        
    return jsonify({'data': data})

# --- 3. API PENCARIAN PASIEN ---
@visit_bp.route('/api/search_pasien')
@login_required
def search_pasien():
    q = request.args.get('q', '').lower()
    if len(q) < 2: 
        return jsonify({'results': []})
    
    pasien_list = DataPasien.query.filter(
        (DataPasien.nama.ilike(f'%{q}%')) | (DataPasien.prn.like(f'%{q}%'))
    ).limit(10).all()
    
    results = [
        {"prn": p.prn, "nama": p.nama, "nik": p.nik} 
        for p in pasien_list
    ]
    return jsonify({'results': results})

# --- 4. CRUD ADD (REGISTRASI) ---
@visit_bp.route('/visit/add', methods=['POST'])
@login_required
def add_visit():
    try:
        # Generate Nomor Kunjungan Unik
        visit_no = f"REG-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        new_visit = DataVisit(
            visit_no=visit_no,
            pv_prn=request.form.get('prn'),
            nama=request.form.get('nama'),
            tipe_kunjungan=request.form.get('tipe_kunjungan'), # Menyimpan I, E, atau O
            kode_unit=request.form.get('kode_unit'),
            user=current_user.username,
            status=request.form.get('status', 'Active'),
            remark=request.form.get('remark'),
            tanggal_register=datetime.today().date(),
            jam_register=datetime.now().time()
        )
        
        db.session.add(new_visit)
        db.session.commit()
        flash('Data kunjungan berhasil disimpan', 'success')

    except Exception as e:
        db.session.rollback()
        print(f"Error Add Visit: {e}") 
        flash(f'Gagal menyimpan data: {str(e)}', 'danger')

    return redirect(url_for('visit.index'))

# --- 5. CRUD EDIT (UPDATE) ---
@visit_bp.route('/visit/edit/<int:id_visit>', methods=['POST'])
@login_required
def edit_visit(id_visit):
    v = DataVisit.query.get_or_404(id_visit)
    try:
        v.tipe_kunjungan = request.form.get('tipe_kunjungan')
        v.kode_unit = request.form.get('kode_unit')
        v.status = request.form.get('status')
        v.remark = request.form.get('remark')
        
        db.session.commit()
        flash('Data kunjungan diperbarui', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Gagal update: {str(e)}', 'danger')
        
    return redirect(url_for('visit.index'))