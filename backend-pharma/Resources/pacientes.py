from flask import jsonify, request
from flask_jwt_extended import jwt_required
from flask_restful import Resource, marshal_with
from models.pacientes import Paciente, paciente_fields
from helpers.database import db
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import and_, or_

class PacienteListResource(Resource):

    @jwt_required()
    @marshal_with(paciente_fields)
    def get(self):
        try:
            pacientes = Paciente.query.all()
            return pacientes, 200
        except Exception as e:
            print("Erro ao listar pacientes:", e)
            return {"erro": "Erro interno do servidor"}, 500

    @jwt_required()
    @marshal_with(paciente_fields)
    def post(self):
        try:
            data = request.get_json()

            required_fields = ['nome', 'cartao_sus', 'rg', 'cpf', 'telefone', 'rua', 'numero', 'bairro']
            for field in required_fields:
                if not data.get(field):
                    return {"erro": f"{field} é obrigatório"}, 400

            if len(data['cpf']) != 11 or not data['cpf'].isdigit():
                return {"erro": "CPF deve conter 11 dígitos numéricos"}, 400

            if len(data['cartao_sus']) != 15 or not data['cartao_sus'].isdigit():
                return {"erro": "Cartão SUS deve conter 15 dígitos numéricos"}, 400

            if len(data['rg']) not in (7, 10) or not data['rg'].isdigit():
                return {"erro": "RG deve conter 7 ou 10 dígitos numéricos"}, 400
            
            if not data['numero'].isdigit():
                return {"erro": "Número deve conter apenas dígitos"}, 400
            
            # Verifica se já existe algum paciente com os mesmos dados
            existing_paciente = Paciente.query.filter(
                or_(
                    Paciente.cartao_sus == data['cartao_sus'],
                    Paciente.cpf == data['cpf'],
                    Paciente.rg == data['rg']
                )
            ).first()

            if existing_paciente:
                conflicts = []
                if existing_paciente.cartao_sus == data['cartao_sus']:
                    conflicts.append("Cartão SUS")
                if existing_paciente.cpf == data['cpf']:
                    conflicts.append("CPF")
                if existing_paciente.rg == data['rg']:
                    conflicts.append("RG")
                
                return {
                    "erro": "Dados já cadastrados",
                    "conflitos": conflicts,
                    "mensagem": f"Já existe um paciente cadastrado com: {', '.join(conflicts)}"
                }, 400

            novo_paciente = Paciente(
                nome=data['nome'],
                cartao_sus=data['cartao_sus'],
                rg=data['rg'],
                cpf=data['cpf'],
                telefone=data['telefone'],
                rua=data['rua'],
                numero=data['numero'],
                bairro=data['bairro']
            )
            
            db.session.add(novo_paciente)
            db.session.commit()
            return novo_paciente, 201

        except Exception as e:
            db.session.rollback()
            print("Erro ao cadastrar paciente:", e)
            return {"erro": "Erro interno ao cadastrar"}, 500


class PacienteVerificarResource(Resource):
    @jwt_required()
    def post(self):
        try:
            data = request.get_json()
            paciente_id = data.get('id')  # Para edição, pode ser None
            
            conflicts = {}
            
            if 'cartao_sus' in data:
                query = Paciente.query.filter(Paciente.cartao_sus == data['cartao_sus'])
                if paciente_id:
                    query = query.filter(Paciente.id != paciente_id)
                if query.first():
                    conflicts['cartao_sus'] = True
            
            if 'cpf' in data:
                query = Paciente.query.filter(Paciente.cpf == data['cpf'])
                if paciente_id:
                    query = query.filter(Paciente.id != paciente_id)
                if query.first():
                    conflicts['cpf'] = True
            
            if 'rg' in data:
                query = Paciente.query.filter(Paciente.rg == data['rg'])
                if paciente_id:
                    query = query.filter(Paciente.id != paciente_id)
                if query.first():
                    conflicts['rg'] = True
            
            if conflicts:
                return {
                    "exists": True,
                    "conflicts": conflicts,
                    "message": "Dados já cadastrados para outro paciente"
                }, 200
            else:
                return {"exists": False}, 200
                
        except Exception as e:
            print("Erro ao verificar paciente:", e)
            return {"erro": "Erro interno ao verificar paciente"}, 500


