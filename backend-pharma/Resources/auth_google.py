import google.auth.transport.requests
import google.oauth2.id_token
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token
from helpers.database import db

from models.usuarios import Usuarios

auth_bp = Blueprint('auth', __name__)

@auth_bp.route("/auth/google/callback", methods=["POST"])
def google_login():
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        return jsonify({"mensagem": "Token do Google não fornecido"}), 400

    google_token = auth_header.split(" ")[1]

    try:
        request_adapter = google.auth.transport.requests.Request()
        id_info = google.oauth2.id_token.verify_oauth2_token(
            google_token, request_adapter
        )

        email = id_info.get("email")
        name = id_info.get("name")

        user = Usuarios.query.filter_by(email=email).first()

        if not user:
            user = Usuarios(nome=name, email=email, senha="", role="farmacêutico")
            db.session.add(user)
            db.session.commit()

        token = create_access_token(identity=user.id)

        return jsonify({
            "access_token": token,
            "user": {
                "id": user.id,
                "name": user.nome,
                "email": user.email,
                "role": user.role
            }
        }), 200

    except Exception as e:
        return jsonify({"mensagem": "Erro ao verificar token do Google", "erro": str(e)}), 400
