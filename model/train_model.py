
import os
import joblib
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATASET_PATH = os.path.join(
    BASE_DIR, "dataset", "skill_gap_dataset.csv"
)

MODEL_DIR = os.path.join(BASE_DIR, "model")
MODEL_PATH = os.path.join(MODEL_DIR, "skillgap_model.pkl")


def train_model():
    data = pd.read_csv(DATASET_PATH)

    data = data.dropna(subset=["sentence", "label"])
    data["sentence"] = data["sentence"].astype(str)
    data["label"] = data["label"].astype(str)

    X = data["sentence"]
    y = data["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True
        )),
        ("classifier", LogisticRegression(
            max_iter=1000,
            class_weight="balanced"
        ))
    ])

    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)

    print("\nMODEL TRAINING COMPLETED")
    print("------------------------")
    print(classification_report(y_test, predictions))

    joblib.dump(pipeline, MODEL_PATH)

    print("Model saved at:", MODEL_PATH)


if __name__ == "__main__":
    train_model()
