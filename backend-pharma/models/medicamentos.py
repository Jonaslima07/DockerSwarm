# modelos/medicamentos.py
from helpers.database import db
from flask_restful import fields

medicamentos_fields = {
    'id': fields.Integer,
    'number': fields.String,
    'lotNumber': fields.String,
    'expirationDate': fields.String,
    'manufacturer': fields.String,
    'quantity': fields.Integer,
    'medicationName': fields.String,
    'medicationImage': fields.String,
    'manufacturingDate': fields.String,
    'grams': fields.Float,
    'lote_id': fields.Integer,
}

class Medicamentos(db.Model):
    __tablename__ = 'medicamentos'

    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(50), nullable=False)              
    lotNumber = db.Column(db.String(50), nullable=False)           
    medicationName = db.Column(db.String(100), nullable=False)     
    medicationImage = db.Column(db.Text, nullable=True)     
    manufacturingDate = db.Column(db.Date, nullable=False)         
    expirationDate = db.Column(db.Date, nullable=False)           
    quantity = db.Column(db.Integer, nullable=False)               
    manufacturer = db.Column(db.String(100), nullable=False)       
    grams = db.Column(db.Float, nullable=False, default=0.0)        
    
    lote_id = db.Column(db.Integer, db.ForeignKey('lotes.id'), nullable=False)
    dispensacoes = db.relationship('Dispensacao', back_populates='medicamento')
