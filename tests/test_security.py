"""Tests de l'authentification par clé API (api/security.py)."""
from api.schemas import EmployePredictionInput

EMPLOYE_VALIDE = EmployePredictionInput.model_config["json_schema_extra"]["example"]


def test_predict_sans_cle_api_renvoie_401(db_session, monkeypatch):
    """Sans header X-API-Key du tout, l'accès doit être refusé."""
    from fastapi.testclient import TestClient
    from api.main import app
    from database.connection import get_db

    monkeypatch.setattr("api.security.API_KEY", "cle-serveur-connue")

    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db

    client_sans_override_auth = TestClient(app)
    payload = {"matricule": "TESTAUTH01", "employe": EMPLOYE_VALIDE}
    response = client_sans_override_auth.post("/predict", json=payload)

    assert response.status_code == 401
    app.dependency_overrides.clear()


def test_predict_avec_cle_api_invalide_renvoie_401(db_session, monkeypatch):
    """Une clé API incorrecte doit être refusée, pas seulement une clé absente."""
    from fastapi.testclient import TestClient
    from api.main import app
    from database.connection import get_db

    monkeypatch.setattr("api.security.API_KEY", "cle-serveur-connue")

    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db

    client_sans_override_auth = TestClient(app)
    payload = {"matricule": "TESTAUTH02", "employe": EMPLOYE_VALIDE}
    response = client_sans_override_auth.post(
        "/predict", json=payload, headers={"X-API-Key": "une-mauvaise-cle"}
    )

    assert response.status_code == 401
    app.dependency_overrides.clear()


def test_health_accessible_sans_authentification(client):
    """Les endpoints de monitoring restent volontairement ouverts, sans clé."""
    response = client.get("/health")
    assert response.status_code == 200


def test_root_accessible_sans_authentification(client):
    """Idem pour la racine."""
    response = client.get("/")
    assert response.status_code == 200

def test_predict_avec_cle_api_valide_renvoie_200(db_session, monkeypatch):
    """Avec une clé API valide fournie dans le header, la requête doit
    passer normalement (couvre le chemin de succès de verify_api_key)."""
    from fastapi.testclient import TestClient
    from api.main import app
    from database.connection import get_db

    monkeypatch.setattr("api.security.API_KEY", "cle-de-test-valide")

    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db

    client_avec_vraie_cle = TestClient(app)
    payload = {"matricule": "TESTAUTH03", "employe": EMPLOYE_VALIDE}
    response = client_avec_vraie_cle.post(
        "/predict", json=payload, headers={"X-API-Key": "cle-de-test-valide"}
    )

    assert response.status_code == 200
    app.dependency_overrides.clear()

def test_predict_sans_api_key_configuree_renvoie_500(db_session, monkeypatch):
    """Si la variable d'environnement API_KEY n'est pas définie côté serveur
    (erreur de configuration/déploiement), l'API doit le signaler clairement
    plutôt que d'accepter n'importe quelle clé par défaut."""
    from fastapi.testclient import TestClient
    from api.main import app
    from database.connection import get_db

    monkeypatch.setattr("api.security.API_KEY", None)

    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db

    client_sans_config = TestClient(app)
    payload = {"matricule": "TESTAUTH04", "employe": EMPLOYE_VALIDE}
    response = client_sans_config.post(
        "/predict", json=payload, headers={"X-API-Key": "peu-importe"}
    )

    assert response.status_code == 500
    app.dependency_overrides.clear()