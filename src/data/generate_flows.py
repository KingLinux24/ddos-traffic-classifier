import random
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd

OUT = Path("data/raw/flows.csv")
OUT.parent.mkdir(parents=True, exist_ok=True)

NORMAL_SERVICES = [80, 443, 22, 53]
TARGETS = ["203.0.113.10", "203.0.113.11"]   # example public IPs (RFC 5737)
CLIENT_NET = "10.0.1."
ATTACK_NET = "198.51.100."                  # example public IPs (RFC 5737)

def rand_ip(prefix: str) -> str:
    return prefix + str(random.randint(1, 254))

def ts(base: datetime, seconds: int) -> str:
    return (base + timedelta(seconds=seconds)).isoformat() + "Z"

def make_benign(base: datetime, n: int):
    rows = []
    for i in range(n):
        proto = random.choice(["tcp", "udp"])
        dst_port = random.choice(NORMAL_SERVICES)
        rows.append({
            "timestamp": ts(base, i),
            "src_ip": rand_ip(CLIENT_NET),
            "dst_ip": random.choice(TARGETS),
            "src_port": random.randint(1024, 65535),
            "dst_port": dst_port,
            "protocol": proto,
            "packets": random.randint(3, 40),
            "bytes": random.randint(2000, 80000),
            "duration_seconds": round(random.uniform(0.2, 8.0), 3),
            "tcp_flags": random.choice(["A", "PA", "SA", ""]) if proto == "tcp" else "",
            "label": "benign"
        })
    return rows

def make_syn_flood(base: datetime, n: int):
    rows = []
    for i in range(n):
        rows.append({
            "timestamp": ts(base, 10_000 + i),
            "src_ip": rand_ip(ATTACK_NET),
            "dst_ip": random.choice(TARGETS),
            "src_port": random.randint(1024, 65535),
            "dst_port": random.choice([80, 443]),
            "protocol": "tcp",
            "packets": random.randint(1, 3),
            "bytes": random.randint(60, 600),
            "duration_seconds": round(random.uniform(0.01, 0.2), 3),
            "tcp_flags": "S",
            "label": "ddos_syn_flood"
        })
    return rows

def make_udp_flood(base: datetime, n: int):
    rows = []
    for i in range(n):
        rows.append({
            "timestamp": ts(base, 20_000 + i),
            "src_ip": rand_ip(ATTACK_NET),
            "dst_ip": random.choice(TARGETS),
            "src_port": random.randint(1024, 65535),
            "dst_port": random.choice([123, 1900, 53, 500]),
            "protocol": "udp",
            "packets": random.randint(30, 400),
            "bytes": random.randint(20_000, 400_000),
            "duration_seconds": round(random.uniform(0.2, 3.0), 3),
            "tcp_flags": "",
            "label": "ddos_udp_flood"
        })
    return rows

def make_http_flood(base: datetime, n: int):
    rows = []
    for i in range(n):
        rows.append({
            "timestamp": ts(base, 30_000 + i),
            "src_ip": rand_ip(ATTACK_NET),
            "dst_ip": random.choice(TARGETS),
            "src_port": random.randint(1024, 65535),
            "dst_port": random.choice([80, 443]),
            "protocol": "tcp",
            "packets": random.randint(10, 120),
            "bytes": random.randint(50_000, 900_000),
            "duration_seconds": round(random.uniform(0.5, 10.0), 3),
            "tcp_flags": random.choice(["PA", "A", "PA"]),
            "label": "ddos_http_flood"
        })
    return rows

def make_dns_amp(base: datetime, n: int):
    # Characteristics: high bytes/packet, UDP/53, short flows
    rows = []
    for i in range(n):
        packets = random.randint(5, 60)
        bpp = random.randint(1200, 3800)  # amplification effect in bytes-per-packet
        rows.append({
            "timestamp": ts(base, 40_000 + i),
            "src_ip": rand_ip(ATTACK_NET),
            "dst_ip": random.choice(TARGETS),
            "src_port": random.randint(1024, 65535),
            "dst_port": 53,
            "protocol": "udp",
            "packets": packets,
            "bytes": packets * bpp,
            "duration_seconds": round(random.uniform(0.05, 1.2), 3),
            "tcp_flags": "",
            "label": "ddos_dns_amplification"
        })
    return rows

def main():
    base = datetime.utcnow() - timedelta(days=1)

    rows = []
    rows += make_benign(base, 6000)
    rows += make_syn_flood(base, 1500)
    rows += make_udp_flood(base, 1500)
    rows += make_http_flood(base, 1500)
    rows += make_dns_amp(base, 1500)

    random.shuffle(rows)
    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False)

if __name__ == "__main__":
    main()
