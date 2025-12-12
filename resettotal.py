import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_NAME = 'alloy.db'

print("--- INICIANDO RESET TOTAL DO SISTEMA ---")

# 1. Apagar banco antigo se existir
if os.path.exists(DB_NAME):
    try:
        os.remove(DB_NAME)
        print("🗑️  Banco de dados antigo removido.")
    except PermissionError:
        print("❌ ERRO: Pare o servidor (app.py) antes de rodar este script!")
        exit()

# 2. Criar nova conexão
conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

print("🏗️  Criando tabelas...")

# --- TABELAS DE EQUIPE E SAAS ---
cursor.execute('''CREATE TABLE equipe (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    login TEXT UNIQUE,
    senha TEXT,
    cargo TEXT
)''')

cursor.execute('''CREATE TABLE lojas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_responsavel TEXT,
    nome_loja TEXT,
    email_login TEXT UNIQUE,
    senha TEXT,
    telefone TEXT,
    status INTEGER DEFAULT 1,
    data_criacao TEXT
)''')

# --- TABELAS DA LOJA (O QUE ESTAVA FALTANDO) ---
cursor.execute('''CREATE TABLE produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    descricao TEXT,
    preco REAL,
    imagem TEXT,
    categoria TEXT,
    destaque INTEGER DEFAULT 0
)''')

cursor.execute('''CREATE TABLE ingredientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    qtd_estoque INTEGER NOT NULL
)''')

cursor.execute('''CREATE TABLE receitas (
    produto_id INTEGER,
    ingrediente_id INTEGER,
    qtd_necessaria INTEGER,
    FOREIGN KEY(produto_id) REFERENCES produtos(id),
    FOREIGN KEY(ingrediente_id) REFERENCES ingredientes(id)
)''')

cursor.execute('''CREATE TABLE pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER,
    itens TEXT,
    total REAL,
    data_hora TEXT,
    status TEXT DEFAULT "Pendente",
    mesa INTEGER,
    avaliacao INTEGER,
    endereco TEXT,
    forma_pagamento TEXT,
    troco_para REAL,
    taxa_entrega REAL
)''')

cursor.execute('''CREATE TABLE clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    email TEXT UNIQUE,
    senha TEXT,
    saldo_cashback REAL DEFAULT 0,
    total_gasto REAL DEFAULT 0
)''')

# --- TABELAS DE CONFIG E MARKETING ---
cursor.execute('CREATE TABLE config (chave TEXT PRIMARY KEY, valor TEXT)')
cursor.execute('CREATE TABLE logs (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT, acao TEXT, detalhes TEXT, data_hora TEXT)')
cursor.execute('CREATE TABLE cupons (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT UNIQUE NOT NULL, desconto INTEGER NOT NULL)')
cursor.execute('CREATE TABLE banners (id INTEGER PRIMARY KEY AUTOINCREMENT, imagem TEXT, titulo TEXT, ativo INTEGER DEFAULT 1)')
cursor.execute('CREATE TABLE adicionais (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, preco REAL, categoria_alvo TEXT)')

print("🌱 Inserindo dados iniciais...")

# 1. CRIAR USUÁRIOS (ADMIN)
senha_hash = generate_password_hash('123456') # Senha fácil para teste
cursor.execute("INSERT INTO equipe (nome, login, senha, cargo) VALUES (?, ?, ?, ?)", 
               ('Super Admin', 'admin', senha_hash, 'admin'))
cursor.execute("INSERT INTO equipe (nome, login, senha, cargo) VALUES (?, ?, ?, ?)", 
               ('Cozinheiro Chefe', 'cozinha', senha_hash, 'cozinha'))
cursor.execute("INSERT INTO equipe (nome, login, senha, cargo) VALUES (?, ?, ?, ?)", 
               ('Garçom Salão', 'garcom', senha_hash, 'garcom'))

# 2. CRIAR INGREDIENTES (PARA NÃO DAR O ERRO QUE DEU)
cursor.execute("INSERT INTO ingredientes (nome, qtd_estoque) VALUES ('Pão Brioche', 100)")
cursor.execute("INSERT INTO ingredientes (nome, qtd_estoque) VALUES ('Carne 180g', 100)")
cursor.execute("INSERT INTO ingredientes (nome, qtd_estoque) VALUES ('Queijo Cheddar', 100)")
cursor.execute("INSERT INTO ingredientes (nome, qtd_estoque) VALUES ('Refrigerante Lata', 200)")

# 3. CRIAR PRODUTOS BÁSICOS
cursor.execute("INSERT INTO produtos (nome, descricao, preco, imagem, categoria) VALUES (?,?,?,?,?)", 
               ('X-Alloy Burger', 'O clássico da casa', 25.00, 'https://img.freepik.com/fotos-gratis/hamburguer-de-vista-frontal-em-um-carrinho_141793-15542.jpg', 'Hambúrgueres'))
cursor.execute("INSERT INTO produtos (nome, descricao, preco, imagem, categoria) VALUES (?,?,?,?,?)", 
               ('Coca-Cola', 'Gelada 350ml', 6.00, 'https://img.freepik.com/fotos-gratis/bebida-de-refrigerante-refrescante-em-copos_144627-17539.jpg', 'Bebidas'))

# 4. CONFIGURAÇÕES
configs = [
    ('nome_loja', 'Alloy Food Enterprise'),
    ('taxa_entrega', '5.00'),
    ('hora_abertura', '00:00'),
    ('hora_fechamento', '23:59'),
    ('pwa_cor_tema', '#FF6600'),
    ('pwa_cor_fundo', '#FFFFFF')
]
for k, v in configs:
    cursor.execute("INSERT OR IGNORE INTO config (chave, valor) VALUES (?,?)", (k, v))

conn.commit()
conn.close()

print("✅ SUCESSO TOTAL! Banco de dados recriado com todas as tabelas.")
print("-------------------------------------------------------------")
print("👉 Agora rode: python app.py")
print("👉 Login: admin")
print("👉 Senha: 123456")
print("-------------------------------------------------------------")