
# 🩺 DiabèteApp – Système de détection du diabète avec FastAPI

Une application web médicale qui permet aux **médecins** de gérer les patients et d’effectuer des prédictions de diabète à partir de données cliniques.  
Développée avec **FastAPI**, **PostgreSQL** et une interface utilisateur stylisée avec **Bootstrap**.

---

##  Fonctionnalités principales

- Authentification sécurisée (médecin et patient)
- Tableau de bord médecin (ajout / suppression de patients)
- Prédiction automatique du diabète
- Interface utilisateur responsive avec Bootstrap
- Stockage des utilisateurs et patients en base PostgreSQL
- Sécurité minimale intégrée (mots de passe hashés, cookies sécurisés)

---

## Technologies utilisées

| Backend        | Frontend           | Machine Learning | Base de données |
|----------------|--------------------|------------------|-----------------|
| FastAPI        |HTML, CSS, Bootstrap| Scikit-learn     | PostgreSQL      |
| SQLAlchemy ORM | Jinja2 Templates   |                  | psycopg2        |



## Structure du projet



diabete_app/
│
├── main.py                     # Point d’entrée FastAPI
├── models.py                   # Modèles SQLAlchemy
├── schemas.py                  # Schémas Pydantic (si utilisés)
├── database.py                 # Connexion PostgreSQL
├── templates/                  # HTML avec Jinja2
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── add_patient.html
│   └── predict.html
├── static/                     # CSS, images
│   ├── css/
│   └── images/
├── ml/
│   ├── model.pkl               # Modèle ML entraîné
│   └── preprocessing.py        # Prétraitement
└── README.md


##  Sécurité

* Mots de passe hashés avec `passlib`
* Protection des routes par rôle (médecin vs patient)
* Vérification de l’entrée utilisateur
* Messages clairs en cas d'erreur



## Contributeur

* NAOUI Ikram – Développeuse AI

