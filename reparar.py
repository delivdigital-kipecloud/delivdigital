import sqlite3
from werkzeug.security import generate_password_hash

print("--- INICIANDO REPARAÇÃO DO USUÁRIO ADMIN ---")

try:
    # 1. Conecta ao banco
    conn = sqlite3.connect('alloy.db')
    cursor = conn.cursor()

    # 2. Limpa a tabela de equipe antiga (para garantir que não há lixo)
    cursor.execute("DROP TABLE IF EXISTS equipe")
    
    # 3. Cria a tabela novamente (garantindo a estrutura certa)
    cursor.execute('''
        CREATE TABLE equipe (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT,
            login TEXT UNIQUE,
            senha TEXT,
            cargo TEXT
        )
    ''')

    # 4. Cria a senha criptografada
    senha_hash = generate_password_hash('123456')

    # 5. Insere o Admin
    cursor.execute("INSERT INTO equipe (nome, login, senha, cargo) VALUES (?, ?, ?, ?)", 
                   ('Super Admin', 'admin', senha_hash, 'admin'))

    conn.commit()
    conn.close()
    
    print("\n✅ SUCESSO! Usuário recriado.")
    print("--------------------------------")
    print("USUÁRIO: admin")
    print("SENHA:   123456")
    print("--------------------------------")
    print("Agora rode o 'python app.py' novamente.")

except Exception as e:
    print(f"\n❌ ERRO: {e}")
    print("Tente fechar todos os terminais e abrir de novo.")