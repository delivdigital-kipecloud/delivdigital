import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_NAME = 'alloy.db'
UPLOAD_FOLDER = 'static/uploads'

# Cria a pasta de uploads se não existir
if not os.path.exists(UPLOAD_FOLDER): os.makedirs(UPLOAD_FOLDER)

# --- FUNÇÃO QUE ESTAVA FALTANDO ---
def get_db():
    conn = sqlite3.connect(DB_NAME, timeout=10)
    conn.row_factory = sqlite3.Row 
    return conn
# ----------------------------------

def init_db():
    conn = get_db()
    
    # --- 1. TABELA DE LOJAS ---
    conn.execute('''CREATE TABLE IF NOT EXISTS lojas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome_loja TEXT, url_slug TEXT UNIQUE, dominio_customizado TEXT UNIQUE,
        nome_responsavel TEXT, email_login TEXT UNIQUE, senha TEXT, telefone TEXT,
        
        -- VISUAL
        cor_fundo_topo TEXT DEFAULT '#f36f21', cor_botao TEXT DEFAULT '#2ecc71', logo_path TEXT,
        banner1 TEXT, banner2 TEXT, banner3 TEXT,
        
        -- CONFIGURAÇÕES
        horario_abertura TEXT DEFAULT '00:00', horario_fechamento TEXT DEFAULT '23:59',
        mp_access_token TEXT, pagamento_ativo INTEGER DEFAULT 0,
        fidelidade_ativo INTEGER DEFAULT 0, fidelidade_meta INTEGER DEFAULT 10, fidelidade_premio REAL DEFAULT 0,
        
        -- CONTROLE
        destaque INTEGER DEFAULT 0, -- 0=Normal, 1=Destaque (Carrossel na Capa)
        status INTEGER DEFAULT 1, -- 1=Ativo, 0=Bloqueado
        data_cadastro TEXT
    )''')

    # --- 2. SALDOS DE FIDELIDADE ---
    conn.execute('''CREATE TABLE IF NOT EXISTS fidelidade_saldos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        loja_id INTEGER,
        cliente_id INTEGER,
        pedidos_contagem INTEGER DEFAULT 0,
        saldo_cashback REAL DEFAULT 0
    )''')

    # --- 3. SUPER ADMIN ---
    conn.execute('''CREATE TABLE IF NOT EXISTS super_admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT, login TEXT, senha TEXT
    )''')

    # --- 4. EQUIPE ---
    conn.execute('''CREATE TABLE IF NOT EXISTS equipe (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        loja_id INTEGER, nome TEXT, login TEXT UNIQUE, senha TEXT, cargo TEXT
    )''')

    # --- 5. PRODUTOS ---
    conn.execute('''CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        loja_id INTEGER, nome TEXT, descricao TEXT, preco REAL, custo REAL DEFAULT 0, imagem TEXT, categoria TEXT
    )''')
    
    conn.execute('''CREATE TABLE IF NOT EXISTS produto_variacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, produto_id INTEGER, nome TEXT, preco_extra REAL
    )''')
    
    conn.execute('CREATE TABLE IF NOT EXISTS ingredientes (id INTEGER PRIMARY KEY AUTOINCREMENT, loja_id INTEGER, nome TEXT, qtd_estoque INTEGER)')
    conn.execute('CREATE TABLE IF NOT EXISTS receitas (id INTEGER PRIMARY KEY AUTOINCREMENT, produto_id INTEGER, ingrediente_id INTEGER, quantidade INTEGER)')
    
    # --- 6. PEDIDOS E CLIENTES ---
    conn.execute('''CREATE TABLE IF NOT EXISTS clientes (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, email TEXT UNIQUE, senha TEXT, telefone TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS enderecos (id INTEGER PRIMARY KEY AUTOINCREMENT, cliente_id INTEGER, endereco_completo TEXT)''')
    
    conn.execute('''CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        loja_id INTEGER, cliente_id INTEGER, itens TEXT, total REAL, custo_total REAL, 
        desconto_aplicado REAL DEFAULT 0,
        data_hora TEXT, status TEXT DEFAULT "Pendente", endereco TEXT, forma_pagamento TEXT, 
        taxa_entrega REAL, mesa INTEGER DEFAULT 0
    )''')
    
    conn.execute('''CREATE TABLE IF NOT EXISTS avaliacoes (id INTEGER PRIMARY KEY AUTOINCREMENT, loja_id INTEGER, pedido_id INTEGER, cliente_nome TEXT, nota INTEGER, comentario TEXT, data TEXT)''')
    
    # --- 7. EXTRAS ---
    conn.execute('CREATE TABLE IF NOT EXISTS cupons (id INTEGER PRIMARY KEY AUTOINCREMENT, loja_id INTEGER, codigo TEXT, desconto INTEGER)')
    conn.execute('CREATE TABLE IF NOT EXISTS adicionais (id INTEGER PRIMARY KEY AUTOINCREMENT, loja_id INTEGER, nome TEXT, preco REAL, categoria_alvo TEXT)')

    if conn.execute('SELECT count(*) FROM super_admin').fetchone()[0] == 0:
        conn.execute("INSERT INTO super_admin (login, senha) VALUES (?, ?)", ('master', generate_password_hash('master123')))
        conn.commit()
    conn.close()

def allowed_file(filename): 
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}