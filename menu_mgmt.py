from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Menu, MenuSub

menu_mgmt_bp = Blueprint('menu_mgmt', __name__)

@menu_mgmt_bp.route('/management/menu')
def index():
    menus = Menu.query.order_by(Menu.urutan.asc()).all()
    return render_template('menu_mgmt.html', menus=menus)

# --- CRUD MENU UTAMA ---
@menu_mgmt_bp.route('/management/menu/add', methods=['POST'])
def add_menu():
    try:
        # LOGIC BARU: Ambil list checkbox tipe_layanan dan gabung jadi string
        tipe_list = request.form.getlist('tipe_layanan')
        tipe_str = ",".join(tipe_list) if tipe_list else None

        new_menu = Menu(
            kd_menu=request.form.get('kd_menu'),
            nama_menu=request.form.get('nama_menu'),
            judul_menu=request.form.get('judul_menu'),
            urutan=int(request.form.get('urutan') or 0),
            icon=request.form.get('icon'),
            kategori=request.form.get('kategori', 'UTAMA'),
            tipe_layanan=tipe_str  # Simpan ke DB
        )
        db.session.add(new_menu)
        db.session.commit()
        flash('Menu Utama berhasil ditambahkan', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menambah menu: {str(e)}', 'danger')
    return redirect(url_for('menu_mgmt.index'))

@menu_mgmt_bp.route('/management/menu/edit', methods=['POST'])
def edit_menu():
    try:
        m = Menu.query.get(request.form.get('kd_menu'))
        if m:
            # LOGIC BARU: Update tipe_layanan
            tipe_list = request.form.getlist('tipe_layanan')
            tipe_str = ",".join(tipe_list) if tipe_list else None

            m.nama_menu = request.form.get('nama_menu')
            m.judul_menu = request.form.get('judul_menu')
            m.urutan = int(request.form.get('urutan') or 0)
            m.icon = request.form.get('icon')
            m.kategori = request.form.get('kategori')
            m.tipe_layanan = tipe_str # Update DB

            db.session.commit()
            flash('Menu berhasil diperbarui', 'success')
        else:
            flash('Menu tidak ditemukan', 'warning')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal update menu: {str(e)}', 'danger')
    return redirect(url_for('menu_mgmt.index'))

# --- CRUD SUB MENU (TIDAK BERUBAH) ---
@menu_mgmt_bp.route('/management/submenu/add', methods=['POST'])
def add_submenu():
    try:
        new_sub = MenuSub(
            kd_sub_menu=request.form.get('kd_sub_menu'),
            kd_menu=request.form.get('kd_menu'),
            nama_sub_menu=request.form.get('nama_sub_menu'),
            link=request.form.get('link'),
            icon=request.form.get('icon')
        )
        db.session.add(new_sub)
        db.session.commit()
        flash('Sub Menu ditambahkan', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menambah sub menu: {str(e)}', 'danger')
    return redirect(url_for('menu_mgmt.index'))

@menu_mgmt_bp.route('/management/submenu/edit', methods=['POST'])
def edit_submenu():
    try:
        kd_sub = request.form.get('kd_sub_menu')
        sub = MenuSub.query.get(kd_sub)
        
        if sub:
            sub.nama_sub_menu = request.form.get('nama_sub_menu')
            sub.link = request.form.get('link')
            sub.icon = request.form.get('icon')
            db.session.commit()
            flash('Sub Menu berhasil diperbarui', 'success')
        else:
            flash('Sub Menu tidak ditemukan', 'warning')
            
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal update sub menu: {str(e)}', 'danger')
        
    return redirect(url_for('menu_mgmt.index'))

@menu_mgmt_bp.route('/management/submenu/delete/<id>')
def delete_submenu(id):
    try:
        s = MenuSub.query.get(id)
        if s:
            db.session.delete(s)
            db.session.commit()
            flash('Sub Menu dihapus', 'warning')
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal hapus: {str(e)}', 'danger')
    return redirect(url_for('menu_mgmt.index'))