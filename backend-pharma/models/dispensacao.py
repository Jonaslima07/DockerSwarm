# modelos/dispensacao.py
from helpers.database import db
from flask_restful import fields
from datetime import datetime
from sqlalchemy import DateTime
from datetime import datetime


dispensacao_fields = {
    'id': fields.Integer,
    'paciente_cpf': fields.String,
    'usuario_id': fields.Integer,
    'medicamento_id': fields.Integer,
    'lote_id': fields.Integer,
    'quantidade_dispensada': fields.Integer,
    'data_hora': fields.String(attribute='hora_formatada')
}

class Dispensacao(db.Model):
    __tablename__ = 'dispensacoes'

    id = db.Column(db.Integer, primary_key=True)
    paciente_cpf = db.Column(db.String(14), db.ForeignKey('pacientes.cpf'), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    medicamento_id = db.Column(db.Integer, db.ForeignKey('medicamentos.id'), nullable=False)
    quantidade_dispensada = db.Column(db.Integer, nullable=False)
    data_hora = db.Column(DateTime, default=datetime.utcnow)

    paciente = db.relationship('Paciente', back_populates='dispensacoes')
    usuario = db.relationship('Usuarios', back_populates='dispensacoes')
    medicamento = db.relationship('Medicamentos', back_populates='dispensacoes')
    lote = db.relationship('Lotes', back_populates='dispensacoes')
    lote_id = db.Column(db.Integer, db.ForeignKey('lotes.id'))

    @property
    def hora_formatada(self):
        if self.data_hora:
            return self.data_hora.strftime("%H:%M")
        return None