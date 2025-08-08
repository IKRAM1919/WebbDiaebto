from fastapi import FastAPI, Request, Form, status, Depends, Cookie
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.status import HTTP_302_FOUND
from datetime import datetime
from sqlalchemy.orm import Session
from database import get_db
from models import Patient, Prediction, Medecin
from passlib.context import CryptContext
import joblib
import numpy as np
from fastapi_login import LoginManager



app = FastAPI()

# Configuration des templates et du dossier static
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialisation du hachage des mots de passe
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Chargement du modèle
try:
    model = joblib.load("meilleur_modele.pkl")
except FileNotFoundError:
    model = None
    print("ATTENTION : Le fichier du modèle 'meilleur_modele.pkl' n'a pas été trouvé.")

# ======================
# ROUTES HTML DE L'APP
# ======================

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request})

#------------------------------------------------------ LOGIN --------------------------------------------------------------------------------------

@app.get("/login", response_class=HTMLResponse, name="login")
def login_get(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
def login_post(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Vérifier si l'utilisateur est médecin
    user = db.query(Medecin).filter(Medecin.email == email).first()
    if user and pwd_context.verify(password, user.password):
        response = RedirectResponse(url="/dashboard", status_code=HTTP_302_FOUND)
        response.set_cookie("role", "medecin")
        response.set_cookie("doctor_id", str(user.id))
        return response

    # Vérifier si c'est un patient
    user = db.query(Patient).filter(Patient.email == email).first()
    if user and pwd_context.verify(password, user.password):
        response = RedirectResponse(url="/predict", status_code=HTTP_302_FOUND)
        response.set_cookie("role", "patient")
        response.set_cookie("patient_id", str(user.id))
        return response

    # Échec de connexion
    return templates.TemplateResponse("login.html", {
        "request": request,
        "error": "Nom d'utilisateur ou mot de passe incorrect"
    })

#------------------------------------------------------ REGISTER -----------------------------------------------------------------------------------
# ROUTES D'INSCRIPTION
# ======================

@app.get("/login/{role}")
def login_get(request: Request, role: str):
    return templates.TemplateResponse("login.html", {
        "request": request,
        "role": role
    })

# Traite le formulaire d'inscription pour les deux rôles (médecin et patient)
@app.get("/register/{role}", response_class=HTMLResponse)
def register_by_role(request: Request, role: str):
    if role not in ["medecin", "patient"]:
        return RedirectResponse(url="/register", status_code=302)
    return templates.TemplateResponse("register_role.html", {"request": request, "role": role})


@app.post("/register/{role}")
def register_user(
    request: Request,
    role: str,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Vérifie si un utilisateur existe déjà
    existing_user = None
    if role == "medecin":
        existing_user = db.query(Medecin).filter((Medecin.email == email) | (Medecin.username == username)).first()
    elif role == "patient":
        existing_user = db.query(Patient).filter((Patient.email == email) | (Patient.username == username)).first()

    if existing_user:
        return templates.TemplateResponse("register_role.html", {
            "request": request,
            "error": "Cet email ou nom d'utilisateur existe déjà.",
            "role": role
        })

    # Hachage du mot de passe
    hashed_password = pwd_context.hash(password)

    if role == "medecin":
        user = Medecin(username=username, email=email, password=hashed_password)
        db.add(user)
        db.commit()
        db.refresh(user)
        response = RedirectResponse("/dashboard", status_code=HTTP_302_FOUND)
        response.set_cookie("doctor_id", str(user.id))
        response.set_cookie("role", "medecin")
        return response

    elif role == "patient":
        user = Patient(username=username, email=email, password=hashed_password)
        db.add(user)
        db.commit()
        db.refresh(user)
        response = RedirectResponse("/predict", status_code=HTTP_302_FOUND)
        response.set_cookie("patient_id", str(user.id))
        response.set_cookie("role", "patient")
        return response

    return RedirectResponse("/register", status_code=HTTP_302_FOUND)

# --- ( les routes login, dashboard, predict) ---
@app.get("/register", response_class=HTMLResponse)
def register_role_selection(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
def register_post(
    request: Request,
    role: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    # Vérifie si l'utilisateur existe déjà
    existing_medecin = db.query(Medecin).filter((Medecin.email == email) | (Medecin.username == username)).first()
    existing_patient = db.query(Patient).filter((Patient.email == email) | (Patient.username == username)).first()

    if existing_medecin or existing_patient:
        error_msg = "Cet email ou nom d'utilisateur existe déjà."
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": error_msg,
        })
    
    hashed_password = pwd_context.hash(password)

    if role == "medecin":
        user = Medecin(username=username, email=email, password=hashed_password)
        db.add(user)
        db.commit()
        db.refresh(user)
        response = RedirectResponse("/dashboard", status_code=HTTP_302_FOUND)
        response.set_cookie(key="doctor_id", value=str(user.id))
        response.set_cookie(key="role", value="medecin")
        return response

    elif role == "patient":
        user = Patient(username=username, email=email, password=hashed_password)
        db.add(user)
        db.commit()
        db.refresh(user)
        response = RedirectResponse("/predict", status_code=HTTP_302_FOUND)
        response.set_cookie(key="patient_id", value=str(user.id))
        response.set_cookie(key="role", value="patient")
        return response
    
    return RedirectResponse("/register", status_code=HTTP_302_FOUND)

#------------------------------------------------------ AJOUTER PATIENT ------------------------------------------------------------------

@app.get("/add_patient", response_class=HTMLResponse, name='add_patient')
def add_patient_form(
    request: Request,
    role: str = Cookie(None)
):
    if role != "medecin":
        return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)
    return templates.TemplateResponse("add_patient.html", {"request": request})

@app.post("/add_patient")
def submit_patient(
    request: Request,
    name: str = Form(...),
    age: int = Form(...),
    sex: str = Form(...),
    glucose: float = Form(...),
    bmi: float = Form(...),
    bloodpressure: float = Form(...),
    pedigree: float = Form(...),
    doctor_id: str = Cookie(None),
    db: Session = Depends(get_db)
):
    if not doctor_id:
        return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)
        
    new_patient = Patient(
        doctor_id=int(doctor_id),
        username=name,
        email=f"{name.replace(' ', '_').lower()}@fastapi.com", # Email généré automatiquement
        password=pwd_context.hash("patient_password"), # Mot de passe par défaut
        age=age,
        sex=sex,
        glucose=glucose,
        bmi=bmi,
        pedigree=pedigree,
    )
    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)
    return RedirectResponse("/dashboard", status_code=HTTP_302_FOUND)

