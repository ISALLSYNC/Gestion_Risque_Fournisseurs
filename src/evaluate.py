"""Évaluation du modèle sauvegardé sur le jeu de test."""
import joblib
from sklearn.metrics import classification_report, confusion_matrix

from src import config
from src.preprocessing import load_data, split_data


def main():
    df = load_data()
    _, X_test, _, y_test = split_data(df)

    model = joblib.load(config.MODEL_FILE)
    y_pred = model.predict(X_test)

    print(classification_report(y_test, y_pred))
    print("Matrice de confusion :")
    print(confusion_matrix(y_test, y_pred))


if __name__ == "__main__":
    main()
