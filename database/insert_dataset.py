"""Script d'insertion du dataset historique complet dans la table employes.
À lancer une fois : uv run python -m database.insert_dataset"""
import pandas as pd

from database.connection import SessionLocal
from database.models_db import Employe

CSV_PATH = "data/processed/dataset_complet_historique.csv"

# Colonnes stockées en Integer côté SQLAlchemy (models_db.py) : le CSV les
# exporte en float (ex: 41.0) à cause de valeurs manquantes gérées par pandas
# en amont dans le notebook — on les reconvertit explicitement en int ici,
# pour correspondre exactement au type de colonne attendu en base.
COLONNES_INT = [
    "niveau_education", "age", "nb_formations_suivies",
    "satisfaction_employee_environnement", "satisfaction_employee_nature_travail",
    "satisfaction_employee_equipe", "satisfaction_employee_equilibre_pro_perso",
    "note_evaluation_actuelle", "heure_supplementaires", "contrainte_mobilite",
]


def main():
    df = pd.read_csv(CSV_PATH)
    for col in COLONNES_INT:
        df[col] = df[col].round().astype(int)

    db = SessionLocal()
    inserted, skipped = 0, 0
    try:
        for _, row in df.iterrows():
            # Idempotence : si le script est relancé, on ne duplique pas
            # les employés déjà insérés (recherche par matricule, unique).
            existe = db.query(Employe).filter_by(matricule=row["matricule"]).first()
            if existe:
                skipped += 1
                continue
            employe = Employe(**row.to_dict())
            db.add(employe)
            inserted += 1

        db.commit()
        print(f"{inserted} employés insérés, {skipped} déjà présents (ignorés).")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()