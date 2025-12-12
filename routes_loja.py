from flask import Blueprint, render_template, request, redirect, session, flash, url_for, jsonify
from database import get_db
from extensions import socketio
from werkzeug.security import check_password_hash, generate_password_hash
import urllib.parse
from datetime import datetime

loja_bp = Blueprint('loja', __name__)
carrinho_global = []

# --- ROTA DA CAPA ---
@loja_bp.route('/')
def landing_page():
    # Verifica CNAME (Domínio Próprio)
    host = request.host.split(':')[0]
    conn = get_db()
    
    # Se não for localhost/deliv.digital, busca loja pelo domínio
    if host not in ['127.0.0.1', 'localhost', 'deliv.digital']:
        loja = conn.execute('SELECT * FROM lojas WHERE dominio_customizado LIKE ?', (f"%{host}%",)).fetchone()
        if loja:
            return carregar_loja(conn, loja)
            
    # 1. Busca Lojas em Destaque
    destaques = conn.execute('SELECT * FROM lojas WHERE status = 1 AND destaque = 1').fetchall()
    
    # 2. Busca Todas as Lojas
    lojas = conn.execute('SELECT * FROM lojas WHERE status = 1 ORDER BY destaque DESC, id DESC').fetchall()
    
    # 3. Vitrine de Produtos
    vitrine = conn.execute('''
        SELECT p.nome, p.preco, p.imagem, l.nome_loja, l.url_slug, l.logo_path
        FROM produtos p
        JOIN lojas l ON p.loja_id = l.id
        WHERE l.status = 1 AND p.imagem IS NOT NULL AND p.imagem != ''
        ORDER BY RANDOM() 
        LIMIT 8
    ''').fetchall()
    
    conn.close()
    return render_template('landing.html', lojas=lojas, destaques=destaques, vitrine=vitrine)

# --- ROTA DA LOJA (SLUG) ---
@loja_bp.route('/<string:slug_loja>')
def index(slug_loja):
    if slug_loja in ['static', 'admin', 'login', 'favicon.ico']: return redirect(f'/{slug_loja}')
    conn = get_db()
    loja = conn.execute('SELECT * FROM lojas WHERE url_slug = ?', (slug_loja,)).fetchone()
    if not loja:
        conn.close(); return render_template('landing.html', lojas=conn.execute('SELECT * FROM lojas').fetchall()), 404
    return carregar_loja(conn, loja, slug_loja)

# --- FUNÇÃO AUXILIAR CARREGAR LOJA ---
def carregar_loja(conn, loja, slug=None):
    # 1. Verifica Bloqueio Manual
    if loja['status'] == 0:
        return render_template('loja_bloqueada.html')

    loja_id = loja['id']
    session['loja_atual'] = loja_id
    if slug: session['slug_atual'] = slug
    
    # 2. LÓGICA DE HORÁRIO (DEBUG ATIVO)
    agora_obj = datetime.now()
    agora = agora_obj.strftime("%H:%M")
    
    abre = loja['horario_abertura']
    fecha = loja['horario_fechamento']
    
    print(f"--- DEBUG HORÁRIO ---")
    print(f"Loja: {loja['nome_loja']}")
    print(f"Sistema diz que são: {agora}")
    print(f"Configurado Abre: {abre} | Fecha: {fecha}")
    
    loja_aberta = True 
    
    if abre and fecha and abre != "" and fecha != "":
        if abre <= fecha:
            if not (abre <= agora <= fecha): loja_aberta = False
        else:
            if not (agora >= abre or agora <= fecha): loja_aberta = False
                
    print(f"Resultado: {'ABERTA' if loja_aberta else 'FECHADA'}")
    print("---------------------")

    # Carrega dados
    produtos = conn.execute('SELECT * FROM produtos WHERE loja_id = ? ORDER BY categoria, nome', (loja_id,)).fetchall()
    
    variacoes = conn.execute('SELECT v.* FROM produto_variacoes v JOIN produtos p ON v.produto_id=p.id WHERE p.loja_id=?', (loja_id,)).fetchall()
    opcoes = {}
    for v in variacoes:
        if v['produto_id'] not in opcoes: opcoes[v['produto_id']] = []
        opcoes[v['produto_id']].append(dict(v))
        
    enderecos = []
    saldo_fidelidade = None
    if 'cliente_id' in session:
        enderecos = conn.execute('SELECT * FROM enderecos WHERE cliente_id=? ORDER BY id DESC', (session['cliente_id'],)).fetchall()
        saldo_fidelidade = conn.execute('SELECT * FROM fidelidade_saldos WHERE loja_id=? AND cliente_id=?', (loja_id, session['cliente_id'])).fetchone()
        if not saldo_fidelidade:
            conn.execute('INSERT INTO fidelidade_saldos (loja_id, cliente_id) VALUES (?,?)', (loja_id, session['cliente_id']))
            conn.commit()
            saldo_fidelidade = {'pedidos_contagem': 0, 'saldo_cashback': 0}
            
    conn.close()
    total = sum(item['preco'] for item in carrinho_global)
    
    return render_template('index.html', loja=loja, itens=produtos, variacoes=opcoes, carrinho=carrinho_global, total_carrinho=total, enderecos=enderecos, fidelidade=saldo_fidelidade, loja_aberta=loja_aberta)

