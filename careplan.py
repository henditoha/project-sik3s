from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, DataPasien, DataVisit, SdkiDb, SikiDb, NcpHeader, NcpDetailGejala, NcpDetailSlki, NcpDetailSiki, NcpDetailSaki, NcpDetailEval, get_current_time
from datetime import datetime 

careplan_bp = Blueprint('careplan', __name__)

# ==========================================
# HELPERS
# ==========================================
def get_pasien_context(visit_no):
    """
    Helper untuk mengambil data pasien dengan aman.
    Jika tidak ada di DataVisit, buat data dummy agar tidak 404.
    """
    # 1. Coba ambil dari DataVisit (Tabel Kunjungan Utama)
    visit = DataVisit.query.filter_by(visit_no=visit_no).first()
    
    # Ambil parameter dari URL sebagai cadangan
    req_tipe = request.args.get('tipe')
    req_rm = request.args.get('no_rm')

    if visit:
        return {
            'nama': visit.nama,
            'visit_no': visit.visit_no,
            'pv_prn': visit.pv_prn,
            'no_kamar': getattr(visit, 'no_kamar', getattr(visit, 'kode_unit', '-')),
            'tgl_lahir': getattr(visit, 'tgl_lahir', None),
            'jenis_kelamin': getattr(visit, 'jenis_kelamin', '-'),
            'tipe_kunjungan': visit.tipe_kunjungan or req_tipe
        }
    
    # 2. FALLBACK: Jika Data Visit OT belum masuk tabel, coba cari di Master Pasien
    p_data = None
    if req_rm:
        p_data = DataPasien.query.filter_by(prn=req_rm).first()

    return {
        'nama': p_data.nama if p_data else 'Pasien (Data Visit Belum Sync)',
        'visit_no': visit_no,
        'pv_prn': req_rm if req_rm else (p_data.prn if p_data else '?'),
        'no_kamar': 'OT/Bedah', # Asumsi default jika tidak ketemu
        'tgl_lahir': p_data.tgl_lahir if p_data else None,
        'jenis_kelamin': p_data.jenis_kelamin if p_data else '-',
        'tipe_kunjungan': req_tipe or 'OT'
    }

def pasien_to_dict(obj):
    if not obj: return None
    return {
        'nama': obj.nama,
        'visit_no': obj.visit_no,
        'pv_prn': obj.pv_prn,
        'no_kamar': getattr(obj, 'no_kamar', '-') 
    }

def _simpan_gejala_helper(header_id, tipe, manual_list, check_list):
    data_unik = set((manual_list or []) + (check_list or []))
    for g in data_unik:
        if g and g.strip():
             db.session.add(NcpDetailGejala(header_id=header_id, jenis=tipe, isi_gejala=g.strip()))

# ==========================================
# ROUTES
# ==========================================

# --- 1. INDEX (LIST RIWAYAT CARE PLAN) ---
@careplan_bp.route('/emr/<visit_no>/careplan')
@login_required
def index(visit_no):
    pasien_dict = get_pasien_context(visit_no)
    ncp_list = NcpHeader.query.filter_by(kd_kunjungan=visit_no).order_by(NcpHeader.id.desc()).all()
    return render_template('careplan.html', pasien=pasien_dict, ncp_list=ncp_list)

# --- 2. FORM NEW ---
@careplan_bp.route('/emr/<visit_no>/careplan/new')
@login_required
def form_new(visit_no):
    pasien_dict = get_pasien_context(visit_no)
    sdki_list_optimized = db.session.query(SdkiDb.kd_sdki, SdkiDb.nama).filter_by(is_deleted=0).order_by(SdkiDb.kd_sdki).all()
    return render_template('careplan_form.html', pasien=pasien_dict, sdki_list=sdki_list_optimized)

# --- 3. API TEMPLATE ---
@careplan_bp.route('/careplan/api/template/<kd_sdki>')
@login_required
def get_template(kd_sdki):
    sdki = SdkiDb.query.get_or_404(kd_sdki)
    gejala_data = [{'id': g.id, 'jenis': g.jenis, 'kategori': g.kategori, 'gejala': g.gejala} for g in sdki.gejala_childs if g.is_deleted == 0]
    slki_data = [{'kd_slki': l.kd_slki, 'nama': l.nama, 'ekspektasi': l.ekspektasi} for l in sdki.slki_childs if l.is_deleted == 0]
    siki_data = []
    for i in sdki.siki_childs:
        if i.is_deleted == 0:
            saki_list = [{'id': a.id_saki, 'nama': a.nama, 'kategori': a.kategori} for a in i.saki_childs if a.is_deleted == 0]
            siki_data.append({'kd_siki': i.kd_siki, 'nama': i.nama, 'saki_list': saki_list})
    return jsonify({'sdki_nama': sdki.nama, 'gejala': gejala_data, 'slki': slki_data, 'siki': siki_data})

