from pathlib import Path
import pandas as pd

def summarize(pred_csv: Path) -> dict:
    df = pd.read_csv(pred_csv)

    # basic aggregation
    grp = df.groupby(["dst_ip", "predicted_label"]).agg(
        flow_count=("predicted_label", "count"),
        avg_confidence=("confidence", "mean"),
        total_bytes=("bytes", "sum"),
        total_packets=("packets", "sum")
    ).reset_index()

    # approximate intensity
    df["duration_seconds"] = df["duration_seconds"].clip(lower=0.001)
    df["pps"] = df["packets"] / df["duration_seconds"]
    df["bps"] = df["bytes"] / df["duration_seconds"]

    intensity = df.groupby(["dst_ip", "predicted_label"]).agg(
        pps_p95=("pps", lambda x: float(x.quantile(0.95))),
        bps_p95=("bps", lambda x: float(x.quantile(0.95))),
    ).reset_index()

    merged = grp.merge(intensity, on=["dst_ip", "predicted_label"], how="left")
    merged = merged.sort_values(["flow_count", "avg_confidence"], ascending=[False, False])

    recommendations = [
        "Confirm whether impacted destination IPs are internet-facing services.",
        "Enable rate limiting and WAF rules for HTTP/HTTPS floods where applicable.",
        "Apply upstream filtering or managed DDoS protection for volumetric attacks.",
        "Validate DNS configuration and disable open resolvers; restrict recursion.",
        "Establish runbooks for blocking, scrubbing, and post-event forensics."
    ]

    return {
        "top_groups": merged.head(15).to_dict(orient="records"),
        "recommendations": recommendations
    }
