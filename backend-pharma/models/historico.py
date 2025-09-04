from helpers.database import db
from flask_restful import fields
from datetime import datetime

historico_fields = {
    'id': fields.Integer,
    'paciente_cpf': fields.String,
    'usuario_id': fields.Integer,
    'medicamento_nome': fields.String,
    'lote_numero': fields.String,
    'quantidade': fields.Integer,
    'data_hora': fields.String,
    'observacao': fields.String,
    'numero_registro': fields.String  # ✅ novo campo
}


class Historico(db.Model):
    __tablename__ = 'historico'

    id = db.Column(db.Integer, primary_key=True)
    paciente_cpf = db.Column(db.String(14), nullable=False)
    usuario_id = db.Column(db.Integer, nullable=False)
    medicamento_nome = db.Column(db.String(150), nullable=False)
    lote_numero = db.Column(db.String(50), nullable=False)
    quantidade = db.Column(db.Integer, nullable=False)
    data_hora = db.Column(db.DateTime, default=datetime.utcnow)
    observacao = db.Column(db.String(255))
    numero_registro = db.Column(db.String(20))  # ✅ novo campo


    def __repr__(self):
        return f"<Historico {self.medicamento_nome} - {self.quantidade}>"
