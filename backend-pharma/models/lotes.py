# modelos/lotes.py
from helpers.database import db
from flask_restful import fields
from datetime import date

lote_fields = {
    'id': fields.Integer,
    'numeroLote': fields.String,
    'loteCompraMedicamento': fields.String,
    'nomeMedicamento': fields.String,
    'dataFabricacao': fields.String,
    'dataValidade': fields.String,
    'quantidadeRecebida': fields.Integer,
    'fornecedor': fields.String,
    'gramas': fields.Float,
    'responsavelRecebimento': fields.String,
    'dataRecebimento': fields.String,
    'unidadeMedida': fields.String,
}

class Lotes(db.Model):
    __tablename__ = "lotes"

    id = db.Column(db.Integer, primary_key=True)
    numeroLote = db.Column(db.String(50), unique=True, nullable=False)
    loteCompraMedicamento = db.Column(db.String(50), unique=True, nullable=False)
    nomeMedicamento = db.Column(db.String(150), nullable=False)
    dataFabricacao = db.Column(db.Date, nullable=False)
    dataValidade = db.Column(db.Date, nullable=False)
    quantidadeRecebida = db.Column(db.Integer, nullable=False)
    fornecedor = db.Column(db.String(150), nullable=False)
    gramas = db.Column(db.Float, nullable=False)
    responsavelRecebimento = db.Column(db.String(150), nullable=False)
    dataRecebimento = db.Column(db.Date, nullable=False)
    unidadeMedida = db.Column(db.String(50), nullable=False)

    medicamentos = db.relationship('Medicamentos', backref='lote', lazy=True)
    dispensacoes = db.relationship('Dispensacao', back_populates='lote') 


    def __repr__(self):
        return f"<Lote {self.numeroLote} - {self.nomeMedicamento}>"