class PacienteResource(Resource):

    @jwt_required()
    @marshal_with(paciente_fields)
    def get(self, id):
        try:
            paciente = Paciente.query.get(id)
            if not paciente:
                return {"erro": "Paciente não encontrado"}, 404
            return paciente, 200
        except Exception as e:
            print("Erro ao buscar paciente:", e)
            return {"erro": "Erro interno ao buscar paciente"}, 500

    @jwt_required()
    @marshal_with(paciente_fields)
    def put(self, id):
        try:
            data = request.get_json()
            paciente = Paciente.query.get(id)

            if not paciente:
                return {"erro": "Paciente não encontrado"}, 404

            # Verifica conflitos antes de atualizar
            check_data = {}
            if 'cartao_sus' in data:
                check_data['cartao_sus'] = data['cartao_sus']
            if 'cpf' in data:
                check_data['cpf'] = data['cpf']
            if 'rg' in data:
                check_data['rg'] = data['rg']
            
            if check_data:
                check_data['id'] = id
                verificar_response = PacienteVerificarResource().post()
                if verificar_response[1] != 200 or verificar_response[0].get('exists'):
                    return verificar_response

            if 'nome' in data:
                paciente.nome = data['nome']

            if 'cartao_sus' in data:
                novo_cartao_sus = data['cartao_sus']
                if len(novo_cartao_sus) != 15 or not novo_cartao_sus.isdigit():
                    return {"erro": "Cartão SUS deve conter 15 dígitos numéricos"}, 400
                paciente.cartao_sus = novo_cartao_sus

            if 'rg' in data:
                novo_rg = data['rg']
                if len(novo_rg) not in (7, 10) or not novo_rg.isdigit():
                    return {"erro": "RG deve conter 7 ou 10 dígitos numéricos"}, 400
                paciente.rg = novo_rg

            if 'cpf' in data:
                novo_cpf = data['cpf']
                if len(novo_cpf) != 11 or not novo_cpf.isdigit():
                    return {"erro": "CPF deve conter 11 dígitos numéricos"}, 400
                paciente.cpf = novo_cpf

            if 'telefone' in data:
                paciente.telefone = data['telefone']

            if 'rua' in data:
                paciente.rua = data['rua']

            if 'numero' in data:
                if not data['numero'].isdigit():
                    return {"erro": "Número deve conter apenas dígitos"}, 400
                paciente.numero = data['numero']

            if 'bairro' in data:
                paciente.bairro = data['bairro']

            db.session.commit()
            return paciente, 200

        except SQLAlchemyError as e:
            db.session.rollback()
            print("Erro ao atualizar paciente:", e)
            return {"erro": "Erro interno ao atualizar paciente"}, 500
        except Exception as e:
            db.session.rollback()
            print("Erro desconhecido ao atualizar:", e)
            return {"erro": "Erro interno do servidor"}, 500

    @jwt_required()
    def delete(self, id):
        try:
            paciente = Paciente.query.get(id)
            if not paciente:
                return {"erro": "Paciente não encontrado"}, 404

            db.session.delete(paciente)
            db.session.commit()
            return {"mensagem": "Paciente deletado com sucesso"}, 200

        except SQLAlchemyError as e:
            db.session.rollback()
            print("Erro ao deletar paciente:", e)
            return {"erro": "Erro interno ao deletar paciente"}, 500
        except Exception as e:
            db.session.rollback()
            print("Erro desconhecido ao deletar:", e)
            return {"erro": "Erro interno do servidor"}, 500


class PacienteBuscaResource(Resource):

    @jwt_required()
    @marshal_with(paciente_fields)
    def get(self):
        try:
            cpf = request.args.get('cpf')
            cartao_sus = request.args.get('numeroCartaoSUS')

            if not cpf and not cartao_sus:
                return {"erro": "Informe o CPF ou o Cartão SUS"}, 400

            if cpf:
                if len(cpf) != 11 or not cpf.isdigit():
                    return {"erro": "CPF inválido"}, 400
                paciente = Paciente.query.filter_by(cpf=cpf).first()
            else:
                if len(cartao_sus) != 15 or not cartao_sus.isdigit():
                    return {"erro": "Cartão SUS inválido"}, 400
                paciente = Paciente.query.filter_by(cartao_sus=cartao_sus).first()

            if not paciente:
                return {"erro": "Paciente não encontrado"}, 404

            return paciente, 200

        except SQLAlchemyError as e:
            print("Erro ao buscar paciente:", e)
            return {"erro": "Erro interno ao buscar paciente"}, 500
        except Exception as e:
            print("Erro desconhecido ao buscar paciente:", e)
            return {"erro": "Erro interno do servidor"}, 500