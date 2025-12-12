from flask import Blueprint, render_template, request, redirect, session, flash
from database import get_db
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime
import re

super_bp = Blueprint('super', __name__)

# Lista de nomes que NINGUÉM pode usar (para não quebrar o sistema)
SLUGS_PROIBIDOS = ['admin', 'login', 'super', 'static', 'dashboard', 'logout', 'cadastro', 'menu', 'garcom', 'cozinha']

@super_bp.route('/super_login', methods=['GET', 'POST'])
def super_login():
    if request.method == 'POST':
        login = request.form['login']
        senha = request.form['senha']
        conn = get_db()
        admin = conn.execute('SELECT * FROM super_admin WHERE login=?', (login,)).fetchone()
        conn.close()
        
        if admin and check_password_hash(admin['senha'], senha):
            session['super_logado'] = True
            return redirect('/super_dashboard')
        flash('Acesso negado, Chefe.', 'erro')
    return render_template('super_login.html')

@super_bp.route('/super_dashboard')
def super_dashboard():
    if not session.get('super_logado'): return redirect('/super_login')
    conn = get_db()
    lojas = conn.execute('SELECT * FROM lojas').fetchall()
    conn.close()
    return render_template('super_admin.html', lojas=lojas)

@super_bp.route('/super/nova_loja', methods=['POST'])
def nova_loja():
    if not session.get('super_logado'): return redirect('/super_login')
    
    nome = request.form['nome_loja']
    slug_input = request.form['slug'] if request.form['slug'] else nome
    
    # Limpeza do Slug
    slug_limpo = re.sub(r'[^a-z0-9]+', '-', slug_input.lower().strip()).strip('-')
    
    # Captura Domínio (Opcional) - Remove http/https e barras
    dominio_input = request.form.get('dominio', '').lower().replace('https://', '').replace('http://', '').strip('/')
    if dominio_input == "": dominio_input = None # Salva como NULL se vazio

    if slug_limpo in SLUGS_PROIBIDOS:
        flash(f'Link proibido.', 'erro')
        return redirect('/super_dashboard')

    resp = request.form['responsavel']
    email = request.form['email']
    senha = generate_password_hash(request.form['senha'])
    tel = request.form['telefone']
    
    conn = get_db()
    try:
        cur = conn.execute('''
            INSERT INTO lojas (nome_loja, url_slug, dominio_customizado, nome_responsavel, email_login, senha, telefone, data_cadastro)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (nome, slug_limpo, dominio_input, resp, email, senha, tel, datetime.now().strftime("%d/%m/%Y")))
        
        loja_id = cur.lastrowid
        
        conn.execute('INSERT INTO equipe (loja_id, nome, login, senha, cargo) VALUES (?, ?, ?, ?, ?)', 
                     (loja_id, resp, email, senha, 'admin'))
        
        conn.commit()
        flash('Loja criada com sucesso!', 'sucesso')
    except Exception as e:
        flash(f'Erro: {e}', 'erro')
    finally:
        conn.close()
        
    return redirect('/super_dashboard')

@super_bp.route('/super/alterar_status/<int:id>/<int:status>')
def alterar_status(id, status):
    if not session.get('super_logado'): return redirect('/super_login')
    conn = get_db()
    conn.execute('UPDATE lojas SET status = ? WHERE id = ?', (status, id))
    conn.commit()
    conn.close()
    return redirect('/super_dashboard')

@super_bp.route('/super_logout')
def super_logout():
    session.clear()
    return redirect('/super_login')

# ... (imports e rotas anteriores mantidos) ...

@super_bp.route('/super/destacar_loja/<int:id>/<int:status>')
def destacar_loja(id, status):
    if not session.get('super_logado'): return redirect('/super_login')
    conn = get_db()
    conn.execute('UPDATE lojas SET destaque = ? WHERE id = ?', (status, id))
    conn.commit()
    conn.close()
    return redirect('/super_dashboard')