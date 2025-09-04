import firebase_admin
from firebase_admin import credentials

if not firebase_admin._apps:
    cred = credentials.Certificate("helpers/firebase/pharmasys-28487-firebase-adminsdk-fbsvc-e82b0b5883.json")
    firebase_admin.initialize_app(cred)
