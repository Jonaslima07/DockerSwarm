from flask import Blueprint, request, jsonify, current_app
from flask_restful import Resource, reqparse, marshal_with
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.usuarios import Usuarios, usuarios_fields
from helpers.database import db
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import pytz
from email_validator import validate_email, EmailNotValidError
from sqlalchemy import or_
from flask_mail import Message

usuario_blueprint = Blueprint('usuarios', __name__)

usuario_parser = reqparse.RequestParser()
usuario_parser.add_argument('name', type=str, required=True)
usuario_parser.add_argument('email', type=str, required=True)
usuario_parser.add_argument('phone', type=str, required=True)
usuario_parser.add_argument('password', type=str, required=True)
usuario_parser.add_argument('birthDate', type=str, required=True)
usuario_parser.add_argument('crf', type=str, required=False)
usuario_parser.add_argument('role', type=str, required=True)


def calcular_idade(data_nascimento):
    hoje = date.today()
    return hoje.year - data_nascimento.year - ((hoje.month, hoje.day) < (data_nascimento.month, data_nascimento.day))

def enviar_email_confirmacao(destinatario, nome_usuario):
    try:
        mail = current_app.extensions['mail']
        
        print(f"🎯 Tentando enviar email para: {destinatario}")
        
        msg = Message(
            subject="🎉 Conta Criada com Sucesso - PharmaSys",
            recipients=[destinatario],
            body=f"""
Olá {nome_usuario},

Sua conta no PharmaSys foi criada com sucesso!

Aproveite bem as funcionalidades que nosso sistema tem a oferecer.

Atenciosamente,
Equipe PharmaSys
            """
        )
        
        mail.send(msg)
        print(f"✅ Email de confirmação enviado para: {destinatario}")
        return True
        
    except Exception as e:
        print(f"❌ Erro ao enviar email: {e}")
        return False

class UsuarioResource(Resource):
    @marshal_with(usuarios_fields)
    @jwt_required()
    def get(self, id):
        current_user_id = get_jwt_identity()
        if str(current_user_id) != str(id):
            return {"mensagem": "Acesso negado"}, 403

        usuario = Usuarios.query.get_or_404(id)
        br_tz = pytz.timezone('America/Sao_Paulo')

        created_at_br = (
            pytz.utc.localize(usuario.createdAt).astimezone(br_tz)
            if usuario.createdAt.tzinfo is None
            else usuario.createdAt.astimezone(br_tz)
        )

        return {
            'id': usuario.id,
            'name': usuario.name,
            'email': usuario.email,
            'phone': usuario.phone,
            'crf': usuario.crf,
            'role': usuario.role,
            'createdAt': created_at_br.isoformat(),
            'createdAtFormatted': created_at_br.strftime('%d/%m/%Y %H:%M'),
            'currentTime': datetime.now(br_tz).strftime('%d/%m/%Y %H:%M')
        }

    @jwt_required()
    def patch(self, id):
        current_user_id = get_jwt_identity()
        if str(current_user_id) != str(id):
            return {"mensagem": "Acesso negado"}, 403

        usuario = Usuarios.query.get_or_404(id)
        data = request.get_json()

        # Email
        novo_email = data.get('email', usuario.email)
        if novo_email != usuario.email:
            if Usuarios.query.filter_by(email=novo_email).first():
                return {"mensagem": "Email já cadastrado."}, 400
            try:
                validate_email(novo_email)
            except EmailNotValidError:
                return {"mensagem": "Formato de e-mail inválido."}, 400
            usuario.email = novo_email

        # Telefone
        novo_telefone = data.get('phone', usuario.phone)
        if novo_telefone != usuario.phone:
            if Usuarios.query.filter_by(phone=novo_telefone).first():
                return {"mensagem": "Telefone já cadastrado."}, 400
            usuario.phone = novo_telefone

        # CRF
        novo_crf = data.get('crf', usuario.crf)
        if novo_crf and novo_crf != usuario.crf:
            if Usuarios.query.filter_by(crf=novo_crf).first():
                return {"mensagem": "CRF já cadastrado."}, 400
            usuario.crf = novo_crf

        # Data de nascimento
        nova_data_nasc_str = data.get('birthDate')
        if nova_data_nasc_str:
            nova_data_nasc = datetime.strptime(nova_data_nasc_str, '%Y-%m-%d').date()
            
            # VALIDAÇÃO DE DATA FUTURA
            hoje = date.today()
            if nova_data_nasc > hoje:
                return {"mensagem": "Data de nascimento não pode ser futura."}, 400
                
            if calcular_idade(nova_data_nasc) > 65:
                return {"mensagem": "Idade máxima permitida é 65 anos."}, 400
            usuario.birthDate = nova_data_nasc

        # Senha
        current_password = data.get('currentPassword')
        new_password = data.get('newPassword')
        if new_password:
            if len(new_password) < 6:
                return {"mensagem": "A senha deve ter pelo menos 6 caracteres."}, 400
            if not current_password or not check_password_hash(usuario.password, current_password):
                return {"mensagem": "Senha atual incorreta"}, 400
            usuario.password = generate_password_hash(new_password)

        usuario.name = data.get('name', usuario.name)

        db.session.commit()

        return {
            'id': usuario.id,
            'name': usuario.name,
            'email': usuario.email,
            'phone': usuario.phone,
            'crf': usuario.crf,
            'role': usuario.role
        }, 200

    @jwt_required()
    def delete(self, id):
        current_user_id = get_jwt_identity()
        if str(current_user_id) != str(id):
            return {"mensagem": "Acesso negado"}, 403

        usuario = Usuarios.query.get_or_404(id)
        db.session.delete(usuario)
        db.session.commit()
        return {"mensagem": "Usuário deletado com sucesso"}, 204


