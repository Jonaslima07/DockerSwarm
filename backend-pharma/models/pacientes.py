# modelos/paciente.py
from helpers.database import db
from flask_restful import fields

paciente_fields = {
        'id': fields.Integer,
        'nome': fields.String,
        'cartao_sus': fields.String,
        'rg': fields.String,
        'cpf': fields.String,
        'telefone': fields.String,
        'rua': fields.String,
        'numero': fields.String,
        'bairro': fields.String
    }

class Paciente(db.Model):
    __tablename__ = 'pacientes'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    cartao_sus = db.Column(db.String(15), unique=True, nullable=False)
    rg = db.Column(db.String(10), nullable=False)
    cpf = db.Column(db.String(11), unique=True, nullable=False)
    telefone = db.Column(db.String(11))
    rua = db.Column(db.String(100), nullable=False)
    numero = db.Column(db.String(10), nullable=False)
    bairro = db.Column(db.String(50), nullable=False)
    
    dispensacoes = db.relationship('Dispensacao', back_populates='paciente')
