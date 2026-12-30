import os
import joblib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "skillgap_model.pkl")

_model = None


def get_model():

    global _model

    if _model is None:

        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                "Model not found. Run train_model.py first."
            )

        _model = joblib.load(MODEL_PATH)

    return _model


def predict_skill_gap(text):

    model = get_model()

    prediction = model.predict([text])[0]

    probabilities = model.predict_proba([text])[0]

    confidence = round(float(max(probabilities)) * 100, 2)

    return {
        "skill_gap": prediction,
        "confidence": confidence
    }