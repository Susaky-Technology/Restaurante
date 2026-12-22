from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta, timezone
import jwt
import firebase_admin
from firebase_admin import credentials, firestore

# 1. Conexión a Firebase
cred = credentials.Certificate("firebase_key.json")
firebase_admin.initialize_app(cred)
db = firestore.client()
coleccion = db.collection("restaurantes")

app = FastAPI(title="Microservicio de Restaurantes")

# 2. Configuración JWT compartida
JWT_SECRET = "UQcRkQSnJT2FZPjlnZRJ_vbsY0EYnCovp71qsmaL5GCrAg9EJFscNRa-zUCnm4EC"
ALGORITHM = "HS256"
security = HTTPBearer()

def verificar_jwt(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirado")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token inválido")

# 3. Modelos
class Restaurante(BaseModel):
    nombre: str
    direccion: str
    categoria: str
    horario: str
    abierto: bool = True
    calificacion_promedio: float = 0.0
    dueno_id: Optional[str] = None

class LoginPrueba(BaseModel):
    usuario: str = "admin"
    password: str = "1234"

# Endpoint temporal para generar un token JWT de prueba
@app.post("/api/login-prueba")
def login_prueba(datos: LoginPrueba):
    if datos.usuario == "admin" and datos.password == "1234":
        payload = {
            "sub": datos.usuario,
            "rol": "admin",
            "exp": datetime.now(timezone.utc) + timedelta(hours=24)
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm=ALGORITHM)
        return {"access_token": token, "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="Credenciales incorrectas")

# 4. Endpoints de Restaurantes (/api/restaurantes)
@app.get("/api/restaurantes")
def listar_restaurantes():
    docs = coleccion.stream()
    resultado = []
    for doc in docs:
        data = doc.to_dict()
        data["id"] = doc.id
        resultado.append(data)
    return resultado

# Exige JWT como pidió Catálogo
@app.get("/api/restaurantes/{restaurante_id}")
def obtener_restaurante(restaurante_id: str, usuario=Depends(verificar_jwt)):
    doc = coleccion.document(restaurante_id).get()
    if not doc.exists:
        raise HTTPException(status_code=404, detail="Restaurante no encontrado")
    data = doc.to_dict()
    data["id"] = doc.id
    return data

@app.post("/api/restaurantes")
def crear_restaurante(restaurante: Restaurante):
    nuevo_doc = coleccion.document()
    nuevo_doc.set(restaurante.model_dump())
    return {"mensaje": "Restaurante creado", "id": nuevo_doc.id, "datos": restaurante}

@app.put("/api/restaurantes/{restaurante_id}")
def actualizar_restaurante(restaurante_id: str, restaurante: Restaurante):
    doc_ref = coleccion.document(restaurante_id)
    if not doc_ref.get().exists:
        raise HTTPException(status_code=404, detail="Restaurante no encontrado")
    doc_ref.update(restaurante.model_dump())
    return {"mensaje": "Restaurante actualizado", "id": restaurante_id}

@app.delete("/api/restaurantes/{restaurante_id}")
def eliminar_restaurante(restaurante_id: str):
    doc_ref = coleccion.document(restaurante_id)
    if not doc_ref.get().exists:
        raise HTTPException(status_code=404, detail="Restaurante no encontrado")
    doc_ref.delete()
    return {"mensaje": "Restaurante eliminado", "id": restaurante_id}