from pathlib import Path
from src.data.generate_flows import main as gen
from src.detect.predict import predict_file
from src.reporting.summarize import summarize
from src.reporting.write_md import write

def main():
    # 1) generate dataset
    gen()

    # 2) train model (run separately to keep run deterministic)
    # python src/models/train.py

    # 3) predict + report
    pred_path = Path("data/processed/predictions.csv")
    predict_file(Path("data/raw/flows.csv"), pred_path)

    report = summarize(pred_path)
    write(report, Path("docs/examples/ddos_report.md"))

if __name__ == "__main__":
    main()
