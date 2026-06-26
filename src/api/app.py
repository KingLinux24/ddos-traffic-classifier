from fastapi import FastAPI
from pydantic import BaseModel
from pathlib import Path
import pandas as pd

from src.detect.predict import predict_file
from src.reporting.summarize import summarize

app = FastAPI(title="DDoS Traffic Classifier", version="1.0")

class Req(BaseModel):
    input_csv_path: str

@app.post("/classify")
def classify(req: Req):
    in_path = Path(req.input_csv_path)
    out_path = Path("data/processed/predictions.csv")
    predict_file(in_path, out_path)
    report = summarize(out_path)
    return {"predictions_path": str(out_path), "summary": report}
