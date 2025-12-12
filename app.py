from flask import Flask, session
from database import init_db
from extensions import socketio
import os

# Importa as rotas (Blueprints)
from routes_loja import loja_bp
from routes_admin import admin_bp
from routes_super import super_bp

app = Flask(__name__)

# CONFIGURAÇÕES DE SEGURANÇA
app.secret_key = os.environ.get('SECRET_KEY', 'chave_secreta_padrao_desenvolvimento')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 # Limite de upload 16MB

# REGISTRO DE BLUEPRINTS
app.register_blueprint(loja_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(super_bp)

# INICIALIZA BANCO E SOCKET
init_db()
socketio.init_app(app, async_mode='eventlet') # Importante para o KDS funcionar na nuvem

# RODA O APP
if __name__ == '__main__':
    # No PC roda normal, na nuvem o Gunicorn assume o controle
    socketio.run(app, debug=True, port=5000)