# --- PWA: MANIFESTO DINÂMICO ---
@loja_bp.route('/manifest.json')
def manifest():
    conn = get_db()
    loja_id = session.get('loja_atual')
    slug = session.get('slug_atual')
    
    loja = None
    if loja_id:
        loja = conn.execute('SELECT * FROM lojas WHERE id=?', (loja_id,)).fetchone()
    conn.close()
    
    nome = "Deliv Digital"
    cor_fundo = "#f36f21"
    icone = "https://cdn-icons-png.flaticon.com/512/3075/3075977.png" 
    
    if loja:
        nome = loja['nome_loja']
        cor_fundo = loja['cor_fundo_topo'] or "#f36f21"
        if loja['logo_path']: icone = loja['logo_path']

    manifest_data = {
        "name": nome,
        "short_name": nome[:12],
        "start_url": f"/{slug}" if slug else "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": cor_fundo,
        "icons": [
            {"src": icone, "sizes": "192x192", "type": "image/png"},
            {"src": icone, "sizes": "512x512", "type": "image/png"}
        ]
    }
    return jsonify(manifest_data)

# --- ADICIONAR CARRINHO ---
@loja_bp.route('/adicionar_carrinho', methods=['POST'])
def adicionar_carrinho():
    pid = request.form.get('produto_id'); obs = request.form.get('observacao'); var_id = request.form.get('variacao_escolhida')
    lid = session.get('loja_atual'); slug = session.get('slug_atual', '/')
    if not lid: return redirect('/')
    conn = get_db(); p = conn.execute('SELECT * FROM produtos WHERE id=? AND loja_id=?', (pid, lid)).fetchone()
    if not p: return redirect(f'/{slug}')
    price = float(p['preco']); name = p['nome']
    if var_id: 
        v = conn.execute('SELECT * FROM produto_variacoes WHERE id=?', (var_id,)).fetchone()
        if v: price += float(v['preco_extra']); name += f" - {v['nome']}"
    conn.close(); name += f" ({obs})" if obs else ""
    carrinho_global.append({'id': p['id'], 'nome': name, 'preco': price, 'custo': p['custo'], 'loja_id': lid})
    return redirect(f'/{slug}')

