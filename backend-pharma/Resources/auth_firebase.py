from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from firebase_admin import auth as firebase_auth
from models.usuarios import Usuarios
from helpers.database import db
from datetime import datetime
from werkzeug.security import generate_password_hash
import uuid

auth_firebase_bp = Blueprint('auth_firebase', __name__)

@auth_firebase_bp.route('/auth/firebase', methods=['POST'])
def auth_firebase():
    data = request.get_json()
    if not data or 'idToken' not in data:
        return jsonify({"mensagem": "Token Firebase não fornecido"}), 400

    try:
        # Verifica o token do Firebase
        decoded_token = firebase_auth.verify_id_token(data['idToken'])
        email = decoded_token.get('email')
        name = decoded_token.get('name', 'Usuário Firebase')

        if not email:
            return jsonify({"mensagem": "Email não encontrado no token"}), 400

        # Busca usuário existente apenas por email
        user = Usuarios.query.filter_by(email=email).first()

        if not user:
            # Cria novo usuário sem firebase_uid
            user = Usuarios(
                name=name,
                email=email,
                password=generate_password_hash(str(uuid.uuid4())),  # Senha aleatória
                role="farmacêutico",
                emailConfirmed=True
            )
            db.session.add(user)
        else:
            # Apenas confirma o email se não estiver confirmado
            if not user.emailConfirmed:
                user.emailConfirmed = True

        db.session.commit()

        # Cria token JWT com identity como string (ID do usuário)
        access_token = create_access_token(identity=str(user.id))

        return jsonify({
            "access_token": access_token,
            "user": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
                "emailConfirmed": user.emailConfirmed,
                "cadastroCompleto": getattr(user, 'cadastro_completo', False)
            }
        }), 200

    except firebase_auth.ExpiredIdTokenError:
        return jsonify({"mensagem": "Token Firebase expirado"}), 401
    except firebase_auth.InvalidIdTokenError:
        return jsonify({"mensagem": "Token Firebase inválido"}), 401
    except Exception as e:
        db.session.rollback()
        print(f"Erro no login com Firebase: {str(e)}")
        return jsonify({"mensagem": "Erro interno no servidor"}), 500