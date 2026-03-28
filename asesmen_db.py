from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, AsmDb1, AsmDb2, AsmDb3, AsmDb4, AsmDb5, Pengkajian, Autonumber, DataPasien, DataVisit,AsmFormLogic
from datetime import datetime
from flask import session
from sqlalchemy import func

asesmen_db_bp = Blueprint('asesmen_db', __name__)

def pasien_to_dict(obj):
    if not obj: return None
    return {
        'nama': getattr(obj, 'nama_pasien', getattr(obj, 'nama', '-')), # Handle variasi nama kolom
        'visit_no': obj.visit_no,
        'pv_prn': getattr(obj, 'pv_prn', getattr(obj, 'no_rm', '-')),
        'no_kamar': getattr(obj, 'no_kamar', '-'),
        'tgl_lahir': getattr(obj, 'tgl_lahir', None),
        'jenis_kelamin': getattr(obj, 'jenis_kelamin', '-'),
        'tipe_kunjungan': getattr(obj, 'tipe_kunjungan', None)
    }

# ==========================================
# 1. HALAMAN LIST DOKUMEN (DB1) - MASTER
# ==========================================
@asesmen_db_bp.route('/asesmen_db1')
@login_required
def index_db1():
    data = AsmDb1.query.order_by(AsmDb1.asm_db1_name.asc()).all()
    return render_template('asesmen_db1.html', db1=data)

@asesmen_db_bp.route('/asesmen_db1/add', methods=['POST'])
@login_required
def add_db1():
    code = request.form.get('code')
    name = request.form.get('name')
    access_group = request.form.get('access_group')
    
    # --- LOGIKA FIELD BARU TIPE LAYANAN ---
    tipe_list = request.form.getlist('tipe_layanan') 
    tipe_layanan_str = ",".join(tipe_list) if tipe_list else request.form.get('tipe_layanan')

    # Logic Checkbox Scoring
    has_scoring_raw = request.form.get('has_scoring')
    has_scoring = 1 if has_scoring_raw == '1' else 0
    
    if AsmDb1.query.get(code):
        flash(f'Gagal: Kode dokumen "{code}" sudah ada!', 'danger')
        return redirect(url_for('asesmen_db.index_db1'))

    try:
        new_doc = AsmDb1(
            asm_db1_code=code,
            asm_db1_name=name,
            access_group=access_group,
            tipe_layanan=tipe_layanan_str, 
            has_scoring=has_scoring
        )
        db.session.add(new_doc)
        db.session.commit()
        flash('Dokumen baru berhasil ditambahkan.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Terjadi kesalahan saat menyimpan: {str(e)}', 'danger')
        
    return redirect(url_for('asesmen_db.index_db1'))

@asesmen_db_bp.route('/asesmen_db1/edit', methods=['POST'])
@login_required
def edit_db1():
    original_code = request.form.get('original_code')
    name = request.form.get('name')
    access_group = request.form.get('access_group')
    
    # --- LOGIKA UPDATE TIPE LAYANAN ---
    tipe_list = request.form.getlist('tipe_layanan')
    tipe_layanan_str = ",".join(tipe_list) if tipe_list else request.form.get('tipe_layanan')

    has_scoring_raw = request.form.get('has_scoring')
    has_scoring = 1 if has_scoring_raw == '1' else 0
    
    doc = AsmDb1.query.get(original_code)
    
    if doc:
        try:
            doc.asm_db1_name = name
            doc.access_group = access_group
            doc.tipe_layanan = tipe_layanan_str 
            doc.has_scoring = has_scoring
            
            db.session.commit()
            flash('Data dokumen berhasil diperbarui.', 'success')
        except Exception as e:
            db.session.rollback()
            flash('Gagal memperbarui data. Terjadi kesalahan sistem.', 'danger')
    else:
        flash('Data tidak ditemukan.', 'warning')
            
    return redirect(url_for('asesmen_db.index_db1'))

