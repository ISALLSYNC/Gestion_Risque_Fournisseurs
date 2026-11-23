"""Entraînement : baseline + modèle candidat, sauvegarde du meilleur."""
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import Pipeline

from src import config
from src.preprocessing import build_preprocessor, load_data, split_data


def build_models(X):
    return {
        "baseline_logreg": LogisticRegression(max_iter=1000),
        "random_forest": RandomForestClassifier(n_estimators=200, random_state=config.RANDOM_STATE),
    }


def main():
    df = load_data()
    X_train, X_test, y_train, y_test = split_data(df)

    best_name, best_score, best_pipe = None, -1.0, None
    for name, model in build_models(X_train).items():
        pipe = Pipeline([("prep", build_preprocessor(X_train)), ("model", model)])
        score = cross_val_score(pipe, X_train, y_train, cv=5, scoring="f1_weighted").mean()
        print(f"{name}: F1 (CV) = {score:.4f}")
        if score > best_score:
            best_name, best_score, best_pipe = name, score, pipe

    best_pipe.fit(X_train, y_train)
    config.MODELS_DIR.mkdir(exist_ok=True)
    joblib.dump(best_pipe, config.MODEL_FILE)
    print(f"Meilleur modèle : {best_name} -> {config.MODEL_FILE}")


if __name__ == "__main__":
    main()