# --- 4. SAVE NCP ---
@careplan_bp.route('/careplan/save', methods=['POST'])
@login_required
def save_ncp():
    visit_no = request.form.get('kd_kunjungan')
    kd_sdki = request.form.get('kd_sdki')
    tipe_layanan = request.form.get('tipe')
    
    if not visit_no or not kd_sdki:
        flash('Data tidak valid.', 'danger')
        return redirect(url_for('dashboard'))

    try:
        nama_diagnosa = request.form.get('nama_diagnosa_hidden')
        header = NcpHeader(
            kd_kunjungan=visit_no, tgl_input=datetime.now(),
            kd_sdki=kd_sdki, nama_diagnosa=nama_diagnosa,
            user_create=current_user.username, status='Open'
        )
        db.session.add(header)
        db.session.flush()

        _simpan_gejala_helper(header.id, 'Data Subjektif', request.form.getlist('ds_manual[]'), request.form.getlist('ds_check[]'))
        _simpan_gejala_helper(header.id, 'Data Objektif', request.form.getlist('do_manual[]'), request.form.getlist('do_check[]'))

        for kd in request.form.getlist('slki_check[]'):
            try: target = int(request.form.get(f'slki_waktu_{kd}', '24'))
            except: target = 24
            db.session.add(NcpDetailSlki(header_id=header.id, kd_slki=kd, nama_luaran=request.form.get(f'slki_nama_{kd}'), ekspektasi=request.form.get(f'slki_ekspektasi_{kd}'), waktu_target=target))

        for kd_siki in request.form.getlist('siki_check[]'):
            nama_intervensi = request.form.get(f'siki_nama_{kd_siki}')
            saki_list_input = request.form.getlist(f'saki_check_{kd_siki}[]')
            instruksi_gabungan = "\n".join([f"- {s}" for s in saki_list_input]) if saki_list_input else "-"

            db.session.add(NcpDetailSiki(header_id=header.id, kd_siki=kd_siki, nama_intervensi=nama_intervensi, instruksi_khusus=instruksi_gabungan))

            for aktivitas in saki_list_input:
                db.session.add(NcpDetailSaki(header_id=header.id, kd_saki=None, nama_aktivitas=aktivitas, status='draft', tgl_aktivitas=None))

        db.session.commit()
        flash('Care Plan berhasil disimpan.', 'success')
        return redirect(url_for('careplan.index', visit_no=visit_no, tipe=tipe_layanan))

    except Exception as e:
        db.session.rollback()
        flash(f'Gagal: {str(e)}', 'danger')
        return redirect(url_for('careplan.form_new', visit_no=visit_no, tipe=tipe_layanan))

# --- 4b. FORM EDIT NCP ---
@careplan_bp.route('/emr/<visit_no>/careplan/<int:ncp_id>/edit')
@login_required
def form_edit(visit_no, ncp_id):
    pasien_dict = get_pasien_context(visit_no)
    ncp = NcpHeader.query.get_or_404(ncp_id)
    
    # Ambil Master Data SDKI untuk render ulang opsi SLKI dan SIKI
    sdki = SdkiDb.query.get(ncp.kd_sdki)
    
    # List ID/Teks yang sudah tersimpan agar tercentang otomatis di frontend
    saved_gejala = [g.isi_gejala for g in ncp.gejala_details]
    saved_slki = {s.kd_slki: s.waktu_target for s in ncp.slki_details}
    saved_siki = [s.kd_siki for s in ncp.siki_details]
    saved_saki = [a.nama_aktivitas for a in ncp.saki_details]

    return render_template('careplan_edit.html', 
                           pasien=pasien_dict, 
                           ncp=ncp,
                           sdki=sdki,
                           saved_gejala=saved_gejala,
                           saved_slki=saved_slki,
                           saved_siki=saved_siki,
                           saved_saki=saved_saki)

