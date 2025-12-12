import sqlite3
import os
from werkzeug.security import generate_password_hash

print("--- INICIANDO RESET DE ADMIN ---")

# 1. Tenta apagar o banco antigo para começar do zero
try:
    if os.path.exists("alloy.db"):
        os.remove("alloy.db")
        print("✅ Banco de dados antigo apagado.")
except PermissionError:
    print("❌ ERRO: Feche o terminal onde o 'app.py' está rodando e tente de novo!")
    exit()

# 2. Conecta (o arquivo será criado novo automaticamente)
conn = sqlite3.connect('alloy.db')
print("✅ Novo banco criado.")

# 3. Recria a Tabela de Equipe
conn.execute('''
    CREATE TABLE IF NOT EXISTS equipe (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        login TEXT UNIQUE,
        senha TEXT,
        cargo TEXT
    )
''')

# 4. Recria as outras tabelas essenciais para não dar erro no login
conn.execute('CREATE TABLE IF NOT EXISTS produtos (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, descricao TEXT, preco REAL, imagem TEXT, categoria TEXT, destaque INTEGER DEFAULT 0)')
conn.execute('CREATE TABLE IF NOT EXISTS ingredientes (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, qtd_estoque INTEGER NOT NULL)')
conn.execute('CREATE TABLE IF NOT EXISTS receitas (produto_id INTEGER, ingrediente_id INTEGER, qtd_necessaria INTEGER)')
conn.execute('CREATE TABLE IF NOT EXISTS pedidos (id INTEGER PRIMARY KEY AUTOINCREMENT, cliente_id INTEGER, itens TEXT, total REAL, data_hora TEXT, status TEXT, mesa INTEGER, avaliacao INTEGER, endereco TEXT, forma_pagamento TEXT, troco_para REAL, taxa_entrega REAL)')
conn.execute('CREATE TABLE IF NOT EXISTS clientes (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, email TEXT UNIQUE, senha TEXT, saldo_cashback REAL DEFAULT 0, total_gasto REAL DEFAULT 0)')
conn.execute('CREATE TABLE IF NOT EXISTS config (chave TEXT PRIMARY KEY, valor TEXT)')
conn.execute('CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT, acao TEXT, detalhes TEXT, data_hora TEXT)')
conn.execute('CREATE TABLE IF NOT EXISTS cupons (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT UNIQUE, desconto INTEGER)')
conn.execute('CREATE TABLE IF NOT EXISTS banners (id INTEGER PRIMARY KEY AUTOINCREMENT, imagem TEXT, titulo TEXT, ativo INTEGER DEFAULT 1)')
conn.execute('CREATE TABLE IF NOT EXISTS adicionais (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT, preco REAL, categoria_alvo TEXT)')
conn.execute('CREATE TABLE IF NOT EXISTS lojas (id INTEGER PRIMARY KEY AUTOINCREMENT, nome_responsavel TEXT, nome_loja TEXT, email_login TEXT UNIQUE, senha TEXT, telefone TEXT, status INTEGER DEFAULT 1, data_criacao TEXT)')

# 5. INSERE O ADMIN NA FORÇA
senha_forte = generate_password_hash('123456') # Vamos usar 123456 para testar

try:
    conn.execute("INSERT INTO equipe (nome, login, senha, cargo) VALUES (?, ?, ?, ?)", 
                 ('Super Admin', 'admin', senha_forte, 'admin'))
    
    # Insere configurações básicas para o site não quebrar
    conn.execute("INSERT OR IGNORE INTO config (chave, valor) VALUES ('nome_loja', 'Alloy Reset')")
    conn.execute("INSERT OR IGNORE INTO config (chave, valor) VALUES ('taxa_entrega', '5.00')")
    
    conn.commit()
    print("✅ USUÁRIO CRIADO COM SUCESSO!")
    print("--------------------------------")
    print("LOGIN: admin")
    print("SENHA: 123456")
    print("--------------------------------")
    
except Exception as e:
    print(f"❌ Erro ao criar usuário: {e}")

conn.close()