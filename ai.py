"""Модуль ШІ: визначення категорії витрати за її описом."""
import os

import joblib

MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")

if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
else:  # якщо файлу моделі немає, навчаємо її під час запуску
    from train_model import train
    model, _ = train()


def classify(text):
    """Повертає (категорія, впевненість у відсотках) для опису витрати."""
    proba = model.predict_proba([text])[0]
    i = proba.argmax()
    return str(model.classes_[i]), round(float(proba[i]) * 100, 1)