# --- 4c. UPDATE NCP ---
@careplan_bp.route('/careplan/update', methods=['POST'])
@login_required
def update_ncp():
    ncp_id = request.form.get('ncp_id')
    visit_no = request.form.get('kd_kunjungan')
    tipe_layanan = request.form.get('tipe')
    
    header = NcpHeader.query.get_or_404(ncp_id)

    try:
        # 1. Bersihkan Detail Lama
        NcpDetailGejala.query.filter_by(header_id=header.id).delete()
        NcpDetailSlki.query.filter_by(header_id=header.id).delete()
        NcpDetailSiki.query.filter_by(header_id=header.id).delete()
        
        # SAKI yang sudah 'final' tidak dihapus agar history implementasi pasien aman
        NcpDetailSaki.query.filter_by(header_id=header.id, status='draft').delete()

        # 2. Insert Ulang Data Berdasarkan Form (Sama seperti Save)
        _simpan_gejala_helper(header.id, 'Data Subjektif', request.form.getlist('ds_manual[]'), request.form.getlist('ds_check[]'))
        _simpan_gejala_helper(header.id, 'Data Objektif', request.form.getlist('do_manual[]'), request.form.getlist('do_check[]'))

        for kd in request.form.getlist('slki_check[]'):
            try: target = int(request.form.get(f'slki_waktu_{kd}', '24'))
            except: target = 24
            db.session.add(NcpDetailSlki(header_id=header.id, kd_slki=kd, nama_luaran=request.form.get(f'slki_nama_{kd}'), ekspektasi=request.form.get(f'slki_ekspektasi_{kd}'), waktu_target=target))

        for kd_siki in request.form.getlist('siki_check[]'):
            nama_intervensi = request.form.get(f'siki_nama_{kd_siki}')
            saki_list_input = request.form.getlist(f'saki_check_{kd_siki}[]')
            instruksi_gabungan = "\n".join([f"- {s}" for s in saki_list_input]) if saki_list_input else "-"

            db.session.add(NcpDetailSiki(header_id=header.id, kd_siki=kd_siki, nama_intervensi=nama_intervensi, instruksi_khusus=instruksi_gabungan))

            for aktivitas in saki_list_input:
                # Cek SAKI final, kalau sudah ada jangan dibuat duplikat draft
                existing_final = NcpDetailSaki.query.filter_by(header_id=header.id, nama_aktivitas=aktivitas, status='final').first()
                if not existing_final:
                    db.session.add(NcpDetailSaki(header_id=header.id, kd_saki=None, nama_aktivitas=aktivitas, status='draft', tgl_aktivitas=None))

        db.session.commit()
        flash('Data Care Plan berhasil diperbarui.', 'success')
        return redirect(url_for('careplan.index', visit_no=visit_no, tipe=tipe_layanan))

    except Exception as e:
        db.session.rollback()
        flash(f'Gagal memperbarui Care Plan: {str(e)}', 'danger')
        return redirect(request.referrer)

# --- 5. FORM IMPLEMENTASI ---
@careplan_bp.route('/careplan/<int:ncp_id>/implementasi')
@login_required
def form_implementasi(ncp_id):
    ncp = NcpHeader.query.get_or_404(ncp_id)
    pasien_obj = DataVisit.query.filter_by(visit_no=ncp.kd_kunjungan).first()
    pasien_dict = pasien_to_dict(pasien_obj)
    
    list_aktivitas = NcpDetailSaki.query.filter_by(header_id=ncp.id).order_by(NcpDetailSaki.status.asc(), NcpDetailSaki.id_saki.asc()).all()

    return render_template('implementasi_form.html', ncp=ncp, pasien=pasien_dict, list_aktivitas=list_aktivitas)

# --- 6. SAVE IMPLEMENTASI ---
@careplan_bp.route('/careplan/implementasi/save', methods=['POST'])
@login_required
def save_implementasi():
    ncp_id = request.form.get('ncp_id')
    visit_no = request.form.get('visit_no')
    tipe_layanan = request.form.get('tipe')
    list_id_dikerjakan = request.form.getlist('id_saki_dikerjakan[]')
    tgl_string = request.form.get('tgl_implementasi') 
    
    if tgl_string:
        try:
            if 'T' in tgl_string: waktu_obj = datetime.strptime(tgl_string, '%Y-%m-%dT%H:%M')
            else: waktu_obj = datetime.strptime(tgl_string, '%Y-%m-%d %H:%M:%S')
        except ValueError: waktu_obj = datetime.now()
    else: waktu_obj = datetime.now()

    if not list_id_dikerjakan:
        flash('Pilih minimal satu aktivitas.', 'warning')
        return redirect(url_for('careplan.form_implementasi', ncp_id=ncp_id, tipe=tipe_layanan))

    try:
        count = 0
        for id_saki in list_id_dikerjakan:
            item = NcpDetailSaki.query.get(id_saki)
            if item:
                item.status = 'final'
                if not item.tgl_aktivitas: item.tgl_aktivitas = waktu_obj 
                count += 1
        db.session.commit()
        flash(f'{count} Aktivitas berhasil diimplementasikan.', 'success')
        return redirect(url_for('careplan.implementasi_list', visit_no=visit_no, tipe=tipe_layanan))

    except Exception as e:
        db.session.rollback()
        flash(f'Gagal simpan: {e}', 'danger')
        return redirect(url_for('careplan.form_implementasi', ncp_id=ncp_id, tipe=tipe_layanan))