# --- FINALIZAR PEDIDO ---
@loja_bp.route('/finalizar_pedido', methods=['POST'])
def finalizar_pedido():
    if not carrinho_global: return redirect('/')
    loja_id = session.get('loja_atual')
    if not loja_id: return redirect('/')

    origem = request.form.get('origem'); pagamento = request.form.get('pagamento')
    lat = request.form.get('latitude'); long = request.form.get('longitude')
    cliente_id = session.get('cliente_id', 0)

    if origem == 'mesa':
        endereco_final = f"Mesa {session.get('mesa_ativa')}"; taxa_entrega = 0.00
    else:
        end_texto = request.form.get('endereco_salvo') or request.form.get('endereco_novo')
        if lat and long: endereco_final = f"{end_texto} | 📍 GPS: ..."; 
        else: endereco_final = end_texto
        taxa_entrega = 5.00

    total_itens = sum(item['preco'] for item in carrinho_global)
    total_custo = sum(item['custo'] for item in carrinho_global)
    total_final = total_itens + taxa_entrega
    
    conn = get_db()
    
    # Fidelidade: Gastar
    desconto_fidelidade = 0.0
    if cliente_id > 0 and request.form.get('usar_saldo'):
        saldo_obj = conn.execute('SELECT saldo_cashback FROM fidelidade_saldos WHERE loja_id=? AND cliente_id=?', (loja_id, cliente_id)).fetchone()
        if saldo_obj and saldo_obj['saldo_cashback'] > 0:
            saldo_disp = float(saldo_obj['saldo_cashback'])
            if saldo_disp >= total_final:
                desconto_fidelidade = total_final; novo_saldo = saldo_disp - total_final
            else:
                desconto_fidelidade = saldo_disp; novo_saldo = 0
            total_final -= desconto_fidelidade
            conn.execute('UPDATE fidelidade_saldos SET saldo_cashback = ? WHERE loja_id=? AND cliente_id=?', (novo_saldo, loja_id, cliente_id))

    itens_str = ", ".join([i['nome'] for i in carrinho_global])
    cur = conn.execute('''
        INSERT INTO pedidos (loja_id, cliente_id, itens, total, custo_total, desconto_aplicado, data_hora, status, endereco, forma_pagamento, taxa_entrega, mesa) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (loja_id, cliente_id, itens_str, total_final, total_custo, desconto_fidelidade, datetime.now().strftime("%d/%m %H:%M"), 'Pendente', endereco_final, pagamento, taxa_entrega, 0 if origem=='delivery' else session.get('mesa_ativa')))
    pedido_id = cur.lastrowid
    
    # Fidelidade: Ganhar
    loja_config = conn.execute('SELECT fidelidade_ativo, fidelidade_meta, fidelidade_premio FROM lojas WHERE id=?', (loja_id,)).fetchone()
    if cliente_id > 0 and loja_config['fidelidade_ativo'] == 1:
        conn.execute('UPDATE fidelidade_saldos SET pedidos_contagem = pedidos_contagem + 1 WHERE loja_id=? AND cliente_id=?', (loja_id, cliente_id))
        atual = conn.execute('SELECT pedidos_contagem FROM fidelidade_saldos WHERE loja_id=? AND cliente_id=?', (loja_id, cliente_id)).fetchone()
        if atual['pedidos_contagem'] >= loja_config['fidelidade_meta']:
            premio = loja_config['fidelidade_premio']
            conn.execute('UPDATE fidelidade_saldos SET pedidos_contagem = 0, saldo_cashback = saldo_cashback + ? WHERE loja_id=? AND cliente_id=?', (premio, loja_id, cliente_id))
            flash(f'Parabéns! Você ganhou R$ {premio} de cashback!', 'sucesso')

    for item in carrinho_global:
        receita = conn.execute('SELECT * FROM receitas WHERE produto_id = ?', (item['id'],)).fetchall()
        for r in receita: conn.execute('UPDATE ingredientes SET qtd_estoque = qtd_estoque - ? WHERE id = ?', (r['quantidade'], r['ingrediente_id']))

    if cliente_id > 0 and origem == 'delivery' and request.form.get('endereco_novo') and not lat:
        conn.execute('INSERT INTO enderecos (cliente_id, endereco_completo) VALUES (?,?)', (cliente_id, endereco_final))

    conn.commit()
    socketio.emit('novo_pedido', {'id': pedido_id, 'loja_id': loja_id})
    conn.close()
    carrinho_global.clear()
    
    return redirect('/salao') if origem == 'mesa' else redirect(f'/rastreio/{pedido_id}')

# --- ROTAS COMUNS ---
@loja_bp.route('/rastreio/<int:pedido_id>')
def rastreio(pedido_id):
    conn = get_db(); pedido = conn.execute('SELECT * FROM pedidos WHERE id=?', (pedido_id,)).fetchone(); loja = conn.execute('SELECT * FROM lojas WHERE id=?', (pedido['loja_id'],)).fetchone(); conn.close()
    msg = f"Olá {loja['nome_loja']}! Acompanhando pedido #{pedido_id}."
    return render_template('rastreio.html', pedido=pedido, link_zap=f"https://wa.me/{loja['telefone']}?text={urllib.parse.quote(msg)}")

@loja_bp.route('/login_cliente', methods=['GET', 'POST'])
def login_cliente():
    if request.method == 'POST':
        email = request.form['email']; senha = request.form['senha']
        conn = get_db(); user = conn.execute('SELECT * FROM clientes WHERE email=?', (email,)).fetchone(); conn.close()
        if user and check_password_hash(user['senha'], senha):
            session['cliente_id'] = user['id']; session['cliente_nome'] = user['nome']
            return redirect(f"/{session.get('slug_atual', '/')}")
        flash('Erro login', 'erro')
    return render_template('login_cliente.html')

@loja_bp.route('/cadastro_cliente', methods=['GET', 'POST'])
def cadastro_cliente():
    if request.method == 'POST':
        try:
            conn = get_db(); conn.execute('INSERT INTO clientes (nome, email, senha, telefone) VALUES (?,?,?,?)', (request.form['nome'], request.form['email'], generate_password_hash(request.form['senha']), request.form['telefone'])); conn.commit(); conn.close(); return redirect('/login_cliente')
        except: pass
    return render_template('cadastro_cliente.html')

@loja_bp.route('/logout_cliente')
def logout_cliente(): session.pop('cliente_id', None); session.pop('cliente_nome', None); return redirect(f"/{session.get('slug_atual', '/')}")

@loja_bp.route('/avaliar_pedido/<int:pedido_id>', methods=['POST'])
def avaliar_pedido(pedido_id):
    nota = int(request.form.get('nota')); com = request.form.get('comentario'); cli = session.get('cliente_nome', 'Cliente')
    conn = get_db(); ped = conn.execute('SELECT loja_id FROM pedidos WHERE id=?', (pedido_id,)).fetchone()
    if ped: conn.execute('INSERT INTO avaliacoes (loja_id, pedido_id, cliente_nome, nota, comentario, data) VALUES (?,?,?,?,?,?)', (ped['loja_id'], pedido_id, cli, nota, com, datetime.now().strftime("%d/%m"))); conn.commit()
    conn.close(); flash('Obrigado!', 'sucesso'); return redirect('/')

@loja_bp.route('/garcom/abrir_mesa/<int:mesa_id>')
def abrir_mesa_garcom(mesa_id):
    # Verifica se é garçom mesmo
    if session.get('cargo') not in ['garcom', 'admin', 'gerente']:
        return redirect('/login')
    
    loja_id = session.get('loja_id')
    if not loja_id: return redirect('/login')
    
    conn = get_db()
    # Busca o slug da loja para redirecionar corretamente
    loja = conn.execute('SELECT url_slug FROM lojas WHERE id = ?', (loja_id,)).fetchone()
    conn.close()
    
    if loja:
        # Define a mesa e redireciona para a LOJA ESPECÍFICA
        session['mesa_ativa'] = mesa_id
        session['loja_atual'] = loja_id # Garante que a loja tá setada
        session['slug_atual'] = loja['url_slug']
        
        return redirect(f"/{loja['url_slug']}")
    else:
        return "Erro: Loja não encontrada", 404