from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, SdkiDb, SdkiGejalaRef, SlkiDb, SikiDb,SakiDb
from datetime import datetime
from sqlalchemy.orm import joinedload


ncp_bp = Blueprint('ncp', __name__)

# --- READ INDEX ---
@ncp_bp.route('/ncp')
@login_required
def index():
    # Render halaman kosong saja, data akan diload via JS (Lazy Loading)
    return render_template('ncp.html')

# --- DETAIL VIEW ---
@ncp_bp.route('/ncp/detail/<kd_sdki>')
@login_required
def detail(kd_sdki):
    item = SdkiDb.query.get_or_404(kd_sdki)
    return render_template('ncp_detail.html', item=item, date=item.tgl_aktif)

# --- ADD SDKI ---
@ncp_bp.route('/ncp/sdki/add', methods=['POST'])
@login_required
def add_sdki():
    try:
        kd = request.form.get('kd_sdki')
        if SdkiDb.query.get(kd):
            flash(f'Kode {kd} sudah ada!', 'warning')
            return redirect(url_for('ncp.index'))

        new_sdki = SdkiDb(
            kd_sdki=kd,
            nama=request.form.get('nama'),
            kategori=request.form.get('kategori'),
            subkategori=request.form.get('subkategori'),
            definisi=request.form.get('definisi'),
            user_create=current_user.username
        )
        db.session.add(new_sdki)
        db.session.commit()
        flash('Diagnosis berhasil disimpan.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal: {str(e)}', 'danger')
    return redirect(url_for('ncp.index'))

