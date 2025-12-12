from flask import Blueprint, render_template, request, redirect, session, flash, url_for
from database import get_db, allowed_file, UPLOAD_FOLDER
from extensions import socketio
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
import os
import csv
import io
from datetime import datetime
from collections import Counter
import json

admin_bp = Blueprint('admin', __name__)

@admin_bp.before_request
def check_staff():
    if request.endpoint in ['admin.login', 'admin.logout']: return
    if 'usuario_logado' not in session: return redirect('/login')

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login_input = request.form['login']
        senha_input = request.form['senha']
        conn = get_db()
        user = conn.execute('SELECT * FROM equipe WHERE login = ?', (login_input,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['senha'], senha_input):
            session['usuario_logado'] = True
            session['usuario_nome'] = user['nome']
            session['cargo'] = user['cargo']
            session['loja_id'] = user['loja_id']
            
            if user['cargo'] == 'cozinha': return redirect('/cozinha')
            if user['cargo'] == 'garcom': return redirect('/garcom')
            if user['cargo'] == 'entregador': return redirect('/entregador')
            return redirect('/admin')
            
        flash('Login incorreto.', 'erro')
    return render_template('login.html')

@admin_bp.route('/logout')
def logout(): session.clear(); return redirect('/login')

# --- DASHBOARD (CORRIGIDO) ---
@admin_bp.route('/admin')
def dashboard():
    if session.get('cargo') not in ['admin', 'gerente']: return redirect('/login')
    loja_id = session['loja_id']
    conn = get_db()
    
    # Busca dados da loja para o botão "Ver Loja" funcionar
    loja = conn.execute('SELECT * FROM lojas WHERE id = ?', (loja_id,)).fetchone()
    
    e = conn.execute('SELECT * FROM ingredientes WHERE loja_id = ? ORDER BY nome', (loja_id,)).fetchall()
    p = conn.execute('SELECT * FROM produtos WHERE loja_id = ? ORDER BY nome', (loja_id,)).fetchall()
    
    try:
        av = conn.execute('SELECT * FROM avaliacoes WHERE loja_id = ? ORDER BY id DESC LIMIT 5', (loja_id,)).fetchall()
        media = conn.execute('SELECT AVG(nota) as m FROM avaliacoes WHERE loja_id = ?', (loja_id,)).fetchone()['m']
        media_nota = round(media, 1) if media else 0
    except: av = []; media_nota = 0
        
    conn.close()
    # Passamos 'loja' para o template
    return render_template('admin.html', estoque=e, produtos=p, avaliacoes=av, media_nota=media_nota, loja=loja)

# ... (MANTENHA TODAS AS OUTRAS ROTAS IGUAIS: config, produtos, estoque, etc...)
# O resto do arquivo não mudou, pode manter o que você já tinha ou copiar do anterior se preferir.
# Vou colocar resumido as rotas essenciais para garantir que funcionem:

@admin_bp.route('/configuracoes')
def configuracoes():
    conn = get_db(); loja = conn.execute('SELECT * FROM lojas WHERE id = ?', (session['loja_id'],)).fetchone(); conn.close()
    return render_template('admin_config.html', loja=loja)

@admin_bp.route('/salvar_configuracoes', methods=['POST'])
def salvar_configuracoes():
    loja_id = session['loja_id']
    
    # Cores
    cor_topo = request.form.get('cor_fundo_topo'); cor_btn = request.form.get('cor_botao')
    # Financeiro
    mp_token = request.form.get('mp_token'); pag_ativo = 1 if request.form.get('pagamento_ativo') else 0
    # Fidelidade
    fid_ativo = 1 if request.form.get('fidelidade_ativo') else 0; fid_meta = request.form.get('fidelidade_meta'); fid_premio = request.form.get('fidelidade_premio')
    
    # Horários (NOVO)
    h_abre = request.form.get('horario_abertura')
    h_fecha = request.form.get('horario_fechamento')
    
    conn = get_db()
    
    # Função auxiliar de upload
    def salvar_upload(campo_form, nome_db):
        if campo_form in request.files:
            f = request.files[campo_form]
            if f and allowed_file(f.filename):
                pasta = os.path.join(UPLOAD_FOLDER, f'loja_{loja_id}')
                if not os.path.exists(pasta): os.makedirs(pasta)
                fn = secure_filename(f.filename)
                f.save(os.path.join(pasta, fn))
                url = url_for('static', filename=f'uploads/loja_{loja_id}/{fn}')
                conn.execute(f'UPDATE lojas SET {nome_db} = ? WHERE id = ?', (url, loja_id))

    # Salva Logo e Banners
    salvar_upload('logo_arquivo', 'logo_path')
    salvar_upload('banner1', 'banner1')
    salvar_upload('banner2', 'banner2')
    salvar_upload('banner3', 'banner3')

    # Update Geral
    conn.execute('''
        UPDATE lojas SET 
        cor_fundo_topo=?, cor_botao=?, 
        mp_access_token=?, pagamento_ativo=?,
        fidelidade_ativo=?, fidelidade_meta=?, fidelidade_premio=?,
        horario_abertura=?, horario_fechamento=?
        WHERE id=?
    ''', (cor_topo, cor_btn, mp_token, pag_ativo, fid_ativo, fid_meta, fid_premio, h_abre, h_fecha, loja_id))
    
    conn.commit()
    conn.close()
    flash('Configurações salvas!', 'sucesso')
    return redirect('/configuracoes')

@admin_bp.route('/novo_produto', methods=['POST'])
def novo_produto():
    img_url = request.form.get('imagem_url', '')
    if 'imagem_arquivo' in request.files:
        f = request.files['imagem_arquivo']
        if f and allowed_file(f.filename):
            fn = f"{int(datetime.now().timestamp())}_{secure_filename(f.filename)}"
            f.save(os.path.join(UPLOAD_FOLDER, fn))
            img_url = url_for('static', filename=f'uploads/{fn}')
    conn = get_db()
    cur = conn.execute('INSERT INTO produtos (loja_id, nome, descricao, preco, custo, imagem, categoria) VALUES (?,?,?,?,?,?,?)',
                 (session['loja_id'], request.form['nome'], request.form['descricao'], float(request.form['preco']), float(request.form['custo']), img_url, request.form['categoria']))
    pid = cur.lastrowid
    var_nomes = request.form.getlist('var_nome[]'); var_precos = request.form.getlist('var_preco[]')
    for n, p in zip(var_nomes, var_precos):
        if n.strip(): conn.execute('INSERT INTO produto_variacoes (produto_id, nome, preco_extra) VALUES (?,?,?)', (pid, n, float(p) if p else 0))
    conn.commit(); conn.close(); flash('Produto criado!', 'sucesso'); return redirect('/admin')

@admin_bp.route('/editar_produto', methods=['POST'])
def editar_produto():
    conn = get_db()
    conn.execute('UPDATE produtos SET nome=?, descricao=?, preco=?, custo=?, categoria=? WHERE id=? AND loja_id=?', 
                 (request.form['edit_nome'], request.form['edit_descricao'], float(request.form['edit_preco']), float(request.form['edit_custo']), request.form['edit_categoria'], request.form['edit_id'], session['loja_id']))
    conn.commit(); conn.close(); flash('Atualizado!', 'sucesso'); return redirect('/admin')

@admin_bp.route('/excluir_produto/<int:id>')
def excluir_produto(id):
    conn = get_db(); conn.execute('DELETE FROM produtos WHERE id=? AND loja_id=?', (id, session['loja_id'])); conn.commit(); conn.close(); return redirect('/admin')

@admin_bp.route('/repor_estoque', methods=['POST'])
def repor_estoque():
    conn = get_db(); nome = request.form.get('nome_ingrediente').strip(); qtd = int(request.form.get('qtd'))
    item = conn.execute("SELECT id FROM ingredientes WHERE nome=? AND loja_id=?", (nome, session['loja_id'])).fetchone()
    if item: conn.execute('UPDATE ingredientes SET qtd_estoque=qtd_estoque+? WHERE id=?', (qtd, item['id']))
    else: conn.execute('INSERT INTO ingredientes (loja_id, nome, qtd_estoque) VALUES (?,?,?)', (session['loja_id'], nome, qtd))
    conn.commit(); conn.close(); return redirect('/admin')

@admin_bp.route('/ficha_tecnica/<int:produto_id>')
def ficha_tecnica(produto_id):
    conn = get_db()
    p = conn.execute('SELECT * FROM produtos WHERE id=? AND loja_id=?', (produto_id, session['loja_id'])).fetchone()
    if not p: return "Erro", 403
    i = conn.execute('SELECT * FROM ingredientes WHERE loja_id=? ORDER BY nome', (session['loja_id'],)).fetchall()
    r = conn.execute('SELECT r.id, i.nome, r.quantidade FROM receitas r JOIN ingredientes i ON r.ingrediente_id=i.id WHERE r.produto_id=?', (produto_id,)).fetchall()
    conn.close(); return render_template('ficha_tecnica.html', produto=p, ingredientes=i, receita=r)

@admin_bp.route('/add_ingrediente_receita', methods=['POST'])
def add_ingrediente_receita():
    conn = get_db(); conn.execute('INSERT INTO receitas (produto_id, ingrediente_id, quantidade) VALUES (?,?,?)', (request.form['produto_id'], request.form['ingrediente_id'], request.form['quantidade'])); conn.commit(); conn.close(); return redirect(f"/ficha_tecnica/{request.form['produto_id']}")

@admin_bp.route('/remove_ingrediente_receita/<int:rid>/<int:pid>')
def remove_ingrediente_receita(rid, pid):
    conn = get_db(); conn.execute('DELETE FROM receitas WHERE id=?', (rid,)); conn.commit(); conn.close(); return redirect(f"/ficha_tecnica/{pid}")

# --- Outras rotas (Relatorios, Cozinha, etc) mantem igual ao anterior ---
# Se precisar, copie do código anterior, a única mudança crítica foi no dashboard()
@admin_bp.route('/relatorios')
def relatorios():
    if session.get('cargo') not in ['admin', 'gerente']: return redirect('/login')
    
    conn = get_db()
    loja_id = session['loja_id']
    
    # 1. Busca Pedidos Finalizados
    vendas = conn.execute("SELECT * FROM pedidos WHERE loja_id=? AND status IN ('Entregue','Finalizado') ORDER BY id DESC", (loja_id,)).fetchall()
    
    # 2. Métricas Básicas
    total_faturado = sum(x['total'] for x in vendas)
    total_custos = sum(x['custo_total'] or 0 for x in vendas)
    lucro = total_faturado - total_custos
    ticket_medio = (total_faturado / len(vendas)) if vendas else 0
    
    # 3. Inteligência: Produtos Mais Vendidos
    todos_itens = []
    for v in vendas:
        # O campo itens é texto (ex: "X-Burger, Coca"). Vamos quebrar na vírgula.
        nomes = v['itens'].split(',')
        for n in nomes:
            # Limpa variações (ex: "Pizza - Grande" vira "Pizza") para agrupar melhor, ou deixa completo
            n = n.split('(')[0].strip() # Remove obs
            todos_itens.append(n)
            
    contagem = Counter(todos_itens).most_common(5) # Top 5
    top_produtos_labels = [x[0] for x in contagem]
    top_produtos_values = [x[1] for x in contagem]
    
    # 4. Inteligência: Vendas por Dia da Semana
    # Inicializa dict com dias zerados
    dias_semana = {0: 'Seg', 1: 'Ter', 2: 'Qua', 3: 'Qui', 4: 'Sex', 5: 'Sáb', 6: 'Dom'}
    vendas_por_dia = {k: 0 for k in dias_semana.values()}
    
    for v in vendas:
        # Data formato dd/mm HH:MM
        try:
            dt = datetime.strptime(v['data_hora'], "%d/%m %H:%M")
            # Como o ano não é salvo, assume ano atual (cuidado na virada de ano, mas ok pra MVP)
            dt = dt.replace(year=datetime.now().year)
            nome_dia = dias_semana[dt.weekday()]
            vendas_por_dia[nome_dia] += v['total']
        except:
            pass # Ignora erros de data antiga/mal formatada

    conn.close()
    
    return render_template('relatorios.html', 
                           vendas=vendas, 
                           total=total_faturado, 
                           lucro=lucro, 
                           ticket=ticket_medio,
                           # Dados para os Gráficos (convertidos para JSON)
                           chart_prod_labels=json.dumps(top_produtos_labels),
                           chart_prod_values=json.dumps(top_produtos_values),
                           chart_dias_labels=json.dumps(list(vendas_por_dia.keys())),
                           chart_dias_values=json.dumps(list(vendas_por_dia.values()))
                           )

@admin_bp.route('/cozinha')
def cozinha():
    conn = get_db(); p = conn.execute('SELECT * FROM pedidos WHERE loja_id=? ORDER BY id DESC', (session['loja_id'],)).fetchall(); conn.close()
    return render_template('cozinha.html', pedidos=p)

@admin_bp.route('/atualizar_status/<int:id>/<string:s>')
def atualizar_status(id, s):
    conn = get_db(); conn.execute('UPDATE pedidos SET status=? WHERE id=? AND loja_id=?', (s, id, session['loja_id'])); conn.commit(); conn.close()
    if s == 'Saiu para Entrega': socketio.emit('pedido_pronto_entrega', {'id': id})
    return redirect('/cozinha')

@admin_bp.route('/imprimir/<int:id>')
def imprimir(id):
    conn = get_db(); p = conn.execute('SELECT * FROM pedidos WHERE id=? AND loja_id=?', (id, session['loja_id'])).fetchone(); conn.close()
    return render_template('cupom.html', pedido=p) if p else "404"

@admin_bp.route('/entregador')
def entregador():
    conn = get_db(); p = conn.execute("SELECT * FROM pedidos WHERE loja_id=? AND status='Saiu para Entrega'", (session['loja_id'],)).fetchall(); conn.close()
    return render_template('entregador.html', pedidos=p)

@admin_bp.route('/confirmar_entrega/<int:id>')
def confirmar_entrega(id):
    conn = get_db(); conn.execute("UPDATE pedidos SET status='Entregue' WHERE id=? AND loja_id=?", (id, session['loja_id'])); conn.commit(); conn.close(); return redirect('/entregador')

@admin_bp.route('/salao')
def salao():
    conn = get_db(); m = conn.execute("SELECT mesa, SUM(total) as t FROM pedidos WHERE loja_id=? AND status NOT IN ('Cancelado','Entregue','Finalizado') GROUP BY mesa", (session['loja_id'],)).fetchall()
    return render_template('salao.html', ocupadas={str(r['mesa']): r['t'] for r in m})

@admin_bp.route('/mesa/<int:id>')
def abrir_mesa(id): session['mesa_ativa'] = id; return redirect('/')

@admin_bp.route('/liberar_mesa/<int:id>')
def liberar_mesa(id):
    conn = get_db(); conn.execute("UPDATE pedidos SET status='Finalizado' WHERE mesa=? AND loja_id=?", (id, session['loja_id'])); conn.commit(); conn.close(); return redirect('/salao')

@admin_bp.route('/garcom')
def area_garcom():
    # Segurança
    if session.get('cargo') not in ['garcom', 'admin', 'gerente']: 
        return redirect('/login')
    
    conn = get_db()
    loja_id = session['loja_id']
    
    # 1. Busca dados da loja (para saber o Slug e redirecionar certo)
    loja = conn.execute('SELECT * FROM lojas WHERE id = ?', (loja_id,)).fetchone()
    
    # 2. Verifica quais mesas estão ocupadas (têm pedidos não finalizados)
    # Agrupa por mesa para saber quais estão "vermelhas"
    pedidos_abertos = conn.execute('''
        SELECT mesa, SUM(total) as total 
        FROM pedidos 
        WHERE loja_id = ? AND mesa > 0 AND status NOT IN ('Cancelado', 'Finalizado', 'Entregue')
        GROUP BY mesa
    ''', (loja_id,)).fetchall()
    
    # Cria um dicionário simples: { '1': 50.00, '5': 120.00 }
    mesas_ocupadas = {str(p['mesa']): p['total'] for p in pedidos_abertos}
    
    conn.close()
    
    # Renderiza o novo template de mesas
    return render_template('garcom.html', loja=loja, mesas_ocupadas=mesas_ocupadas)

# Gestão de Equipe (Mantido)
@admin_bp.route('/equipe')
def equipe():
    if session.get('cargo') != 'admin': return redirect('/admin')
    conn = get_db(); funcionarios = conn.execute('SELECT * FROM equipe WHERE loja_id = ?', (session['loja_id'],)).fetchall(); conn.close()
    return render_template('admin_equipe.html', equipe=funcionarios)

@admin_bp.route('/novo_funcionario', methods=['POST'])
def novo_funcionario():
    conn = get_db()
    try:
        conn.execute('INSERT INTO equipe (loja_id, nome, login, senha, cargo) VALUES (?, ?, ?, ?, ?)', (session['loja_id'], request.form['nome'], request.form['login'], generate_password_hash(request.form['senha']), request.form['cargo'])); conn.commit(); flash('Cadastrado!', 'sucesso')
    except: flash('Login já existe.', 'erro')
    finally: conn.close()
    return redirect('/equipe')

@admin_bp.route('/excluir_funcionario/<int:id>')
def excluir_funcionario(id):
    conn = get_db(); user = conn.execute('SELECT login FROM equipe WHERE id=?', (id,)).fetchone()
    if user['login'] == session.get('usuario_nome'): flash('Não pode excluir a si mesmo!', 'erro')
    else: conn.execute('DELETE FROM equipe WHERE id=? AND loja_id=?', (id, session['loja_id'])); conn.commit(); flash('Removido.', 'info')
    conn.close(); return redirect('/equipe')