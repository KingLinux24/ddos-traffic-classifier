import numpy as np
import pandas as pd

def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["duration_seconds"] = df["duration_seconds"].clip(lower=0.001)
    df["pps"] = df["packets"] / df["duration_seconds"]
    df["bps"] = df["bytes"] / df["duration_seconds"]
    df["bpp"] = df["bytes"] / df["packets"].clip(lower=1)

    df["is_tcp"] = (df["protocol"].str.lower() == "tcp").astype(int)
    df["is_udp"] = (df["protocol"].str.lower() == "udp").astype(int)

    flags = df["tcp_flags"].fillna("").astype(str)
    df["is_syn_only"] = ((flags == "S") & (df["is_tcp"] == 1)).astype(int)

    df["dst_port_well_known"] = (df["dst_port"] <= 1024).astype(int)
    df["dst_port_is_http"] = df["dst_port"].isin([80, 443]).astype(int)
    df["dst_port_is_dns"] = (df["dst_port"] == 53).astype(int)

    df["log_bytes"] = np.log1p(df["bytes"])
    df["log_packets"] = np.log1p(df["packets"])
    df["log_bps"] = np.log1p(df["bps"])
    df["log_pps"] = np.log1p(df["pps"])
    df["log_bpp"] = np.log1p(df["bpp"])

    return df

FEATURE_COLS = [
    "log_bytes", "log_packets", "log_bps", "log_pps", "log_bpp",
    "is_tcp", "is_udp", "is_syn_only",
    "dst_port_well_known", "dst_port_is_http", "dst_port_is_dns",
    "duration_seconds"
]