# --- ADD GEJALA ---
@ncp_bp.route('/ncp/gejala/add', methods=['POST'])
@login_required
def add_gejala():
    kd_sdki = request.form.get('kd_sdki')
    try:
        new_gejala = SdkiGejalaRef(
            kd_sdki=kd_sdki,
            jenis=request.form.get('jenis'),
            kategori=request.form.get('kategori'),
            gejala=request.form.get('gejala'),
            user_create=current_user.username
        )
        db.session.add(new_gejala)
        db.session.commit()
        flash('Gejala ditambahkan.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('ncp.detail', kd_sdki=kd_sdki))

# --- EDIT GEJALA ---
@ncp_bp.route('/ncp/gejala/edit', methods=['POST'])
@login_required
def edit_gejala():
    id_gejala = request.form.get('id')
    # SAFETY CHECK: Pastikan ID ada sebelum convert ke int
    if not id_gejala:
        flash('Gagal Edit: ID Gejala tidak ditemukan. Coba refresh halaman.', 'danger')
        return redirect(url_for('ncp.index'))

    try:
        item = SdkiGejalaRef.query.get_or_404(int(id_gejala))
        item.jenis = request.form.get('jenis')
        item.kategori = request.form.get('kategori')
        item.gejala = request.form.get('gejala')
        db.session.commit()
        flash('Gejala diperbarui.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
        # Redirect ke index jika kd_sdki tidak diketahui karena error
        return redirect(url_for('ncp.index'))
        
    return redirect(url_for('ncp.detail', kd_sdki=item.kd_sdki))

# --- ADD SLKI ---
@ncp_bp.route('/ncp/slki/add', methods=['POST'])
@login_required
def add_slki():
    kd_sdki = request.form.get('kd_sdki')
    try:
        new_slki = SlkiDb(
            kd_slki=request.form.get('kd_slki'),
            kd_sdki=kd_sdki,
            nama=request.form.get('nama'),
            ekspektasi=request.form.get('ekspektasi'),
            definisi=request.form.get('definisi'),
            user_create=current_user.username
        )
        db.session.add(new_slki)
        db.session.commit()
        flash('Luaran SLKI ditambahkan.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('ncp.detail', kd_sdki=kd_sdki))

# --- EDIT SLKI (FIXED SAFETY) ---
@ncp_bp.route('/ncp/slki/edit', methods=['POST'])
@login_required
def edit_slki():
    id_slki = request.form.get('id')
    
    # SAFETY CHECK: Mencegah error 'int() argument ... NoneType'
    if not id_slki:
        flash('Gagal Edit: ID SLKI hilang! Pastikan file "ncp_detail.html" sudah diupdate.', 'danger')
        # Kita coba ambil kd_sdki dari form untuk redirect balik yang benar
        return redirect(url_for('ncp.detail', kd_sdki=request.form.get('kd_sdki') or 'D.0001'))

    try:
        item = SlkiDb.query.get_or_404(int(id_slki))
        item.kd_slki = request.form.get('kd_slki')
        item.nama = request.form.get('nama')
        item.ekspektasi = request.form.get('ekspektasi')
        item.definisi = request.form.get('definisi')
        db.session.commit()
        flash('Luaran SLKI diperbarui.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
        
    return redirect(url_for('ncp.detail', kd_sdki=request.form.get('kd_sdki')))

# --- ADD SIKI ---
@ncp_bp.route('/ncp/siki/add', methods=['POST'])
@login_required
def add_siki():
    kd_sdki = request.form.get('kd_sdki')
    try:
        new_siki = SikiDb(
            kd_siki=request.form.get('kd_siki'),
            kd_sdki=kd_sdki,
            nama=request.form.get('nama'),
            kategori=request.form.get('kategori'),
            definisi=request.form.get('definisi'),
            user_create=current_user.username
        )
        db.session.add(new_siki)
        db.session.commit()
        flash('Intervensi SIKI ditambahkan.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('ncp.detail', kd_sdki=kd_sdki))

# --- EDIT SIKI ---
@ncp_bp.route('/ncp/siki/edit', methods=['POST'])
@login_required
def edit_siki():
    kd_siki = request.form.get('kd_siki')
    kd_sdki = request.form.get('kd_sdki')
    try:
        item = SikiDb.query.filter_by(kd_siki=kd_siki, kd_sdki=kd_sdki).first_or_404()
        item.nama = request.form.get('nama')
        item.kategori = request.form.get('kategori')
        item.definisi = request.form.get('definisi')
        db.session.commit()
        flash('Intervensi SIKI diperbarui.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('ncp.detail', kd_sdki=kd_sdki))

@ncp_bp.route('/ncp/saki/add', methods=['POST'])
@login_required
def add_saki():
    kd_sdki = request.form.get('kd_sdki') # Untuk redirect
    try:
        new_saki = SakiDb(
            kd_siki=request.form.get('kd_siki'),
            nama=request.form.get('nama'),
            kategori=request.form.get('kategori'),
            user_create=current_user.username
        )
        db.session.add(new_saki)
        db.session.commit()
        flash('Aktivitas (SAKI) ditambahkan.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('ncp.detail', kd_sdki=kd_sdki))

# --- EDIT SAKI (BARU) ---
@ncp_bp.route('/ncp/saki/edit', methods=['POST'])
@login_required
def edit_saki():
    id_saki = request.form.get('id')
    kd_sdki = request.form.get('kd_sdki') # Untuk redirect
    try:
        item = SakiDb.query.get_or_404(int(id_saki))
        item.nama = request.form.get('nama')
        item.kategori = request.form.get('kategori')
        db.session.commit()
        flash('Aktivitas (SAKI) diperbarui.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error: {str(e)}', 'danger')
    return redirect(url_for('ncp.detail', kd_sdki=kd_sdki))

# --- DELETE ITEM (UPDATED FOR SAKI) ---
@ncp_bp.route('/ncp/delete/<tipe>/<kd_sdki>/<path:id_or_kode>')
@login_required
def delete_item(tipe, kd_sdki, id_or_kode):
    try:
        if tipe == 'SDKI':
            item = SdkiDb.query.get_or_404(id_or_kode)
            item.is_deleted = 1
            db.session.commit()
            return redirect(url_for('ncp.index'))

        elif tipe == 'GEJALA':
            item = SdkiGejalaRef.query.get_or_404(int(id_or_kode))
        elif tipe == 'SLKI':
            item = SlkiDb.query.get_or_404(int(id_or_kode))
        elif tipe == 'SIKI':
            item = SikiDb.query.filter_by(kd_siki=id_or_kode, kd_sdki=kd_sdki).first_or_404()
        elif tipe == 'SAKI':
            # SAKI delete by ID integer
            item = SakiDb.query.get_or_404(int(id_or_kode))
        
        item.is_deleted = 1
        db.session.commit()
        flash(f'{tipe} berhasil dihapus.', 'warning')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal hapus: {str(e)}', 'danger')
    
    return redirect(url_for('ncp.detail', kd_sdki=kd_sdki))

@ncp_bp.route('/ncp/generator')
@login_required
def generator_view():
    return redirect(url_for('ncp.index'))

# ==============================================================================
# API LIST DATA (DIPERBAIKI AGAR LEBIH STABIL)
# ==============================================================================
@ncp_bp.route('/ncp/api/sdki_list')
@login_required
def api_sdki_list():
    try:
        page = request.args.get('page', 1, type=int)
        search = request.args.get('q', '', type=str)
        per_page = 10 

        query = SdkiDb.query.filter_by(is_deleted=0)

        if search:
            search_term = f"%{search}%"
            query = query.filter(
                (SdkiDb.kd_sdki.ilike(search_term)) | 
                (SdkiDb.nama.ilike(search_term))
            )

        # Menggunakan Eager Load yang Aman
        # Kita hapus sementara joinedload(SikiDb.saki_childs) jika model belum siap
        # agar tidak menyebabkan Error 500
        query = query.options(
            joinedload(SdkiDb.gejala_childs),
            joinedload(SdkiDb.slki_childs),
            joinedload(SdkiDb.siki_childs)
        )

        pagination = query.order_by(SdkiDb.kd_sdki.asc()).paginate(page=page, per_page=per_page, error_out=False)
        
        items_data = []
        for item in pagination.items:
            # Safe Child Processing (Cek if None)
            gejala = [{'jenis': g.jenis, 'gejala': g.gejala} for g in (item.gejala_childs or []) if getattr(g, 'is_deleted', 0) == 0]
            slki = [{'kode': l.kd_slki, 'nama': l.nama} for l in (item.slki_childs or []) if getattr(l, 'is_deleted', 0) == 0]
            
            siki_list = []
            if item.siki_childs:
                for i in item.siki_childs:
                    if getattr(i, 'is_deleted', 0) == 0:
                        # Cek manual apakah SAKI ada, untuk mencegah crash
                        saki_items = []
                        if hasattr(i, 'saki_childs') and i.saki_childs:
                            saki_items = [{'nama': s.nama, 'kategori': s.kategori} for s in i.saki_childs if getattr(s, 'is_deleted', 0) == 0]
                        
                        siki_list.append({
                            'kode': i.kd_siki, 
                            'nama': i.nama, 
                            'saki_childs': saki_items
                        })

            items_data.append({
                'kd_sdki': item.kd_sdki,
                'nama': item.nama,
                'kategori': item.kategori,
                'definisi': item.definisi,
                'gejala_childs': gejala,
                'slki_childs': slki,
                'siki_childs': siki_list
            })

        return jsonify({
            'items': items_data,
            'has_next': pagination.has_next
        })

    except Exception as e:
        print(f"API ERROR: {e}") # Cek terminal VSCode untuk pesan error ini
        return jsonify({'error': True, 'message': str(e)}), 500