# --- 7. BATAL IMPLEMENTASI ---
@careplan_bp.route('/careplan/implementasi/batal/<int:id_saki>')
@login_required
def batal_implementasi(id_saki):
    tipe_layanan = request.args.get('tipe')
    try:
        item = NcpDetailSaki.query.get_or_404(id_saki)
        ncp_id = item.header_id
        item.status = 'draft'
        item.tgl_aktivitas = None
        db.session.commit()
        flash('Implementasi dibatalkan.', 'info')
        return redirect(url_for('careplan.form_implementasi', ncp_id=ncp_id, tipe=tipe_layanan))
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
        return redirect(request.referrer)

# --- 8. DELETE HEADER ---
@careplan_bp.route('/careplan/delete/<int:id>')
@login_required
def delete(id):
    item = NcpHeader.query.get_or_404(id)
    visit_no = item.kd_kunjungan 
    tipe_layanan = request.args.get('tipe')
    try:
        db.session.delete(item)
        db.session.commit()
        flash('Data berhasil dihapus.', 'warning')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menghapus data: {str(e)}', 'danger')
    return redirect(url_for('careplan.index', visit_no=visit_no, tipe=tipe_layanan))

# --- 9. LIST IMPLEMENTASI (DENGAN FUNGSI FINALIZE & REPEAT) ---
@careplan_bp.route('/emr/<visit_no>/implementasi')
@login_required
def implementasi_list(visit_no):
    pasien_dict = get_pasien_context(visit_no)
    
    # 1. Ambil SEMUA implementasi (Draft & Final)
    # Diurutkan berdasarkan tanggal aktivitas (Final di atas) lalu ID
    impl_list = db.session.query(NcpDetailSaki)\
        .join(NcpHeader, NcpDetailSaki.header_id == NcpHeader.id)\
        .filter(NcpHeader.kd_kunjungan == visit_no)\
        .order_by(NcpDetailSaki.tgl_aktivitas.desc(), NcpDetailSaki.id_saki.desc())\
        .all()

    # 2. List Diagnosa Aktif (Untuk Modal Buat Baru)
    active_ncp = NcpHeader.query.filter_by(kd_kunjungan=visit_no).all()

    return render_template('implementasi_list.html', 
                           pasien=pasien_dict, 
                           impl_list=impl_list,
                           active_ncp=active_ncp)

# --- 10. AKSI IMPLEMENTASI (SINGLE ROW ACTION) ---