@asesmen_db_bp.route('/asesmen_db1/delete/<code>', methods=['POST'])
@login_required
def delete_db1(code):
    try:
        doc = AsmDb1.query.get_or_404(code)
        db.session.delete(doc)
        db.session.commit()
        flash('Dokumen berhasil dihapus.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menghapus data: {str(e)}', 'danger')
    return redirect(url_for('asesmen_db.index_db1'))

# ==========================================
# 2. HALAMAN FORM BUILDER (DB2 & DB3)
# ==========================================
@asesmen_db_bp.route('/form_builder/<db1_code>')
@login_required
def form_builder(db1_code):
    header = AsmDb1.query.get_or_404(db1_code)
    
    # Ambil Section (DB2) - Urutkan berdasarkan 'urutan'
    sections = AsmDb2.query.filter_by(asm_db1_code=db1_code)\
                           .order_by(AsmDb2.urutan.asc()).all()
    
    builder_data = []
    for section in sections:
        # Ambil Questions (DB3) - Urutkan berdasarkan 'urutan'
        questions = AsmDb3.query.filter_by(asm_db2_code=section.asm_db2_code)\
                                .order_by(AsmDb3.urutan.asc()).all()
        builder_data.append({
            'section': section,
            'questions': questions
        })

    return render_template('asesmen_db2.html', header=header, builder_data=builder_data)


# ==========================================
# 3. CRUD SECTION (DB2)
# ==========================================
@asesmen_db_bp.route('/asesmen_db2/add', methods=['POST'])
@login_required
def add_db2():
    code1 = request.form.get('code1')
    code2 = request.form.get('code2')
    name = request.form.get('name')
    
    if AsmDb2.query.filter_by(asm_db1_code=code1, asm_db2_code=code2).first():
        flash('Kode Section sudah digunakan!', 'danger')
    else:
        new_sec = AsmDb2(asm_db1_code=code1, asm_db2_code=code2, asm_db2_name=name, urutan=999)
        db.session.add(new_sec)
        db.session.commit()
        flash('Section ditambahkan', 'success')
        
    return redirect(url_for('asesmen_db.form_builder', db1_code=code1))

@asesmen_db_bp.route('/asesmen_db2/edit', methods=['POST'])
@login_required
def edit_db2():
    code1 = request.form.get('code1') 
    code2 = request.form.get('code2') 
    name = request.form.get('name')   
    
    sec = AsmDb2.query.filter_by(asm_db1_code=code1, asm_db2_code=code2).first()
    if sec:
        sec.asm_db2_name = name
        db.session.commit()
        flash('Nama section diperbarui', 'success')
    else:
        flash('Section tidak ditemukan', 'danger')
        
    return redirect(url_for('asesmen_db.form_builder', db1_code=code1))

@asesmen_db_bp.route('/asesmen_db2/delete', methods=['POST'])
@login_required
def delete_db2():
    code1 = request.form.get('code1')
    code2 = request.form.get('code2')
    
    sec = AsmDb2.query.filter_by(asm_db1_code=code1, asm_db2_code=code2).first()
    if sec:
        db.session.delete(sec)
        db.session.commit()
        flash('Section dihapus', 'warning')
        
    return redirect(url_for('asesmen_db.form_builder', db1_code=code1))


# ==========================================
# 4. CRUD QUESTION (DB3)
# ==========================================
@asesmen_db_bp.route('/asesmen_db3/add', methods=['POST'])
@login_required
def add_db3():
    db1_origin = request.form.get('db1_origin')
    code2 = request.form.get('code2')
    code3 = request.form.get('code3')
    name = request.form.get('name')
    dtype = request.form.get('datatype')

    if AsmDb3.query.filter_by(asm_db2_code=code2, asm_db3_code=code3).first():
        flash('Kode Soal sudah ada!', 'danger')
    else:
        new_q = AsmDb3(
            asm_db2_code=code2, 
            asm_db3_code=code3, 
            asm_db3_name=name, 
            datatype=dtype,
            urutan=999
        )
        db.session.add(new_q)
        db.session.commit()
        flash('Pertanyaan ditambahkan', 'success')
    
    return redirect(url_for('asesmen_db.form_builder', db1_code=db1_origin))

