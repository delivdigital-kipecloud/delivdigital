from flask_socketio import SocketIO

# Cria o objeto vazio. O cors_allowed_origins='*' evita erros de conexão no navegador.
socketio = SocketIO(cors_allowed_origins='*')