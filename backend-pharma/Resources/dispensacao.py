from flask import Blueprint
from flask_jwt_extended import jwt_required
from flask_restful import Resource, reqparse, marshal_with
from models.dispensacao import Dispensacao, dispensacao_fields
from helpers.database import db
from models.historico import Historico
from models.lotes import Lotes 
from datetime import datetime
from flask_jwt_extended import get_jwt_identity
from random import randint

from models.medicamentos import Medicamentos
from models.usuarios import Usuarios


dispensacao_parser = reqparse.RequestParser()
dispensacao_parser.add_argument('paciente_cpf', type=str, required=True, help='CPF do paciente é obrigatório')
dispensacao_parser.add_argument('medicamento_id', type=int, required=True, help='ID do medicamento é obrigatório')
dispensacao_parser.add_argument('lote_id', type=int, required=True, help='ID do lote é obrigatório')
dispensacao_parser.add_argument('quantidade_dispensada', type=int, required=True, help='Quantidade é obrigatória')
dispensacao_parser.add_argument('data_hora', type=str, required=False)  

def parse_datetime(dt_str):
    try:
        if dt_str.endswith("Z"):
            dt_str = dt_str[:-1]  # Remove 'Z'
        try:
            dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S.%f")
        except ValueError:
            dt = datetime.strptime(dt_str, "%Y-%m-%dT%H:%M:%S")
        return dt.replace(second=0, microsecond=0)
    except Exception as e:
        raise ValueError(f"Erro ao converter data: {dt_str} ({e})")


class DispensacaoResource(Resource):
    @jwt_required()
    @marshal_with(dispensacao_fields)
    def get(self, id):
        dispensacao = Dispensacao.query.get_or_404(id)
        return dispensacao

    @jwt_required()
    @marshal_with(dispensacao_fields)
    def put(self, id):
        data = dispensacao_parser.parse_args()
        usuario_id = get_jwt_identity()

        data_hora_str = data.get('data_hora')
        data_hora = parse_datetime(data_hora_str) if data_hora_str else datetime.utcnow()

        dispensacao = Dispensacao.query.get_or_404(id)

        dispensacao.paciente_cpf = data['paciente_cpf']
        dispensacao.usuario_id = usuario_id
        dispensacao.medicamento_id = data['medicamento_id']
        dispensacao.lote_id = data['lote_id']
        dispensacao.quantidade_dispensada = data['quantidade_dispensada']
        dispensacao.data_hora = data_hora

        db.session.commit()
        return dispensacao


    @jwt_required()
    def delete(self, id):
        dispensacao = Dispensacao.query.get_or_404(id)
        db.session.delete(dispensacao)
        db.session.commit()
        return {"mensagem": "Dispensação deletada com sucesso"}, 204


class DispensacaoListResource(Resource):
    @jwt_required()
    @marshal_with(dispensacao_fields)
    def get(self):
        return Dispensacao.query.all()

   

    @jwt_required()
    @marshal_with(dispensacao_fields)
    def post(self):
        data = dispensacao_parser.parse_args()
        usuario_id = get_jwt_identity()

        data_hora_str = data.get('data_hora')
        data_hora = parse_datetime(data_hora_str) if data_hora_str else datetime.utcnow()

        if data['lote_id'] <= 0:
            return {"mensagem": "lote_id inválido."}, 400

        lote = Lotes.query.get(data['lote_id'])
        if not lote:
            return {"mensagem": "Lote não encontrado."}, 400

        if data['quantidade_dispensada'] <= 0:
            return {"mensagem": "Quantidade dispensada deve ser maior que zero."}, 400

        if data['quantidade_dispensada'] > lote.quantidadeRecebida:
            return {"mensagem": "Estoque insuficiente no lote."}, 400

        lote.quantidadeRecebida -= data['quantidade_dispensada']

        nova_dispensacao = Dispensacao(
            paciente_cpf=data['paciente_cpf'],
            usuario_id=usuario_id,
            medicamento_id=data['medicamento_id'],
            lote_id=data['lote_id'],
            quantidade_dispensada=data['quantidade_dispensada'],
            data_hora=data_hora
        )

        db.session.add(nova_dispensacao)
        db.session.flush()  # pega o ID da dispensação se precisar

        medicamento = Medicamentos.query.get(data['medicamento_id'])
        if not medicamento:
            return {"mensagem": "Medicamento não encontrado."}, 400

        usuario = Usuarios.query.get(usuario_id)
        nome_usuario = usuario.name if usuario else "Desconhecido"

        data_formatada = data_hora.strftime("%d/%m/%Y")
        hora_formatada = data_hora.strftime("%H:%M")

        # 🎯 Geração do número de registro aleatório
        numero_registro = randint(100000000, 999999999)

        novo_historico = Historico(
        paciente_cpf=data['paciente_cpf'],
        usuario_id=usuario_id,
        medicamento_nome=medicamento.medicationName,
        lote_numero=lote.numeroLote,
        quantidade=data['quantidade_dispensada'],
        data_hora=data_hora,
        observacao=f"Usuário: {nome_usuario}, Data: {data_formatada}, Hora: {hora_formatada}, Número de registro: {numero_registro}",
        numero_registro=str(numero_registro)  # ✅ agora salvo diretamente
)

        db.session.add(novo_historico)
        db.session.commit()

        return {"numero_registro": numero_registro}, 201

