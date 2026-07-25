"""Fixtures partagées pour l'ensemble de la suite de tests."""
import os

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from api.main import app
from database.connection import Base, get_db
from database.models_db import Employe, Prediction  # noqa: F401

from api.security import verify_api_key

load_dotenv()
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def db_engine():
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def db_session(db_engine):
    """Session isolée par test, robuste même si le code testé appelle lui-même
    commit()/rollback() (ex: api/main.py, ou un test qui provoque une erreur SQL
    volontaire). Utilise un SAVEPOINT imbriqué, relancé automatiquement à chaque
    fois que la session testée clôt sa propre transaction interne."""
    connection = db_engine.connect()
    transaction = connection.begin()
    SessionTest = sessionmaker(bind=connection)
    session = SessionTest()

    nested = connection.begin_nested()

    @event.listens_for(session, "after_transaction_end")
    def restart_savepoint(sess, trans):
        nonlocal nested
        if not nested.is_active:
            nested = connection.begin_nested()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    """Client de test FastAPI, avec get_db ET verify_api_key remplacées :
    - get_db pointe vers la session de test isolée plutôt que la vraie base.
    - verify_api_key est neutralisée, car l'authentification en tant que
      telle est testée séparément (voir test_security.py), pas mélangée
      avec chaque test fonctionnel de l'API."""
    def override_get_db():
        yield db_session

    def override_verify_api_key():
        return "clé-de-test-toujours-valide"

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[verify_api_key] = override_verify_api_key
    yield TestClient(app)
    app.dependency_overrides.clear()