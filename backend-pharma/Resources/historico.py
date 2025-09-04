from flask_restful import Resource
from flask_jwt_extended import jwt_required
from models.historico import Historico
from models.medicamentos import Medicamentos
from models.usuarios import Usuarios
from models.pacientes import Paciente  

class HistoricoListResource(Resource):
    @jwt_required()
    def get(self):
        historicos = Historico.query.order_by(Historico.data_hora.desc()).all()
        result = []

        for h in historicos:
            paciente = Paciente.query.filter_by(cpf=h.paciente_cpf).first()
            medicamento = Medicamentos.query.filter_by(medicationName=h.medicamento_nome).first()
            gramas = medicamento.grams if medicamento else None
            nome_paciente = paciente.nome if paciente else "Desconhecido"
            usuario = Usuarios.query.get(h.usuario_id)
            nome_usuario = usuario.name if usuario else "Desconhecido"

            result.append({
                "id": h.id,
                "paciente": nome_paciente,
                "medicamento": h.medicamento_nome,
                "quantidade": h.quantidade,
                "gramas": gramas,              
                "data": h.data_hora.isoformat(),
                "codigo": h.lote_numero,
                "dispensadoPor": nome_usuario,
                "numero_registro": h.numero_registro
            })

        return result, 200
