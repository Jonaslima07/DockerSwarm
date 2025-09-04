import os
from dotenv import load_dotenv
from flask import Flask
from flask_restful import Api
from helpers.database import db
from flask_migrate import Migrate
from helpers import cors
from flask_jwt_extended import JWTManager
from helpers.firebase import firebase_conf  
from helpers.logging import logging
from flask_mail import Mail  


from Resources.pacientes import  PacienteResource, PacienteListResource
from Resources.medicamentos import MedicamentoResource, MedicamentoListResource
from Resources.lotes import LotesExistemResource, LotesResource, LotesListResource
from Resources.dispensacao import DispensacaoResource, DispensacaoListResource
from Resources.historico import HistoricoListResource
from Resources.usuarios import CompletarCadastroResource, UsuarioResource, UsuarioListResource, UsuarioLogadoResource, VerificarCadastroResource, VerificarEmailConfirmadoResource, RegistroPublicoResource
from Resources.login import login_bp
from Resources.auth_google import auth_bp
from Resources.auth_firebase import auth_firebase_bp

load_dotenv()

app = Flask(__name__)


app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['JWT_SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv("DATABASE_URL")

app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True').lower() == 'true'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER')

jwt = JWTManager(app)
db.init_app(app)
migrate = Migrate(app, db)


mail = Mail(app)

api = Api(app)

api.add_resource(PacienteListResource, '/pacientes')
api.add_resource(PacienteResource, '/pacientes/<int:id>')
api.add_resource(MedicamentoListResource, '/medicamentos')
api.add_resource(MedicamentoResource, '/medicamentos/<int:id>')
api.add_resource(LotesListResource, '/lotes')
api.add_resource(LotesResource, '/lotes/<int:id>')
api.add_resource(LotesExistemResource, '/lotes/existem')
api.add_resource(HistoricoListResource, '/historico')
api.add_resource(DispensacaoListResource, '/dispensacao')
api.add_resource(DispensacaoResource, '/dispensacao/<int:id>')
api.add_resource(UsuarioListResource, '/usuarios')
api.add_resource(UsuarioResource, '/usuarios/<int:id>')
api.add_resource(CompletarCadastroResource, '/usuarios/completar-cadastro')
api.add_resource(UsuarioLogadoResource, '/usuarios/logado')
api.add_resource(VerificarCadastroResource, '/usuarios/verificar-cadastro')
api.add_resource(VerificarEmailConfirmadoResource, '/usuarios/verificar-email-confirmado')
api.add_resource(RegistroPublicoResource, '/usuarios/registro')

app.register_blueprint(login_bp, url_prefix="/auth")
app.register_blueprint(auth_bp)
app.register_blueprint(auth_firebase_bp)

cors.init_app(app)


mail_instance = mail

if __name__ == '__main__':
    app.run(debug=True)