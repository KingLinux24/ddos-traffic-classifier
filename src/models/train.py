from pathlib import Path
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
from sklearn.ensemble import RandomForestClassifier

from src.features.build_features import add_features, FEATURE_COLS

DATA = Path("data/raw/flows.csv")
OUT_DIR = Path("src/models")
OUT_DIR.mkdir(parents=True, exist_ok=True)

def main():
    df = pd.read_csv(DATA)
    df = add_features(df)

    X = df[FEATURE_COLS]
    y = df["label"].astype(str)

    le = LabelEncoder()
    y_enc = le.fit_transform(y)

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y_enc, test_size=0.2, random_state=42, stratify=y_enc
    )

    clf = RandomForestClassifier(
        n_estimators=400,
        max_depth=None,
        n_jobs=-1,
        random_state=42
    )
    clf.fit(X_tr, y_tr)

    preds = clf.predict(X_te)
    print(classification_report(y_te, preds, target_names=le.classes_))

    joblib.dump(clf, OUT_DIR / "ddos_rf.joblib")
    joblib.dump(le, OUT_DIR / "label_encoder.joblib")

if __name__ == "__main__":
    main()
