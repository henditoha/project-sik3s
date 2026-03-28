from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from models import db, DataPasien, JadwalOperasi, DataVisit
from datetime import datetime, timedelta
import traceback
import sys

jadwal_ot_bp = Blueprint('jadwal_ot', __name__)

# ==========================================
# API 1: CARI PASIEN
# ==========================================
@jadwal_ot_bp.route('/api/cari_pasien', methods=['GET'])
@login_required
def cari_pasien():
    query = request.args.get('q', '').strip()
    if not query or len(query) < 3: return jsonify([]) 
    
    search_pattern = f"%{query}%"
    results = DataPasien.query.filter(
        (DataPasien.nama.ilike(search_pattern)) | 
        (DataPasien.prn.ilike(search_pattern))
    ).limit(10).all()
    
    data = [{'prn': p.prn, 'nama': p.nama, 'display': f"<strong>{p.prn}</strong> - {p.nama}"} for p in results]
    return jsonify(data)

# ==========================================
# API 2: SIMPAN JADWAL
# ==========================================
@jadwal_ot_bp.route('/api/simpan_jadwal', methods=['POST'])
@login_required
def simpan_jadwal():
    try:
        data = request.json
        if not data.get('prn') or not data.get('tgl_operasi') or not data.get('jam_mulai'):
            return jsonify({'status': 'error', 'msg': 'Data wajib tidak lengkap'}), 400

        jam_mulai_dt = datetime.strptime(data['jam_mulai'], '%H:%M')
        jam_mulai = jam_mulai_dt.time()
        tgl_operasi = datetime.strptime(data['tgl_operasi'], '%Y-%m-%d').date()
        
        durasi = int(data.get('durasi', 60))
        jam_selesai_op = (jam_mulai_dt + timedelta(minutes=durasi)).time()
        
        baru = JadwalOperasi(
            prn=data['prn'], 
            tgl_operasi=tgl_operasi,
            jam_mulai=jam_mulai, 
            jam_selesai_op=jam_selesai_op,
            operator=data.get('operator', '-'), 
            tindakan=data.get('tindakan', '-'),
            no_kamar_ot=data.get('room', 'OK-01'), 
            status='Booking'
        )
        db.session.add(baru)
        db.session.commit()
        return jsonify({'status': 'success', 'message': 'Jadwal berhasil disimpan'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'msg': str(e)}), 500

# ==========================================
# API 3: UPDATE JADWAL
# ==========================================
@jadwal_ot_bp.route('/api/update_jadwal', methods=['POST'])
@login_required
def update_jadwal():
    try:
        data = request.json
        jadwal = JadwalOperasi.query.get(data['id'])
        if not jadwal:
            return jsonify({'status': 'error', 'msg': 'Data tidak ditemukan'}), 404

        if 'jam_mulai' in data and data['jam_mulai']:
            jadwal.jam_mulai = datetime.strptime(data['jam_mulai'], '%H:%M').time()

        if 'durasi' in data and jadwal.jam_mulai:
            base_date = jadwal.tgl_operasi or datetime.today().date()
            start_dt = datetime.combine(base_date, jadwal.jam_mulai)
            end_dt = start_dt + timedelta(minutes=int(data['durasi']))
            jadwal.jam_selesai_op = end_dt.time()

        if 'room' in data: jadwal.no_kamar_ot = data['room']
        if 'tindakan' in data: jadwal.tindakan = data['tindakan']
        if 'operator' in data: jadwal.operator = data['operator']

        db.session.commit()
        return jsonify({'status': 'success'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'msg': str(e)}), 500

# ==========================================
# API 4: HAPUS JADWAL
# ==========================================
@jadwal_ot_bp.route('/api/hapus_jadwal/<int:id>', methods=['DELETE'])
@login_required
def hapus_jadwal(id):
    try:
        jadwal = JadwalOperasi.query.get(id)
        if jadwal:
            db.session.delete(jadwal)
            db.session.commit()
            return jsonify({'status': 'success'})
        return jsonify({'status': 'error', 'msg': 'Data tidak ditemukan'}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'msg': str(e)}), 500

# ==========================================
# API 5: GET ACTIVE VISITS (Untuk Dropdown)
# ==========================================
@jadwal_ot_bp.route('/api/get_active_visits', methods=['GET'])
@login_required
def get_active_visits():
    no_rm = request.args.get('no_rm')
    if not no_rm: return jsonify([])

    # Cari data visit (Status <> Discharge)
    visits = DataVisit.query.filter(
        DataVisit.pv_prn == str(no_rm),
        DataVisit.status != 'Discharge'
    ).order_by(DataVisit.tanggal_register.desc(), DataVisit.jam_register.desc()).all()

    result = []
    for v in visits:
        result.append({
            'id_visit': v.id_visit,   # PRIMARY KEY (Integer)
            'visit_no': v.visit_no,   # String Display
            'tgl': v.tanggal_register.strftime('%d-%m-%Y'),
            'unit': v.kode_unit or 'Rawat Jalan',
            'status': v.status
        })
    
    return jsonify(result)

# ==========================================
# API 6: START SURGERY (Save Link ID_VISIT)
# ==========================================
@jadwal_ot_bp.route('/api/start_surgery', methods=['POST'])
@login_required
def start_surgery():
    try:
        data = request.json
        schedule_id = data.get('schedule_id')
        selected_id_visit = data.get('id_visit') # Menerima Integer ID
        
        # VALIDASI
        if not schedule_id or not selected_id_visit:
            return jsonify({'status': 'error', 'msg': 'Harap pilih Kunjungan (Visit) terlebih dahulu!'}), 400

        # LOAD DATA
        jadwal = JadwalOperasi.query.get(schedule_id)
        visit = DataVisit.query.get(selected_id_visit)

        if not jadwal or not visit:
            return jsonify({'status': 'error', 'msg': 'Data tidak valid'}), 404

        # UPDATE JADWAL (Link FK Integer)
        jadwal.id_visit = visit.id_visit  
        jadwal.status = 'In Progress'
        jadwal.jam_start_op = datetime.now().time()

        # UPDATE STATUS VISIT
        if visit.status != 'In Surgery':
            visit.status = 'In Surgery'
            visit.remark = f"Sedang Operasi: {jadwal.tindakan}"[:50]

        db.session.commit()
        
        # Sukses, kembalikan JSON
        return jsonify({'status': 'success', 'msg': 'Operasi Dimulai'})

    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'msg': str(e)}), 500

# ==========================================
# API 7: STOP SURGERY
# ==========================================
@jadwal_ot_bp.route('/api/stop_surgery', methods=['POST'])
@login_required
def stop_surgery():
    try:
        data = request.json
        prn = data.get('prn')
        now_time = datetime.now().time()
        today = datetime.now().date()

        # Cari yang In Progress
        jadwal = JadwalOperasi.query.filter_by(prn=prn, status='In Progress').first()
        
        if not jadwal:
             # Fallback cari booking hari ini
            jadwal = JadwalOperasi.query.filter_by(prn=prn, tgl_operasi=today, status='Booking').first()

        if not jadwal:
            return jsonify({'status': 'error', 'msg': 'Jadwal Aktif tidak ditemukan!'}), 404

        jadwal.status = 'Selesai'
        jadwal.jam_selesai_op = now_time 
        
        # Update Visit jika terlink
        if jadwal.id_visit:
            visit = DataVisit.query.get(jadwal.id_visit)
            if visit:
                visit.status = 'Post-Op'
                visit.jam_keluar = now_time

        db.session.commit()
        return jsonify({'status': 'success', 'jam_selesai': str(now_time)})

    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'msg': str(e)}), 500