class UsuarioListResource(Resource):
    @marshal_with(usuarios_fields)
    @jwt_required()
    def get(self):
        current_user_id = get_jwt_identity()
        usuario_logado = Usuarios.query.get(current_user_id)

        if not usuario_logado or usuario_logado.role != 'administrador':
            return {"mensagem": "Apenas administradores podem visualizar todos os usuários."}, 403

        email = request.args.get('email')
        if email:
            return Usuarios.query.filter_by(email=email).all()

        return Usuarios.query.all()

    @marshal_with(usuarios_fields)
    def post(self):
        data = usuario_parser.parse_args()

        try:
            validate_email(data['email'])
        except EmailNotValidError:
            return {"mensagem": "Formato de e-mail inválido."}, 400

        if Usuarios.query.filter_by(email=data['email']).first():
            return {"mensagem": "Email já cadastrado."}, 400

        if Usuarios.query.filter_by(phone=data['phone']).first():
            return {"mensagem": "Telefone já cadastrado."}, 400

        crf = data.get('crf')
        if crf and Usuarios.query.filter_by(crf=crf).first():
            return {"mensagem": "CRF já cadastrado."}, 400

        birth_date = datetime.strptime(data['birthDate'], '%Y-%m-%d').date()
        
        # VALIDAÇÃO DE DATA FUTURA
        hoje = date.today()
        if birth_date > hoje:
            return {"mensagem": "Data de nascimento não pode ser futura."}, 400
            
        if calcular_idade(birth_date) > 65:
            return {"mensagem": "Idade máxima permitida é 65 anos."}, 400

        if len(data['password']) < 6:
            return {"mensagem": "A senha deve ter pelo menos 6 caracteres."}, 400

        br_tz = pytz.timezone("America/Sao_Paulo")
        novo_usuario = Usuarios(
            name=data['name'],
            email=data['email'],
            phone=data['phone'],
            password=generate_password_hash(data['password']),
            birthDate=birth_date,
            crf=crf,
            role=data['role'],
            createdAt=datetime.now(br_tz),
            emailConfirmed=True
        )

        db.session.add(novo_usuario)
        db.session.commit()

        # ✅ ENVIAR EMAIL DE CONFIRMAÇÃO
        try:
            enviar_email_confirmacao(novo_usuario.email, novo_usuario.name)
        except Exception as e:
            print(f"⚠️  Usuário criado mas email não enviado: {e}")

        return novo_usuario, 201


class CompletarCadastroResource(Resource):
    @jwt_required()
    def post(self):
        user_id = get_jwt_identity()
        usuario = Usuarios.query.get_or_404(user_id)
        data = request.get_json()

        novo_telefone = data.get('phone', usuario.phone)
        if novo_telefone != usuario.phone:
            if Usuarios.query.filter_by(phone=novo_telefone).first():
                return {"mensagem": "Telefone já cadastrado."}, 400
            usuario.phone = novo_telefone

        nova_data_nasc_str = data.get('birthDate')
        if nova_data_nasc_str:
            nova_data_nasc = datetime.strptime(nova_data_nasc_str, '%Y-%m-%d').date()
            
            # VALIDAÇÃO DE DATA FUTURA
            hoje = date.today()
            if nova_data_nasc > hoje:
                return {"mensagem": "Data de nascimento não pode ser futura."}, 400
                
            if calcular_idade(nova_data_nasc) > 65:
                return {"mensagem": "Idade máxima permitida é 65 anos."}, 400
            usuario.birthDate = nova_data_nasc

        novo_crf = data.get('crf', usuario.crf)
        if novo_crf and novo_crf != usuario.crf:
            if Usuarios.query.filter_by(crf=novo_crf).first():
                return {"mensagem": "CRF já cadastrado."}, 400
            usuario.crf = novo_crf

        senha = data.get('password')
        if senha:
            if len(senha) < 6:
                return {"mensagem": "A senha deve ter pelo menos 6 caracteres."}, 400
            usuario.password = generate_password_hash(senha)

        usuario.cadastro_completo = True
        db.session.commit()

        return {
            'mensagem': 'Cadastro completado com sucesso!',
            'user': {
                'id': usuario.id,
                'name': usuario.name,
                'email': usuario.email,
                'role': usuario.role,
                'cadastroCompleto': usuario.cadastro_completo
            }
        }, 200