@careplan_bp.route('/careplan/implementasi/finish/<int:id_saki>')
@login_required
def implementasi_finish(id_saki):
    """Mengubah status DRAFT menjadi FINAL (Dikerjakan sekarang)"""
    tipe_layanan = request.args.get('tipe')
    visit_no = request.args.get('visit_no')
    
    try:
        item = NcpDetailSaki.query.get_or_404(id_saki)
        item.status = 'final'
        item.tgl_aktivitas = datetime.now() # Set waktu sekarang
        db.session.commit()
        flash('Aktivitas berhasil ditandai selesai (Final).', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal update status: {e}', 'danger')
        
    return redirect(url_for('careplan.implementasi_list', visit_no=visit_no, tipe=tipe_layanan))

@careplan_bp.route('/careplan/implementasi/repeat/<int:id_saki>')
@login_required
def implementasi_repeat(id_saki):
    """Membuat DUPLIKAT aktivitas baru dengan status FINAL (Kerjakan Lagi)"""
    tipe_layanan = request.args.get('tipe')
    visit_no = request.args.get('visit_no')
    
    try:
        source = NcpDetailSaki.query.get_or_404(id_saki)
        
        # Buat objek baru (Copy data)
        new_item = NcpDetailSaki(
            header_id = source.header_id,
            kd_saki = source.kd_saki,
            nama_aktivitas = source.nama_aktivitas,
            status = 'final',
            tgl_aktivitas = datetime.now() # Waktu baru (Sekarang)
        )
        db.session.add(new_item)
        db.session.commit()
        
        flash('Aktivitas berhasil dikerjakan ulang (Baris Baru).', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal mengulang aktivitas: {e}', 'danger')
        
    return redirect(url_for('careplan.implementasi_list', visit_no=visit_no, tipe=tipe_layanan))

# --- 11. LIST EVALUASI ---
@careplan_bp.route('/emr/<visit_no>/evaluasi')
@login_required
def evaluasi_list(visit_no):
    pasien_dict = get_pasien_context(visit_no)
    
    # 2. Ambil Diagnosa yang ditegakkan (Sisi Kiri)
    active_ncp = NcpHeader.query.filter_by(kd_kunjungan=visit_no).all()
    
    # 3. Ambil Riwayat Evaluasi per Shift (Sisi Kanan)
    history_eval = db.session.query(NcpDetailEval)\
        .join(NcpHeader, NcpDetailEval.header_id == NcpHeader.id)\
        .filter(NcpHeader.kd_kunjungan == visit_no)\
        .order_by(NcpDetailEval.tanggal.desc(), NcpDetailEval.jam.desc())\
        .all()

    return render_template('evaluasi_list.html', 
                           pasien=pasien_dict, 
                           active_ncp=active_ncp,
                           history_eval=history_eval) 

# --- 12. FORM EVALUASI (BERDASARKAN SLKI) ---
@careplan_bp.route('/careplan/<int:ncp_id>/evaluasi/form')
@login_required
def form_evaluasi(ncp_id):
    ncp = NcpHeader.query.get_or_404(ncp_id)
    pasien_obj = DataVisit.query.filter_by(visit_no=ncp.kd_kunjungan).first()
    pasien_dict = pasien_to_dict(pasien_obj)
    
    # Ambil daftar SLKI (Luaran) yang harus dievaluasi
    list_slki = NcpDetailSlki.query.filter_by(header_id=ncp.id).all()

    return render_template('evaluasi_form.html', 
                           ncp=ncp, 
                           pasien=pasien_dict, 
                           list_slki=list_slki)

# --- 13. SAVE EVALUASI (DENGAN UPDATE STATUS MANUAL) ---
@careplan_bp.route('/careplan/evaluasi/save', methods=['POST'])
@login_required
def save_evaluasi():
    ncp_id = request.form.get('ncp_id')
    visit_no = request.form.get('visit_no')
    tipe_layanan = request.form.get('tipe')
    
    # Ambil Data SOAP
    s = request.form.get('soap_s')
    o = request.form.get('soap_o')
    a = request.form.get('soap_a')
    p = request.form.get('soap_p')
    
    # Ambil Pilihan Status dari Form (Open / Closed)
    status_evaluasi = request.form.get('status_evaluasi')
    
    # Ambil Waktu Evaluasi dari Form
    tgl_eval_str = request.form.get('tgl_evaluasi')
    if tgl_eval_str:
        try:
            dt_eval = datetime.strptime(tgl_eval_str, '%Y-%m-%dT%H:%M')
        except:
            dt_eval = datetime.now()
    else:
        dt_eval = datetime.now()

    try:
        # 1. Ambil semua kriteria SLKI yang terkait dengan Diagnosa ini
        list_slki = NcpDetailSlki.query.filter_by(header_id=ncp_id).all()
        
        if not list_slki:
            flash('Tidak ada kriteria SLKI untuk dievaluasi.', 'warning')
            return redirect(url_for('careplan.evaluasi_list', visit_no=visit_no, tipe=tipe_layanan))

        # 2. Simpan setiap skor kriteria ke tabel ncp_detail_eval
        for slki in list_slki:
            # Ambil skor dari select option (name="hasil_{{ l.id }}")
            skor_input = request.form.get(f'hasil_{slki.id}')
            
            if skor_input:
                new_eval = NcpDetailEval(
                    header_id=ncp_id,
                    id_slki=slki.id,
                    kd_slki=slki.kd_slki,
                    tanggal=dt_eval.date(),
                    jam=dt_eval.time(),
                    subjektif=s,
                    objektif=o,
                    asesmen=a,
                    plan=p,
                    skor=int(skor_input),
                    user_create=current_user.username,
                    keterangan=f"Evaluasi kriteria: {slki.nama_luaran}"
                )
                db.session.add(new_eval)

        # 3. Update Status NCP Header Berdasarkan Pilihan User
        header = NcpHeader.query.get(ncp_id)
        if header and status_evaluasi in ['Open', 'Closed']:
            header.status = status_evaluasi
        
        db.session.commit()
        flash('Evaluasi shift berhasil disimpan ke riwayat perkembangan.', 'success')
        return redirect(url_for('careplan.evaluasi_list', visit_no=visit_no, tipe=tipe_layanan))

    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menyimpan evaluasi: {str(e)}', 'danger')
        return redirect(request.referrer)