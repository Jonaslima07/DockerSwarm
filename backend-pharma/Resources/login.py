from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash
from models.usuarios import Usuarios

login_bp = Blueprint('login', __name__)

@login_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"mensagem": "Email e senha são obrigatórios"}), 400

    user = Usuarios.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.password, password):
        return jsonify({"mensagem": "Credenciais inválidas"}), 401

    # A identidade deve ser uma string simples (normalmente o ID do usuário)
    access_token = create_access_token(identity=str(user.id))

    return jsonify({
        "access_token": access_token,
        "user": {
            "id": user.id,
            "name": getattr(user, "name", None),
            "email": user.email,
            "role": getattr(user, "role", None),
            "cadastroCompleto": getattr(user, "cadastro_completo", None),
            "emailConfirmed": getattr(user, "emailConfirmed", None)
        }
    }), 200