@asesmen_db_bp.route('/asesmen_db3/edit', methods=['POST'])
@login_required
def edit_db3():
    db1_origin = request.form.get('db1_origin')
    code2 = request.form.get('code2')
    code3 = request.form.get('code3')
    name = request.form.get('name')
    dtype = request.form.get('datatype')

    q = AsmDb3.query.filter_by(asm_db2_code=code2, asm_db3_code=code3).first()
    if q:
        q.asm_db3_name = name
        q.datatype = dtype
        db.session.commit()
        flash('Pertanyaan diperbarui', 'success')
    else:
        flash('Pertanyaan tidak ditemukan', 'danger')
    
    return redirect(url_for('asesmen_db.form_builder', db1_code=db1_origin))

@asesmen_db_bp.route('/asesmen_db3/delete', methods=['POST'])
@login_required
def delete_db3():
    db1_origin = request.form.get('db1_origin')
    code2 = request.form.get('code2')
    code3 = request.form.get('code3')
    
    q = AsmDb3.query.filter_by(asm_db2_code=code2, asm_db3_code=code3).first()
    if q:
        db.session.delete(q)
        db.session.commit()
        flash('Pertanyaan dihapus', 'warning')
        
    return redirect(url_for('asesmen_db.form_builder', db1_code=db1_origin))


# ==========================================
# 5. API ENDPOINTS
# ==========================================

@asesmen_db_bp.route('/api/save_structure', methods=['POST'])
@login_required
def api_save_structure():
    data = request.json.get('structure', [])
    try:
        for sec_data in data:
            sec = AsmDb2.query.filter_by(asm_db2_code=sec_data['id']).first()
            if sec:
                sec.urutan = sec_data['index']
                sec.layout_mode = int(sec_data['layout'])
            
            for q_data in sec_data['questions']:
                q = AsmDb3.query.filter_by(asm_db3_code=q_data['id']).first()
                if q:
                    q.urutan = q_data['index']

        db.session.commit()
        return jsonify({'status': 'success', 'message': 'Layout berhasil disimpan.'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'message': str(e)}), 500

