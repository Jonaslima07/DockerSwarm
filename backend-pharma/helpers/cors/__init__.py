from flask_cors import CORS

def init_app(app):
    CORS(app, resources={r"/*": {"origins": ["http://localhost", "http://localhost:80"]}})



# from flask_cors import CORS

# cors = CORS(resources={r"/*": {"origins": "*"}})