#------------------------------------------------------ DASHBOARD (Liste des patients) ------------------------------------------------------------------

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    db: Session = Depends(get_db),
    doctor_id: str = Cookie(None)
):
    if not doctor_id:
        return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)
    
    patients = db.query(Patient).filter(Patient.doctor_id == int(doctor_id)).all()

    

    return templates.TemplateResponse("dashboard.html", {"request": request, "patients": patients})

#------------------------------------------------------ SUPPRIMER UN PATIENT ------------------------------------------------------------------

@app.post("/delete/{patient_id}")
def delete_patient(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if patient:
        db.delete(patient)
        db.commit()
    return RedirectResponse(url="/dashboard", status_code=HTTP_302_FOUND)

#------------------------------------------------------ PREDICTION ----------------------------------------------------------------------------

@app.get("/predict", response_class=HTMLResponse, name="predict")
def predict_form(
    request: Request,
    db: Session = Depends(get_db),
    role: str = Cookie(None),
    patient_id: str = Cookie(None)
):
    if role == "patient":
        if not patient_id:
            return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)
        patient = db.query(Patient).filter(Patient.id == int(patient_id)).first()
        if not patient:
            return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)
        return templates.TemplateResponse("predict.html", {"request": request, "patient": patient})
    
    elif role == "medecin":
        return templates.TemplateResponse("predict.html", {"request": request})
        
    return RedirectResponse(url="/login", status_code=HTTP_302_FOUND)

@app.post("/predict")
async def predict_submit(
    request: Request,
    age: float = Form(...),
    bmi: float = Form(...),
    glucose: float = Form(...),
    pedigree: float = Form(...),
    username: str = Form(None),
    sex: str = Form(None),
    db: Session = Depends(get_db),
    role: str = Cookie(None),
    doctor_id: str = Cookie(None),
    patient_id: str = Cookie(None)
):
    if model is None:
        return templates.TemplateResponse("predict.html", {"request": request, "error": "Modèle non chargé"})

    # Préparation des données pour la prédiction
    features = np.array([[glucose, bmi, age, pedigree]])
    prediction = model.predict(features)[0]
    resultat = "Diabétique" if prediction == 1 else "Non diabétique"

    patient = None
    
    if role == "patient" and patient_id:
        patient = db.query(Patient).filter(Patient.id == int(patient_id)).first()
        if patient:
            patient.age = age
            patient.sex = sex
            patient.glucose = glucose
            patient.bmi = bmi
            patient.pedigree = pedigree
            patient.resultat = int(prediction)
            db.commit()
            db.refresh(patient)
            
            # Création de l'entrée dans la table Prediction
            pred = Prediction(
                patient_id=patient.id,
                resultat=int(prediction),
                created_at=datetime.utcnow()
            )
            db.add(pred)
            db.commit()

    elif role == "medecin" and doctor_id:
        # Création d'un nouveau patient par le médecin
        new_patient = Patient(
            doctor_id=int(doctor_id),
            username=username,
            email=f"{username.replace(' ', '_').lower()}@fastapi.com", # Email auto-généré
            password=pwd_context.hash("patient_password"), # Mot de passe par défaut
            age=age,
            sex=sex,
            glucose=glucose,
            bmi=bmi,
            pedigree=pedigree,
            resultat=int(prediction)
        )
        db.add(new_patient)
        db.commit()
        db.refresh(new_patient)

        # Création de l'entrée dans la table Prediction
        pred = Prediction(
            patient_id=new_patient.id,
            resultat=int(prediction),
            created_at=datetime.utcnow()
        )
        db.add(pred)
        db.commit()
        patient = new_patient

    return templates.TemplateResponse("predict.html", {
        "request": request,
        "prediction": resultat,
        "patient": patient
    })

#----------------------------------------- LOGOUT ----------------------------------------------------------------------------

@app.get("/logout", name="logout")
def logout():
    response = RedirectResponse(url="/login", status_code=HTTP_302_FOUND)
    response.delete_cookie("role")
    response.delete_cookie("doctor_id")
    response.delete_cookie("patient_id")
    return response