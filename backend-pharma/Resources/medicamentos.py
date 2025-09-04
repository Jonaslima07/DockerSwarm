from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from flask_restful import Resource, reqparse, marshal_with
from sqlalchemy import func
from models.lotes import Lotes
from models.medicamentos import Medicamentos, medicamentos_fields
from helpers.database import db
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from datetime import datetime

medicamentos_parser = reqparse.RequestParser()
medicamentos_parser.add_argument('number', type=str, required=True, help='Código do lote de farmácia é obrigatório')
medicamentos_parser.add_argument('lotNumber', type=str, required=True, help='Lote de compra é obrigatório')
medicamentos_parser.add_argument('medicationName', type=str, required=True, help='Nome do medicamento é obrigatório')
medicamentos_parser.add_argument('medicationImage', type=str, required=False)
medicamentos_parser.add_argument('manufacturingDate', type=str, required=True)
medicamentos_parser.add_argument('expirationDate', type=str, required=True)
medicamentos_parser.add_argument('quantity', type=int, required=True)
medicamentos_parser.add_argument('manufacturer', type=str, required=True)
medicamentos_parser.add_argument('grams', type=float, required=True)

def parse_date(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        print("Formato de data inválido. Use YYYY-MM-DD")
        return None

def normalize_str(value):
    """Normaliza strings para comparação case-insensitive (mantém original)"""
    return value.lower().strip() if value else value

class MedicamentoListResource(Resource):
    @jwt_required()
    @marshal_with(medicamentos_fields)
    def get(self):
        try:
            current_user = get_jwt_identity()
            print(f"Usuário autenticado: {current_user}")
            medicamentos = Medicamentos.query.all()
            return medicamentos
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Erro SQLAlchemy: {str(e)}")
            return {"message": "Erro ao acessar lotes no banco de dados"}, 500
        except Exception as e:
            print(f"Erro inesperado: {str(e)}")
            return {"message": "Erro interno no servidor"}, 500

    @jwt_required()
    def post(self):
        try:
            data = medicamentos_parser.parse_args()
            
            # Normaliza os dados apenas para comparação
            norm_number = normalize_str(data['number'])
            norm_lotNumber = normalize_str(data['lotNumber'])
            norm_medicationName = normalize_str(data['medicationName'])

            # Verifica se já existe um medicamento com o mesmo number e medicationName
            if Medicamentos.query.filter(
                func.lower(Medicamentos.number) == norm_number,
                func.lower(Medicamentos.medicationName) == norm_medicationName
            ).first():
                print("Código do lote de farmácia já cadastrado para este medicamento")
                return {"message": "Código do lote de farmácia já cadastrado para este medicamento"}, 409

            # Verifica se já existe um medicamento com o mesmo lotNumber e medicationName
            if Medicamentos.query.filter(
                func.lower(Medicamentos.lotNumber) == norm_lotNumber,
                func.lower(Medicamentos.medicationName) == norm_medicationName
            ).first():
                print("Lote de compra já cadastrado para este medicamento")
                return {"message": "Lote de compra já cadastrado para este medicamento"}, 409

            # Verificação do lote correspondente
            lote = Lotes.query.filter(
                func.lower(Lotes.numeroLote) == norm_number,
                func.lower(Lotes.loteCompraMedicamento) == norm_lotNumber,
                func.lower(Lotes.nomeMedicamento) == norm_medicationName
            ).first()

            if not lote:
                print("Não existe lote correspondente a este medicamento. Cadastre o lote primeiro.")
                return {"message": "Não existe lote correspondente a este medicamento. Cadastre o lote primeiro."}, 400

            fabricacao = parse_date(data['manufacturingDate'])
            validade = parse_date(data['expirationDate'])

            if not fabricacao or not validade:
                return {"message": "Formato de data inválido. Use YYYY-MM-DD"}, 400

            if fabricacao >= validade:
                return {"message": "A data de fabricação deve ser anterior à data de validade"}, 400

            # Mantém a grafia original dos dados
            novo_medicamento = Medicamentos(
                number=data['number'],  # Mantém original
                lotNumber=data['lotNumber'],  # Mantém original
                medicationName=data['medicationName'],  # Mantém original
                medicationImage=data['medicationImage'],
                manufacturingDate=fabricacao,
                expirationDate=validade,
                quantity=data['quantity'],
                manufacturer=data['manufacturer'],  # Mantém original
                grams=data['grams'],
                lote_id=lote.id
            )

            db.session.add(novo_medicamento)
            db.session.commit()

            return {"message": "Medicamento criado com sucesso", "id": novo_medicamento.id}, 201

        except IntegrityError as e:
            db.session.rollback()
            print(f"Erro de integridade: {str(e)}")
            return {"message": "Erro de integridade nos dados. Verifique as relações."}, 400
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Erro SQLAlchemy: {str(e)}")
            return {"message": "Erro ao salvar medicamento no banco de dados"}, 500
        except Exception as e:
            db.session.rollback()
            print(f"Erro inesperado: {str(e)}")
            return {"message": "Erro interno do servidor"}, 500


class MedicamentoResource(Resource):
    @jwt_required()
    @marshal_with(medicamentos_fields)
    def get(self, id):
        try:
            medicamento = Medicamentos.query.get(id)
            if not medicamento:
                print("Medicamento não encontrado")
                return {"message": "Medicamento não encontrado"}, 404
            return medicamento  
        except SQLAlchemyError as e:
            print(f"Erro SQLAlchemy: {str(e)}")
            return {"message": "Erro ao buscar medicamento no banco de dados"}, 500
        except Exception as e:
            print(f"Erro inesperado: {str(e)}")
            return {"message": "Erro interno do servidor"}, 500

    @jwt_required()
    def put(self, id):
        try:
            data = medicamentos_parser.parse_args()
            medicamento = Medicamentos.query.get(id)

            if not medicamento:
                print("Medicamento não encontrado")
                return {"message": "Medicamento não encontrado"}, 404

            # Normaliza apenas para comparação
            norm_number = normalize_str(data['number'])
            norm_lotNumber = normalize_str(data['lotNumber'])
            norm_medicationName = normalize_str(data['medicationName'])

            # Verifica conflitos
            if Medicamentos.query.filter(
                func.lower(Medicamentos.number) == norm_number,
                func.lower(Medicamentos.medicationName) == norm_medicationName,
                Medicamentos.id != id
            ).first():
                return {"message": "Código do lote de farmácia já cadastrado para outro medicamento"}, 409

            if Medicamentos.query.filter(
                func.lower(Medicamentos.lotNumber) == norm_lotNumber,
                func.lower(Medicamentos.medicationName) == norm_medicationName,
                Medicamentos.id != id
            ).first():
                return {"message": "Lote de compra já cadastrado para outro medicamento"}, 409

            fabricacao = parse_date(data['manufacturingDate'])
            validade = parse_date(data['expirationDate'])

            if not fabricacao or not validade:
                return {"message": "Formato de data inválido. Use YYYY-MM-DD"}, 400

            if fabricacao >= validade:
                return {"message": "A data de fabricação deve ser anterior à data de validade"}, 400

            # Atualiza mantendo a grafia original
            medicamento.number = data['number']
            medicamento.lotNumber = data['lotNumber']
            medicamento.medicationName = data['medicationName']
            if data['medicationImage'] is not None:
                medicamento.medicationImage = data['medicationImage']
            medicamento.manufacturingDate = fabricacao
            medicamento.expirationDate = validade
            medicamento.quantity = data['quantity']
            medicamento.manufacturer = data['manufacturer']
            medicamento.grams = data['grams']

            db.session.commit()

            return {"message": "Medicamento atualizado com sucesso"}

        except IntegrityError as e:
            db.session.rollback()
            print(f"Erro de integridade: {str(e)}")
            return {"message": "Erro de integridade nos dados. Verifique as relações."}, 400
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Erro SQLAlchemy: {str(e)}")
            return {"message": "Erro ao atualizar medicamento no banco de dados"}, 500
        except Exception as e:
            db.session.rollback()
            print(f"Erro inesperado: {str(e)}")
            return {"message": "Erro interno do servidor"}, 500

    @jwt_required()
    def delete(self, id):
        try:
            medicamento = Medicamentos.query.get(id)
            if not medicamento:
                print("Medicamento não encontrado")
                return {"message": "Medicamento não encontrado"}, 404

            db.session.delete(medicamento)
            db.session.commit()

            return {"message": "Medicamento deletado com sucesso"}, 200
        except IntegrityError as e:
            db.session.rollback()
            print(f"Erro de integridade: {str(e)}")
            return {"message": "Não é possível deletar o medicamento pois está sendo referenciado por outros registros"}, 400
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Erro SQLAlchemy: {str(e)}")
            return {"message": "Erro ao deletar medicamento no banco de dados"}, 500
        except Exception as e:
            db.session.rollback()
            print(f"Erro inesperado: {str(e)}")
            return {"message": "Erro interno do servidor"}, 500