"""Trains a Random Forest to reproduce threshold-based intake labels (a prototype)."""
import json
from pathlib import Path
import joblib, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from modules.nutrition import REF

PATH = Path(__file__).parent / "models" / "random_forest_model.pkl"

def train(n=12000):
    rng = np.random.default_rng(42)
    ref = rng.choice([v for r in REF.values() for v in r[2:]], n)
    ratio = rng.uniform(0, 3, n)
    X = pd.DataFrame({"intake": ratio * ref, "reference": ref, "ratio": ratio})
    y = np.select([ratio < 0.7, ratio <= 1.5], ["Low", "Adequate"], "High")
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    model = RandomForestClassifier(n_estimators=40, max_depth=8, random_state=42).fit(Xtr, ytr)
    pred = model.predict(Xte)
    report = {"labels": list(model.classes_), "report": classification_report(yte, pred, output_dict=True),
              "confusion_matrix": confusion_matrix(yte, pred).tolist()}
    PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, PATH)
    (PATH.parent / "metrics.json").write_text(json.dumps(report))
    print(classification_report(yte, pred), confusion_matrix(yte, pred))
    return model

if __name__ == "__main__":
    train()