class UsuarioLogadoResource(Resource):
    @marshal_with(usuarios_fields)
    @jwt_required()
    def get(self):
        user_id = get_jwt_identity()
        usuario = Usuarios.query.get_or_404(user_id)
        return usuario, 200


class VerificarCadastroResource(Resource):
    def get(self):
        email = request.args.get('email')
        if not email:
            return {"mensagem": "Email não fornecido."}, 400

        usuario = Usuarios.query.filter_by(email=email).first()
        if usuario:
            return {"cadastroCompleto": usuario.cadastro_completo}, 200
        return {"cadastroCompleto": False}, 200


class VerificarEmailConfirmadoResource(Resource):
    def get(self):
        email = request.args.get('email')
        if not email:
            return {"mensagem": "Email não fornecido."}, 400
        usuario = Usuarios.query.filter_by(email=email).first()
        if not usuario:
            return {"emailConfirmed": False}, 200
        return {"emailConfirmed": usuario.emailConfirmed}, 200


class RegistroPublicoResource(Resource):
    @marshal_with(usuarios_fields)
    def post(self):
        data = usuario_parser.parse_args()

        try:
            validate_email(data['email'])
        except EmailNotValidError:
            return {"mensagem": "Formato de e-mail inválido."}, 400

        if Usuarios.query.filter_by(email=data['email']).first():
            return {"mensagem": "Email já cadastrado."}, 400

        if Usuarios.query.filter_by(phone=data['phone']).first():
            return {"mensagem": "Telefone já cadastrado."}, 400

        crf = data.get('crf')
        if crf and Usuarios.query.filter_by(crf=crf).first():
            return {"mensagem": "CRF já cadastrado."}, 400

        birth_date = datetime.strptime(data['birthDate'], '%Y-%m-%d').date()
        
        # VALIDAÇÃO DE DATA FUTURA
        hoje = date.today()
        if birth_date > hoje:
            return {"mensagem": "Data de nascimento não pode ser futura."}, 400
            
        if calcular_idade(birth_date) > 65:
            return {"mensagem": "Idade máxima permitida é 65 anos."}, 400

        if len(data['password']) < 6:
            return {"mensagem": "A senha deve ter pelo menos 6 caracteres."}, 400

        br_tz = pytz.timezone("America/Sao_Paulo")
        novo_usuario = Usuarios(
            name=data['name'],
            email=data['email'],
            phone=data['phone'],
            password=generate_password_hash(data['password']),
            birthDate=birth_date,
            crf=crf,
            role=data['role'],
            createdAt=datetime.now(br_tz),
            emailConfirmed=True,
        )

        db.session.add(novo_usuario)
        db.session.commit()

        # ✅ ENVIAR EMAIL DE CONFIRMAÇÃO
        try:
            enviar_email_confirmacao(novo_usuario.email, novo_usuario.name)
        except Exception as e:
            print(f"⚠️  Usuário criado mas email não enviado: {e}")

        return novo_usuario, 201

    @marshal_with(usuarios_fields)
    def get(self):
        email = request.args.get('email')
        if not email:
            return {"mensagem": "Email não fornecido."}, 400

        usuario = Usuarios.query.filter_by(email=email).first()
        if not usuario:
            return {"mensagem": "Usuário não encontrado."}, 404

        return usuario, 200


class VerificarUsuarioResource(Resource):
    def get(self):
        email = request.args.get('email')
        phone = request.args.get('phone')
        crf = request.args.get('crf')

        if not email and not phone and not crf:
            return {"mensagem": "Informe pelo menos um campo: email, phone ou crf."}, 400

        filtros = []
        if email:
            filtros.append(Usuarios.email == email)
        if phone:
            filtros.append(Usuarios.phone == phone)
        if crf:
            filtros.append(Usuarios.crf == crf)

        usuario = Usuarios.query.filter(or_(*filtros)).first()

        if usuario:
            return {
                "existe": True,
                "campos": {
                    "email": usuario.email == email if email else None,
                    "phone": usuario.phone == phone if phone else None,
                    "crf": usuario.crf == crf if crf else None
                },
                "mensagem": "Já existe um usuário com um dos dados informados."
            }, 200

        return {"existe": False}, 200