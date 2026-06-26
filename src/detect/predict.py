from pathlib import Path
import pandas as pd
import joblib
import numpy as np

from src.features.build_features import add_features, FEATURE_COLS

MODEL = Path("src/models/ddos_rf.joblib")
ENC = Path("src/models/label_encoder.joblib")

def predict_file(in_csv: Path, out_csv: Path):
    df = pd.read_csv(in_csv)
    df_feat = add_features(df)

    clf = joblib.load(MODEL)
    le = joblib.load(ENC)

    X = df_feat[FEATURE_COLS]
    proba = clf.predict_proba(X)
    pred_idx = np.argmax(proba, axis=1)
    pred_label = le.inverse_transform(pred_idx)
    confidence = np.max(proba, axis=1)

    out = df.copy()
    out["predicted_label"] = pred_label
    out["confidence"] = confidence.round(3)

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_csv, index=False)

    return out
