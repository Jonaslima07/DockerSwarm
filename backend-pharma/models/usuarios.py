# modelos/usuarios.py
from helpers.database import db
from flask_restful import fields
from datetime import datetime

usuarios_fields = {
    'id': fields.Integer,
    'name': fields.String,
    'email': fields.String,
    'phone': fields.String,
    'birthDate': fields.String,
    'role': fields.String,
    'emailConfirmed': fields.Boolean,
    'createdAt': fields.String,
    'endereco': fields.String,        
    'crf': fields.String,               
    'cadastro_completo': fields.Boolean 
}

class Usuarios(db.Model):
    __tablename__ = 'usuarios'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)  
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    password = db.Column(db.String(200), nullable=True)
    birthDate = db.Column(db.Date, nullable=True)
    role = db.Column(db.String(20), nullable=False, default='')  
    emailConfirmed = db.Column(db.Boolean, nullable=False, default=False)
    createdAt = db.Column(db.DateTime, default=datetime.utcnow)
    crf = db.Column(db.String(50), nullable=True)
    cadastro_completo = db.Column(db.Boolean, default=False)

    dispensacoes = db.relationship('Dispensacao', back_populates='usuario')
