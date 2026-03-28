from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import AsmFormLogic  # <--- Import dari file models.py yang baru dibuat

score_bp = Blueprint('score', __name__, url_prefix='/score')

@score_bp.route('/<asm_db1_code>', methods=['GET'])
def index(asm_db1_code):
    try:
        # Debugging: Print ke terminal untuk memastikan kode jalan
        print(f"Mengakses Score Logic untuk: {asm_db1_code}")

        # Ambil data
        logics = AsmFormLogic.query.filter_by(asm_db1_code=asm_db1_code).all()
        
        # Render template
        return render_template('score.html', 
                               logics=logics, 
                               asm_db1_code=asm_db1_code,
                               header_name=asm_db1_code) # Sementara pakai kode sebagai nama header
    except Exception as e:
        print(f"ERROR di Index Score: {e}")
        return f"Terjadi Kesalahan: {e}"

@score_bp.route('/add', methods=['POST'])
def add_logic():
    try:
        # Ambil data dari form
        asm_code = request.form.get('asm_db1_code')
        
        new_logic = AsmFormLogic(
            asm_db1_code=asm_code,
            target_total_field=request.form.get('target_total_field'),
            target_cat_field=request.form.get('target_cat_field'),
            source_fields=request.form.get('source_fields'),
            min_val=request.form.get('min_val'),
            max_val=request.form.get('max_val'),
            result_label=request.form.get('result_label'),
            result_color=request.form.get('result_color')
        )
        db.session.add(new_logic)
        db.session.commit()
        flash('Logic berhasil ditambahkan', 'success')
        return redirect(url_for('score.index', asm_db1_code=asm_code))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Gagal menyimpan: {str(e)}', 'danger')
        # Redirect kembali ke halaman asal jika error
        referrer = request.form.get('asm_db1_code')
        return redirect(url_for('score.index', asm_db1_code=referrer))

@score_bp.route('/update', methods=['POST'])
def update_logic():
    try:
        logic_id = request.form.get('logic_id')
        logic = AsmFormLogic.query.get(logic_id)
        
        if logic:
            logic.target_total_field = request.form.get('target_total_field')
            logic.target_cat_field = request.form.get('target_cat_field')
            logic.source_fields = request.form.get('source_fields')
            logic.min_val = request.form.get('min_val')
            logic.max_val = request.form.get('max_val')
            logic.result_label = request.form.get('result_label')
            logic.result_color = request.form.get('result_color')
            
            db.session.commit()
            flash('Logic berhasil diupdate', 'success')
        
        return redirect(url_for('score.index', asm_db1_code=logic.asm_db1_code))

    except Exception as e:
        db.session.rollback()
        flash(f'Error Update: {str(e)}', 'danger')
        return redirect(request.referrer)

@score_bp.route('/delete/<int:logic_id>', methods=['POST'])
def delete_logic(logic_id):
    try:
        logic = AsmFormLogic.query.get(logic_id)
        if logic:
            code = logic.asm_db1_code
            db.session.delete(logic)
            db.session.commit()
            flash('Logic dihapus', 'success')
            return redirect(url_for('score.index', asm_db1_code=code))
        return redirect(request.referrer)
    except Exception as e:
        flash(f'Error Delete: {str(e)}', 'danger')
        return redirect(request.referrer)