@asesmen_db_bp.route('/api/reorder_sections', methods=['POST'])
@login_required
def api_reorder_sections():
    data = request.json.get('items', [])
    try:
        for item in data:
            sec = AsmDb2.query.filter_by(asm_db2_code=item['id']).first()
            if sec: sec.urutan = item['index']
        db.session.commit()
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@asesmen_db_bp.route('/api/reorder_questions', methods=['POST'])
@login_required
def api_reorder_questions():
    data = request.json.get('items', [])
    try:
        for item in data:
            q = AsmDb3.query.filter_by(asm_db3_code=item['id']).first()
            if q: q.urutan = item['index']
        db.session.commit()
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@asesmen_db_bp.route('/api/update_layout', methods=['POST'])
@login_required
def api_update_layout():
    sec_id = request.json.get('section_id')
    mode = request.json.get('mode')
    try:
        sec = AsmDb2.query.filter_by(asm_db2_code=sec_id).first()
        if sec:
            sec.layout_mode = int(mode)
            db.session.commit()
            return jsonify({'status': 'success'})
        return jsonify({'status': 'error', 'message': 'Section not found'}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
    
# ==========================================
# 6. API MANAJEMEN OPSI JAWABAN (DB4 & DB5)
# ==========================================

@asesmen_db_bp.route('/api/get_options/<q_id>', methods=['GET'])
@login_required
def api_get_options(q_id):
    options = db.session.query(AsmDb4, AsmDb5)\
        .join(AsmDb5, AsmDb4.asm_db5_code == AsmDb5.asm_db5_code)\
        .filter(AsmDb4.asm_db3_code == q_id)\
        .order_by(AsmDb4.asm_db4_code.asc())\
        .all()
    
    result = []
    for rel, master in options:
        result.append({
            'urutan': rel.asm_db4_code,
            'master_code': master.asm_db5_code,
            'text': master.asm_db5_name
        })
    return jsonify(result)

@asesmen_db_bp.route('/api/search_master_options', methods=['GET'])
@login_required
def api_search_master():
    keyword = request.args.get('q', '').lower()
    if not keyword:
        return jsonify([])
    
    masters = AsmDb5.query.filter(AsmDb5.asm_db5_name.ilike(f"%{keyword}%")).limit(10).all()
    
    result = [{'id': m.asm_db5_code, 'text': m.asm_db5_name} for m in masters]
    return jsonify(result)

@asesmen_db_bp.route('/api/add_option_to_question', methods=['POST'])
@login_required
def api_add_option_to_question():
    q_id = request.json.get('question_id')
    text = request.json.get('text_val')
    val_score = request.json.get('score_val', 0)
    
    if not q_id or not text:
        return jsonify({'status': 'error', 'message': 'Data tidak lengkap'}), 400

    text = text.strip()
    
    try:
        val_score = int(val_score)
    except:
        val_score = 0

    try:
        master = AsmDb5.query.filter(AsmDb5.asm_db5_name.ilike(text)).first()
        
        if not master:
            master = AsmDb5(asm_db5_name=text, asm_db5_value=val_score)
            db.session.add(master)
            db.session.commit()
        
        # --- PERBAIKAN STRING KE INTEGER UNTUK AUTO-INCREMENT ---
        existing_opts = AsmDb4.query.filter_by(asm_db3_code=q_id).all()
        
        max_urutan = 0
        for opt in existing_opts:
            try:
                num = int(opt.asm_db4_code)
                if num > max_urutan: 
                    max_urutan = num
            except ValueError:
                pass 
        
        new_urutan_str = str(max_urutan + 1)
        # --------------------------------------------------------

        exists = AsmDb4.query.filter_by(asm_db3_code=q_id, asm_db5_code=master.asm_db5_code).first()
        if exists:
             return jsonify({'status': 'error', 'message': 'Opsi ini sudah ada di pertanyaan ini.'})

        new_rel = AsmDb4(
            asm_db3_code=q_id,
            asm_db4_code=new_urutan_str,
            asm_db5_code=master.asm_db5_code
        )
        db.session.add(new_rel)
        db.session.commit()
        
        return jsonify({
            'status': 'success', 
            'message': 'Opsi berhasil ditambahkan',
            'data': {'text': master.asm_db5_name, 'value': master.asm_db5_value}
        })

    except Exception as e:
        db.session.rollback()
        print(f"ERROR ADD OPTION: {e}") 
        return jsonify({'status': 'error', 'message': str(e)}), 500

@asesmen_db_bp.route('/api/remove_option', methods=['POST'])
@login_required
def api_remove_option():
    q_id = request.json.get('question_id')
    urutan = request.json.get('urutan')
    
    try:
        rel = AsmDb4.query.filter_by(asm_db3_code=q_id, asm_db4_code=urutan).first()
        if rel:
            db.session.delete(rel)
            db.session.commit()
            return jsonify({'status': 'success'})
        return jsonify({'status': 'error', 'message': 'Opsi tidak ditemukan'}), 404
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500
    
# ==============================================================================
# HELPER: BUILD SCORING CONFIG
# ==============================================================================
def build_scoring_config(db1_code):
    logic_rows = AsmFormLogic.query.filter_by(asm_db1_code=db1_code).all()
    if not logic_rows:
        return None

    first = logic_rows[0]
    raw_sources = [s.strip() for s in first.source_fields.split(',')] if first.source_fields else []

    rules = [
        {
            'min': r.min_val, 
            'max': r.max_val, 
            'label': r.result_label, 
            'color': r.result_color
        } for r in logic_rows
    ]

    return {
        "calculation": {
            "target_field_raw": first.target_total_field,
            "source_fields_raw": raw_sources
        },
        "category_rules": {
            "target_field_raw": first.target_cat_field,
            "rules": rules
        }
    }

# ==========================================
# 7. INPUT PENGKAJIAN (GET FORM)
# ==========================================
@asesmen_db_bp.route('/pengkajian/input/<db1_code>', methods=['GET'])
@login_required
def input_pengkajian(db1_code):
    header = AsmDb1.query.get_or_404(db1_code)
    sections = AsmDb2.query.filter_by(asm_db1_code=db1_code).order_by(AsmDb2.urutan.asc()).all()
    
    form_structure = []
    for section in sections:
        questions = AsmDb3.query.filter_by(asm_db2_code=section.asm_db2_code).order_by(AsmDb3.urutan.asc()).all()
        q_list = []
        for q in questions:
            opts = db.session.query(AsmDb5)\
                .join(AsmDb4, AsmDb5.asm_db5_code == AsmDb4.asm_db5_code)\
                .filter(AsmDb4.asm_db3_code == q.asm_db3_code)\
                .order_by(AsmDb4.asm_db4_code.asc())\
                .all()
            q_list.append({'data': q, 'options': opts})
        form_structure.append({'section': section, 'questions': q_list})

    form_logic_config = build_scoring_config(db1_code) if header.has_scoring == 1 else None

    kd_kunjungan = request.args.get('kd_kunjungan') or request.args.get('visit_no') or session.get('active_kunjungan')
    no_rm = request.args.get('no_rm') or session.get('active_rm')
    
    pasien_data = {}
    
    visit = DataVisit.query.filter_by(visit_no=kd_kunjungan).first()
    
    if visit:
        pasien_data = {
            'visit_no': visit.visit_no,      
            'kd_kunjungan': visit.visit_no,
            'no_rm': visit.pv_prn,
            'nama_pasien': visit.nama,
            'tgl_lahir': '', 
            'unit': visit.kode_unit,
            'tipe_kunjungan': visit.tipe_kunjungan
        }
        session['active_kunjungan'] = visit.visit_no
        session['active_rm'] = visit.pv_prn
    
    elif kd_kunjungan and no_rm:
        p = DataPasien.query.filter_by(prn=no_rm).first()
        pasien_data = {
            'visit_no': kd_kunjungan,        
            'kd_kunjungan': kd_kunjungan,
            'no_rm': no_rm,
            'nama_pasien': p.nama if p else 'Pasien Tanpa Nama',
            'tgl_lahir': '',
            'unit': 'IBS',
            'tipe_kunjungan': request.args.get('tipe', 'O') 
        }
    else:
        pasien_data = {
            'visit_no': 'DUMMY',
            'kd_kunjungan': 'DUMMY', 
            'nama_pasien': 'Mode Preview', 
            'no_rm': '00-00-00',
            'tipe_kunjungan': 'O'
        }

    return render_template('pengkajian.html', 
                           header=header, 
                           form_structure=form_structure, 
                           pasien=pasien_data, 
                           form_logic_config=form_logic_config)

# ==========================================
# GENERATOR NOMOR
# ==========================================
def get_new_autonumber(nama_dokumen):
    last = Autonumber.query.order_by(Autonumber.seqno.desc()).first()
    next_val = int(last.nilai) + 1 if last else 1000000001
    new_str = str(next_val)
    
    db.session.add(Autonumber(var=nama_dokumen, nilai=new_str))
    db.session.commit()
    return new_str

# ==========================================
# 8. SAVE PENGKAJIAN
# ==========================================
@asesmen_db_bp.route('/pengkajian/save', methods=['POST'])
@login_required
def save_pengkajian():
    db1_code = request.form.get('db1_code')
    kd_kunjungan = request.form.get('kd_kunjungan')
    autonumber_lama = request.form.get('autonumber')

    try:
        master = AsmDb1.query.get(db1_code)
        no_transaksi = autonumber_lama if autonumber_lama else get_new_autonumber(master.asm_db1_name)
        
        if autonumber_lama:
            Pengkajian.query.filter_by(autonumber=no_transaksi).delete()
        
        seq = 1
        now = datetime.now()
        for key, value in request.form.items():
            if key.startswith('q_'):
                raw = key[2:].split('__')
                if len(raw) == 2:
                    db.session.add(Pengkajian(
                        autonumber=no_transaksi,
                        seqno=seq,
                        kd_kunjungan=kd_kunjungan,
                        tanggal=now.date(),
                        jam=now.time(),
                        nik=current_user.username,
                        asm_db1=db1_code,
                        asm_db2=raw[0],
                        asm_db3=raw[1],
                        asm_db4=str(value) if value else "",
                        update_date=now.date(),
                        update_time=now.time(),
                        update_user=current_user.nama_user,
                        status='Final'
                    ))
                    seq += 1
        
        db.session.commit()
        flash('Data berhasil disimpan.', 'success')
        
        # --- PERBAIKAN REDIRECT ---
        visit_obj = DataVisit.query.filter_by(visit_no=kd_kunjungan).first()
        tipe_layanan = visit_obj.tipe_kunjungan if visit_obj else 'O' 
        
        return redirect(url_for('asesmen_db.emr_dashboard', kd_kunjungan=kd_kunjungan, tipe=tipe_layanan))

    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menyimpan: {str(e)}', 'danger')
        return redirect(request.referrer)

# ==========================================
# 9. VIEW & EDIT
# ==========================================
@asesmen_db_bp.route('/pengkajian/view/<autonumber>')
@login_required
def view_pengkajian(autonumber):
    details = Pengkajian.query.filter_by(autonumber=autonumber).all()
    if not details:
        flash('Data tidak ditemukan', 'danger')
        return redirect(url_for('dashboard'))

    ref = details[0]
    header = AsmDb1.query.get(ref.asm_db1)
    answers = {d.asm_db3: d.asm_db4 for d in details}
    
    visit = DataVisit.query.filter_by(visit_no=ref.kd_kunjungan).first()
    pasien = {
        'kd_kunjungan': ref.kd_kunjungan,
        'no_rm': visit.pv_prn if visit else '?',
        'nama_pasien': visit.nama if visit else 'Pasien',
        'unit': visit.kode_unit if visit else 'IBS',
        'tipe_kunjungan': visit.tipe_kunjungan if visit else 'O'
    }
    
    sections = AsmDb2.query.filter_by(asm_db1_code=ref.asm_db1).order_by(AsmDb2.urutan.asc()).all()
    form_structure = []
    for sec in sections:
        questions = AsmDb3.query.filter_by(asm_db2_code=sec.asm_db2_code).order_by(AsmDb3.urutan.asc()).all()
        q_list = []
        for q in questions:
            opts = db.session.query(AsmDb5)\
                .join(AsmDb4, AsmDb5.asm_db5_code == AsmDb4.asm_db5_code)\
                .filter(AsmDb4.asm_db3_code == q.asm_db3_code)\
                .order_by(AsmDb4.asm_db4_code.asc())\
                .all()
            q_list.append({'data': q, 'options': opts})
        form_structure.append({'section': sec, 'questions': q_list})
    
    form_logic_config = build_scoring_config(ref.asm_db1)

    return render_template('pengkajian.html', 
                           header=header, 
                           form_structure=form_structure, 
                           answers=answers, 
                           autonumber=autonumber,
                           pasien=pasien, 
                           mode='view',
                           form_logic_config=form_logic_config)

@asesmen_db_bp.route('/pengkajian/edit/<autonumber>')
@login_required
def edit_pengkajian(autonumber):
    details = Pengkajian.query.filter_by(autonumber=autonumber).all()
    if not details: return redirect(url_for('dashboard'))

    ref = details[0]
    header = AsmDb1.query.get(ref.asm_db1)
    answers = {d.asm_db3: d.asm_db4 for d in details}
    
    visit = DataVisit.query.filter_by(visit_no=ref.kd_kunjungan).first()
    pasien = {
        'kd_kunjungan': ref.kd_kunjungan,
        'no_rm': visit.pv_prn if visit else '?',
        'nama_pasien': visit.nama if visit else 'Pasien',
        'unit': visit.kode_unit if visit else 'IBS',
        'tipe_kunjungan': visit.tipe_kunjungan if visit else 'O'
    }
    
    sections = AsmDb2.query.filter_by(asm_db1_code=ref.asm_db1).order_by(AsmDb2.urutan.asc()).all()
    form_structure = []
    for sec in sections:
        questions = AsmDb3.query.filter_by(asm_db2_code=sec.asm_db2_code).order_by(AsmDb3.urutan.asc()).all()
        q_list = []
        for q in questions:
            opts = db.session.query(AsmDb5)\
                .join(AsmDb4, AsmDb5.asm_db5_code == AsmDb4.asm_db5_code)\
                .filter(AsmDb4.asm_db3_code == q.asm_db3_code)\
                .order_by(AsmDb4.asm_db4_code.asc())\
                .all()
            q_list.append({'data': q, 'options': opts})
        form_structure.append({'section': sec, 'questions': q_list})
    
    form_logic_config = build_scoring_config(ref.asm_db1)

    return render_template('pengkajian.html', 
                           header=header, 
                           form_structure=form_structure, 
                           pasien=pasien, 
                           answers=answers, 
                           mode='edit', 
                           autonumber=autonumber,
                           form_logic_config=form_logic_config)

# ==========================================
# 10. DASHBOARD EMR
# ==========================================
@asesmen_db_bp.route('/emr/dashboard/<kd_kunjungan>')
@login_required
def emr_dashboard(kd_kunjungan):
    visit = DataVisit.query.filter_by(visit_no=kd_kunjungan).first()
    
    pasien = {}
    tipe_layanan = request.args.get('tipe') 

    if visit:
        pasien = {
            'nama': visit.nama,            
            'pv_prn': visit.pv_prn,        
            'visit_no': visit.visit_no,    
            'no_kamar': getattr(visit, 'no_kamar', getattr(visit, 'kode_unit', '-')), 
            'tgl_lahir': getattr(visit, 'tgl_lahir', None),      
            'jenis_kelamin': getattr(visit, 'jenis_kelamin', '-'),
            'tipe_kunjungan': visit.tipe_kunjungan
        }
        
        if not tipe_layanan:
            tipe_layanan = visit.tipe_kunjungan
            
        session['active_kunjungan'] = visit.visit_no
        session['active_rm'] = visit.pv_prn
        
    else:
        no_rm = request.args.get('no_rm') or session.get('active_rm')
        p_data = DataPasien.query.filter_by(prn=no_rm).first()
        
        pasien = {
            'nama': p_data.nama if p_data else 'Pasien Tidak Dikenal',
            'pv_prn': no_rm if no_rm else '?',
            'visit_no': kd_kunjungan,
            'no_kamar': '?',
            'tgl_lahir': p_data.tgl_lahir if p_data else None,
            'jenis_kelamin': p_data.jenis_kelamin if p_data else '-',
            'tipe_kunjungan': tipe_layanan or 'O' 
        }

    history = db.session.query(
        Pengkajian.autonumber,
        Pengkajian.asm_db1,
        AsmDb1.asm_db1_name,
        Pengkajian.update_date,
        Pengkajian.update_time,
        Pengkajian.update_user,
        Pengkajian.status
    ).join(AsmDb1, Pengkajian.asm_db1 == AsmDb1.asm_db1_code)\
     .filter(Pengkajian.kd_kunjungan == kd_kunjungan)\
     .group_by(Pengkajian.autonumber)\
     .order_by(Pengkajian.update_date.desc(), Pengkajian.update_time.desc())\
     .all()

    list_asesmen = AsmDb1.query.all()

    if tipe_layanan:
        pasien['tipe_kunjungan'] = tipe_layanan

    return render_template('emr_dashboard.html', 
                           pasien=pasien, 
                           history=history, 
                           list_asesmen=list_asesmen)