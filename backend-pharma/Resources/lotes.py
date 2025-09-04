from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from flask_restful import Resource, reqparse, marshal_with, abort
from models.lotes import Lotes, lote_fields
from helpers.database import db
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from sqlalchemy import func

lote_parser = reqparse.RequestParser()
lote_parser.add_argument('numeroLote', type=str, required=True, location='json')
lote_parser.add_argument('loteCompraMedicamento', type=str, required=True, location='json')
lote_parser.add_argument('nomeMedicamento', type=str, required=True, location='json')
lote_parser.add_argument('dataFabricacao', type=str, required=True, location='json')
lote_parser.add_argument('dataValidade', type=str, required=True, location='json')
lote_parser.add_argument('quantidadeRecebida', type=int, required=True, location='json')
lote_parser.add_argument('fornecedor', type=str, required=True, location='json')
lote_parser.add_argument('gramas', type=float, required=True, location='json')
lote_parser.add_argument('responsavelRecebimento', type=str, required=True, location='json')
lote_parser.add_argument('dataRecebimento', type=str, required=True, location='json')
lote_parser.add_argument('unidadeMedida', type=str, required=False, location='json')


def parse_date(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        abort(400, message=f"Data inválida: {date_str}. Formato esperado: YYYY-MM-DD")

class LotesListResource(Resource):
    @jwt_required()
    @marshal_with(lote_fields)
    def get(self):
        try:
            numeroLote = request.args.get('numeroLote')
            
            if numeroLote:
                # Busca por número de lote (case insensitive)
                lotes = Lotes.query.filter(
                    func.lower(Lotes.numeroLote) == func.lower(numeroLote))
                return lotes.all()
            
            # Se não houver parâmetro, retorna todos os lotes
            current_user = get_jwt_identity()
            lotes = Lotes.query.all()
            return lotes
        except SQLAlchemyError:
            abort(500, message="Erro ao acessar lotes")
        except Exception:
            abort(500, message="Erro interno no servidor")

    @jwt_required()
    @marshal_with(lote_fields)
    def post(self):
        try:
            data = lote_parser.parse_args()
            
            # Verificação adicional para unidadeMedida
            if not data['unidadeMedida']:
                return {"message": "Unidade de medida é obrigatória"}, 400

            novo_lote = Lotes(
                numeroLote=data['numeroLote'],
                loteCompraMedicamento=data['loteCompraMedicamento'],
                nomeMedicamento=data['nomeMedicamento'],
                dataFabricacao=parse_date(data['dataFabricacao']),
                dataValidade=parse_date(data['dataValidade']),
                quantidadeRecebida=data['quantidadeRecebida'],
                fornecedor=data['fornecedor'],
                gramas=data['gramas'],
                responsavelRecebimento=data['responsavelRecebimento'],
                dataRecebimento=parse_date(data['dataRecebimento']),
                unidadeMedida=data['unidadeMedida']
            )

            db.session.add(novo_lote)
            db.session.commit()

            return novo_lote, 201
        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Erro SQLAlchemy: {e}")
            return {"message": "Erro ao salvar lote no banco de dados"}, 500

class LotesResource(Resource):
    @jwt_required()
    @marshal_with(lote_fields)
    def get(self, id):
        try:
            lote = Lotes.query.get(id)
            if not lote:
                abort(404, message="Lote não encontrado")
            return lote
        except SQLAlchemyError:
            abort(500, message="Erro ao buscar lote")
        except Exception:
            abort(500, message="Erro interno do servidor")

    @jwt_required()
    @marshal_with(lote_fields)
    def put(self, id):
        try:
            data = request.get_json()
            print("JSON recebido no PUT /lotes/<id>:", data)

            if not data:
                abort(400, message="JSON inválido ou ausente")

            # Verifica campos obrigatórios
            campos_obrigatorios = [
                'numeroLote', 'loteCompraMedicamento', 'nomeMedicamento',
                'dataFabricacao', 'dataValidade', 'quantidadeRecebida',
                'fornecedor', 'gramas', 'responsavelRecebimento', 'dataRecebimento'
            ]

            for campo in campos_obrigatorios:
                if campo not in data:
                    print(f"Campo obrigatório ausente: {campo}")
                    abort(400, message=f"Campo obrigatório ausente: {campo}")

            # Verifica existência do lote
            lote = Lotes.query.get(id)
            if not lote:
                abort(404, message="Lote não encontrado")

            # Verifica duplicidades
            if Lotes.query.filter(Lotes.numeroLote == data['numeroLote'], Lotes.id != id).first():
                abort(400, message="Número do lote já cadastrado para outro lote")

            if Lotes.query.filter(Lotes.loteCompraMedicamento == data['loteCompraMedicamento'], Lotes.id != id).first():
                abort(400, message="Lote de compra já cadastrado para outro lote")

            # Atualiza os campos
            lote.numeroLote = data['numeroLote']
            lote.loteCompraMedicamento = data['loteCompraMedicamento']
            lote.nomeMedicamento = data['nomeMedicamento']
            lote.dataFabricacao = parse_date(data['dataFabricacao'])
            lote.dataValidade = parse_date(data['dataValidade'])
            lote.quantidadeRecebida = data['quantidadeRecebida']
            lote.fornecedor = data['fornecedor']
            lote.gramas = data['gramas']
            lote.responsavelRecebimento = data['responsavelRecebimento']
            lote.dataRecebimento = parse_date(data['dataRecebimento'])
            
            if 'unidadeMedida' in data and data['unidadeMedida']:
                lote.unidadeMedida = data['unidadeMedida']

            db.session.commit()
            return lote

        except SQLAlchemyError as e:
            db.session.rollback()
            print(f"Erro no banco de dados: {e}")
            abort(500, message=f"Erro ao atualizar lote: {str(e)}")

        except Exception as e:
            db.session.rollback()
            print(f"Erro inesperado: {e}")
            abort(500, message=f"Erro interno do servidor: {str(e)}")

    @jwt_required()
    def delete(self, id):
        try:
            lote = Lotes.query.get(id)
            if not lote:
                abort(404, message="Lote não encontrado")
            db.session.delete(lote)
            db.session.commit()
            return {"mensagem": "Lote deletado com sucesso"}, 204
        except SQLAlchemyError:
            db.session.rollback()
            abort(500, message="Erro ao deletar lote")
        except Exception:
            db.session.rollback()
            abort(500, message="Erro interno do servidor")

class LotesExistemResource(Resource):
    @jwt_required()
    def get(self):
        try:
            lotes_count = Lotes.query.count()
            return {"existemLotes": lotes_count > 0}, 200
        except Exception as e:
            print(f"Erro ao verificar lotes: {str(e)}")
            return {"message": "Erro ao verificar lotes"}, 500