"""Навчання моделі класифікації витрат (TF-IDF + логістична регресія).

Той самий код, що й у блокноті Google Colab ІТХО_ІЗ2_Пастух.ipynb.
Запуск: python train_model.py  ->  створює файл model.pkl
"""
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

from dataset import data


def build_model():
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
        LogisticRegression(C=20, max_iter=3000),
    )


def train():
    texts = [t for ts in data.values() for t in ts]
    labels = [c for c, ts in data.items() for _ in ts]
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, stratify=labels, random_state=42)
    model = build_model().fit(X_train, y_train)
    acc = accuracy_score(y_test, model.predict(X_test))
    model = build_model().fit(texts, labels)  # фінальна модель на всіх даних
    return model, acc


if __name__ == "__main__":
    model, acc = train()
    joblib.dump(model, "model.pkl")
    print(f"Точність на тестовій вибірці: {acc:.3f}. Модель збережено у model.pkl")
