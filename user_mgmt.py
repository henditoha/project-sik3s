from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from flask_bcrypt import Bcrypt
from functools import wraps
from models import db, User, Menu, MenuSub, MenuUser  # Pastikan model Menu diimport

user_mgmt_bp = Blueprint('user_mgmt', __name__)
bcrypt = Bcrypt()

# ==============================================================================
# DECORATOR: ADMIN ONLY
# ==============================================================================
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.level != 'admin':
            flash('Akses ditolak! Menu ini hanya untuk Administrator.', 'danger')
            # Redirect ke dashboard atau halaman default user
            return redirect(url_for('dashboard')) 
        return f(*args, **kwargs)
    return decorated_function

# ==============================================================================
# 1. LIST USER (ADMIN ONLY)
# ==============================================================================
@user_mgmt_bp.route('/management/users')
@login_required
@admin_required
def index():
    users = User.query.order_by(User.username.asc()).all()
    # Menggunakan template user_mgmt.html sesuai diskusi sebelumnya
    return render_template('user_list.html', users=users)

# ==============================================================================
# 2. ADD USER (ADMIN ONLY)
# ==============================================================================
@user_mgmt_bp.route('/management/users/add', methods=['POST'])
@login_required
@admin_required
def add_user():
    try:
        username = request.form.get('username')
        password = request.form.get('password')
        nama = request.form.get('nama_user')
        level = request.form.get('level')
        unit = request.form.get('unit')

        if User.query.get(username):
            flash('Username sudah terdaftar!', 'danger')
        else:
            # Hash password menggunakan Bcrypt
            hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
            
            new_user = User(
                username=username,
                password=hashed_password,
                nama_user=nama,
                level=level,
                unit=unit,
                status='Aktif'
            )
            db.session.add(new_user)
            db.session.commit()
            flash('User berhasil ditambahkan', 'success')
            
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menambah user: {str(e)}', 'danger')
        
    return redirect(url_for('user_mgmt.index'))

# ==============================================================================
# 3. EDIT USER (ADMIN ONLY)
# ==============================================================================
@user_mgmt_bp.route('/management/users/edit/<username>', methods=['POST'])
@login_required
@admin_required
def edit_user(username):
    user = User.query.get(username)
    if user:
        # Proteksi: Level admin tidak boleh didowngrade sembarangan
        # Namun admin boleh mengedit nama/unit sesama admin (opsional)
        
        user.nama_user = request.form.get('nama_user')
        user.level = request.form.get('level')
        user.unit = request.form.get('unit')
        
        try:
            db.session.commit()
            flash(f'Data user {username} berhasil diperbarui.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Gagal update: {str(e)}', 'danger')
            
    return redirect(url_for('user_mgmt.index'))

# ==============================================================================
# 4. DELETE USER (ADMIN ONLY)
# ==============================================================================
@user_mgmt_bp.route('/management/users/delete/<username>', methods=['GET', 'POST']) # Support GET untuk link hapus
@login_required
@admin_required
def delete_user(username):
    user = User.query.get(username)
    if user:
        # Proteksi: Akun Admin Utama atau Diri Sendiri tidak boleh dihapus
        if user.username == current_user.username:
             flash('Anda tidak dapat menghapus akun sendiri saat sedang login.', 'danger')
             return redirect(url_for('user_mgmt.index'))

        try:
            # Hapus data terkait di MenuUser dulu (Cascade manual jika perlu)
            MenuUser.query.filter_by(username=username).delete()
            
            db.session.delete(user)
            db.session.commit()
            flash('User berhasil dihapus', 'warning')
        except Exception as e:
            db.session.rollback()
            flash(f'Gagal menghapus user: {str(e)}', 'danger')
            
    return redirect(url_for('user_mgmt.index'))

# ==============================================================================
# 5. ASSIGN MENU ACCESS (FITUR BARU)
# ==============================================================================
@user_mgmt_bp.route('/management/users/access/<username>', methods=['GET', 'POST'])
@login_required
@admin_required
def assign_access(username):
    user = User.query.get_or_404(username)

    if request.method == 'POST':
        try:
            # 1. Bersihkan akses lama (Metode Replace)
            MenuUser.query.filter_by(username=username).delete()

            # 2. Ambil data checkbox yang dipilih
            # Format value dari HTML: "KD_MENU|KD_SUB_MENU"
            selected_items = request.form.getlist('selected_subs')

            for item in selected_items:
                if '|' in item:
                    kd_menu, kd_sub_menu = item.split('|')
                    
                    # 3. Insert ke tabel menu_user
                    new_access = MenuUser(
                        username=username,
                        kd_menu=kd_menu,
                        kd_sub_menu=kd_sub_menu
                    )
                    db.session.add(new_access)

            db.session.commit()
            flash(f'Hak akses menu untuk user <b>{user.nama_user}</b> berhasil diperbarui.', 'success')
            return redirect(url_for('user_mgmt.index'))

        except Exception as e:
            db.session.rollback()
            flash(f'Terjadi kesalahan saat menyimpan akses: {str(e)}', 'danger')

    # --- GET REQUEST (TAMPILKAN FORM) ---
    # 1. Ambil semua menu & sub menu master
    menus = Menu.query.order_by(Menu.urutan.asc()).all()
    
    # 2. Ambil akses yang SUDAH dimiliki user (untuk auto-checked checkbox)
    current_access = MenuUser.query.filter_by(username=username).all()
    
    # Simpan kd_sub_menu dalam Set agar pencarian di template cepat
    owned_subs = {acc.kd_sub_menu for acc in current_access}

    return render_template('user_access.html', user=user, menus=menus, owned_subs=owned_subs)

# ==============================================================================
# 6. RESET PASSWORD OLEH ADMIN
# ==============================================================================
@user_mgmt_bp.route('/management/users/reset-password/<username>', methods=['POST'])
@login_required
@admin_required
def reset_password(username):
    user = User.query.get(username)
    
    if user:
        new_pw = request.form.get('new_password')
        if new_pw:
            # Hash password baru
            user.password = bcrypt.generate_password_hash(new_pw).decode('utf-8')
            db.session.commit()
            flash(f'Password untuk user {username} berhasil direset.', 'success')
        else:
            flash('Password baru tidak boleh kosong!', 'warning')
    else:
        flash('User tidak ditemukan!', 'danger')
        
    return redirect(url_for('user_mgmt.index'))

# ==============================================================================
# 7. GANTI PASSWORD SENDIRI (ALL USERS)
# ==============================================================================
@user_mgmt_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        new_pw = request.form.get('new_password')
        confirm_pw = request.form.get('confirm_password')

        if new_pw != confirm_pw:
            flash('Konfirmasi password tidak cocok!', 'danger')
        else:
            user = User.query.get(current_user.username)
            user.password = bcrypt.generate_password_hash(new_pw).decode('utf-8')
            db.session.commit()
            flash('Password berhasil diperbarui. Silakan login ulang.', 'success')
            return redirect(url_for('dashboard'))
            
    return render_template('change_password.html')