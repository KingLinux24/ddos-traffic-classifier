# AI-Based DDoS Traffic Classification System

A defensive machine learning system that classifies network flow records as benign or various DDoS attack types using flow-level features. Built for practical deployment in SMB and enterprise environments.

## What This Is (and What It Is Not)

**This is:**
- A flow-based DDoS classification system using NetFlow/IPFIX-like records
- A defensive ML tool for detecting and categorizing DDoS traffic patterns
- A batch classifier that processes CSV flow records with confidence scoring
- A SOC-friendly reporting system with incident summaries and recommendations
- A baseline for building production DDoS detection capabilities

**This is NOT:**
- A packet capture or deep packet inspection system
- A DDoS attack generation or testing tool
- A real-time streaming detection system (though can be extended)
- A substitute for professional DDoS mitigation services
- A comprehensive network security monitoring solution

## Project Structure

```
ddos-traffic-classifier/
├── data/
│   ├── raw/              # Input flow datasets
│   └── processed/        # Classified outputs
├── docs/
│   └── examples/         # Example reports
├── src/
│   ├── api/              # FastAPI application
│   ├── data/             # Synthetic data generation
│   ├── detect/           # Batch prediction
│   ├── features/         # Feature engineering
│   ├── models/           # Model training
│   ├── reporting/        # Report generation
│   └── utils/            # End-to-end runner
├── templates/            # Jinja2 report templates
├── tests/                # Unit tests
└── requirements.txt      # Python dependencies
```

## Installation

### Prerequisites
- Python 3.9 or higher
- pip

### Setup

1. Clone the repository and navigate to the project directory:
```bash
cd ddos-traffic-classifier
```

2. Create a virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Dataset Schema

The system processes CSV files with flow-level records. Each row represents a single network flow:

| Column | Type | Description |
|--------|------|-------------|
| timestamp | string | ISO 8601 timestamp with timezone |
| src_ip | string | Source IP address |
| dst_ip | string | Destination IP address |
| src_port | int | Source port |
| dst_port | int | Destination port |
| protocol | string | Protocol (tcp/udp) |
| packets | int | Number of packets in flow |
| bytes | int | Number of bytes in flow |
| duration_seconds | float | Flow duration in seconds |
| tcp_flags | string | TCP flags (S, SA, A, PA, or empty for) |
| label | string | Ground truth class (for training) |

### Why Synthetic Flows?

This project uses synthetic flow data for several reasons:

1. **Safety**: No generation of actual malicious traffic or attack tooling
2. **Reproducibility**: Deterministic generation for consistent testing
3. **Privacy**: No real user or network data exposed
4. **Control**: Known ground truth for model evaluation
5. **RFC Compliance**: Uses RFC 5737 documentation IP ranges (203.0.113.0/24, 198.51.100.0/24)

The synthetic data generator (`src/data/generate_flows.py`) creates realistic patterns for:
- **Benign traffic**: Normal web, SSH, DNS flows
- **SYN flood**: High-rate SYN-only TCP connections
- **UDP flood**: High-volume UDP traffic to various ports
- **HTTP flood**: Layer 7 HTTP/HTTPS request floods
- **DNS amplification**: High bytes-per-packet DNS responses

## Feature Engineering

The system extracts powerful flow-level features that distinguish attack patterns:

### Core Rate Features

- **pps (packets per second)**: `packets / duration_seconds`
  - High pps indicates volumetric attacks (SYN flood, UDP flood)
  
- **bps (bytes per second)**: `bytes / duration_seconds`
  - High bps indicates bandwidth exhaustion attacks
  
- **bpp (bytes per packet)**: `bytes / packets`
  - High bpp indicates amplification attacks (DNS amplification)

### Protocol and Port Features

- **is_tcp / is_udp**: Binary protocol indicators
- **is_syn_only**: TCP flows with only SYN flags (SYN flood signature)
- **dst_port_well_known**: Destination port ≤ 1024
- **dst_port_is_http**: Destination port 80 or 443
- **dst_port_is_dns**: Destination port 53

### Log-Transformed Features

- **log_bytes / log_packets / log_bps / log_pps / log_bpp**: Log1p transforms
  - Stabilizes scale and handles heavy-tailed distributions
  - Improves model performance on skewed data

### Why These Features Matter

1. **pps**: Distinguishes high-rate attack flows from normal traffic
2. **bps**: Identifies bandwidth-consuming attacks
3. **bpp**: Detects amplification where response size >> request size
4. **SYN-only**: Classic SYN flood signature (no ACK completion)
5. **Port-specific**: Different attacks target different services (HTTP, DNS)
6. **Log transforms**: ML models perform better on normalized scales

## Model Choice and Evaluation

### Model: RandomForestClassifier

**Why Random Forest?**
- Handles non-linear relationships between features
- Robust to outliers and feature scaling
- Provides feature importance for interpretability
- Fast training and inference
- Works well with mixed feature types

**Configuration:**
- n_estimators: 400 trees
- max_depth: None (grow until pure)
- n_jobs: -1 (parallel processing)
- random_state: 42 (reproducibility)

### Evaluation Metrics

The model is evaluated using:
- **Precision**: How many predicted attacks are actually attacks
- **Recall**: How many actual attacks are detected
- **F1-score**: Harmonic mean of precision and recall
- **Support**: Number of samples per class

Run training to see evaluation output:
```bash
python src/models/train.py
```

Expected performance on synthetic data:
- Benign: High precision/recall (distinct patterns)
- SYN flood: Very high detection (SYN-only signature)
- UDP flood: High detection (high pps/bps)
- HTTP flood: Good detection (moderate pps, high bps)
- DNS amplification: High detection (high bpp signature)

## Usage

### Generate Synthetic Dataset

```bash
python src/data/generate_flows.py
```

Output: `data/raw/flows.csv` (12,000 flows: 6,000 benign, 1,500 each attack type)

### Train Model

```bash
python src/models/train.py
```

Output:
- `src/models/ddos_rf.joblib` - Trained model
- `src/models/label_encoder.joblib` - Label encoder
- Console: Classification report with metrics

### Batch Prediction

```bash
python -c "from pathlib import Path; from src.detect.predict import predict_file; predict_file(Path('data/raw/flows.csv'), Path('data/processed/predictions.csv'))"
```

Output: `data/processed/predictions.csv` with columns:
- Original flow data
- `predicted_label` - Model prediction
- `confidence` - Prediction confidence (0-1)

### Generate Report

```bash
python -c "from pathlib import Path; from src.reporting.summarize import summarize; from src.reporting.write_md import write; write(summarize(Path('data/processed/predictions.csv')), Path('docs/examples/ddos_report.md'))"
```

Output: `docs/examples/ddos_report.md` with:
- Top detected groups by destination IP and attack type
- Flow counts, confidence, and intensity metrics (P95 pps/bps)
- Recommended actions

### End-to-End Run

```bash
python src/utils/run.py
```

This runs: data generation → prediction → reporting (training must be run separately first)

### API Mode

Start the FastAPI server:

```bash
uvicorn src.api.app:app --reload --port 8000
```

#### API Endpoint

**POST /classify**

Submit a CSV file for classification.

Example request:
```bash
curl -X POST http://127.0.0.1:8000/classify \
  -H "Content-Type: application/json" \
  -d '{"input_csv_path":"data/raw/flows.csv"}'
```

Response:
```json
{
  "predictions_path": "data/processed/predictions.csv",
  "summary": {
    "top_groups": [...],
    "recommendations": [...]
  }
}
```

## Interpreting the Report

### Top Detected Groups

The report shows the top 15 attack groups by:
- **Destination IP**: Targeted server
- **Predicted label**: Attack type (benign, ddos_syn_flood, etc.)
- **Flow count**: Number of flows in this group
- **Avg confidence**: Model confidence (higher = more certain)
- **P95 pps**: 95th percentile packets per second (intensity)
- **P95 bps**: 95th percentile bytes per second (bandwidth impact)

### Recommended Actions

The report provides 5 high-level recommendations:
1. Confirm whether impacted destination IPs are internet-facing services
2. Enable rate limiting and WAF rules for HTTP/HTTPS floods
3. Apply upstream filtering or managed DDoS protection
4. Validate DNS configuration and disable open resolvers
5. Establish runbooks for blocking, scrubbing, and forensics

### Confidence Thresholds

- **> 0.9**: High confidence - likely correct classification
- **0.7-0.9**: Moderate confidence - review recommended
- **< 0.7**: Low confidence - may be misclassified or novel pattern

## Limitations

### Technical Limitations

1. **No Packet Payload**: Flow data lacks payload content, so:
   - Cannot detect application-layer attacks (SQL injection, XSS)
   - Cannot inspect HTTP request contents
   - Limited visibility into encrypted traffic

2. **NAT and Shared IPs**: 
   - Multiple hosts behind NAT appear as single source IP
   - Cannot distinguish individual attackers from shared networks
   - May misclassify legitimate high-traffic services as attacks

3. **Encrypted Traffic**:
   - TLS/HTTPS encryption hides application patterns
   - Cannot distinguish HTTP flood from legitimate HTTPS traffic based on content
   - Relies on rate features (pps/bps) which may have false positives

4. **Synthetic Data Bias**:
   - Model trained on synthetic patterns may not generalize to real attacks
   - Real-world attack patterns are more diverse and evolving
   - Requires retraining with labeled real data for production use

### Operational Limitations

1. **Batch Processing**: Not real-time (can be extended to streaming)
2. **False Positives**: Legitimate high-traffic may trigger alerts
3. **No Automatic Mitigation**: Detection only, no blocking actions
4. **Single-Node**: Not distributed for high-volume processing

## Extensions

### Real NetFlow/IPFIX Ingestion

Integrate with real flow collectors:

```python
# Example: Process nfcapd files
from nfdump import NfDump

def read_netflow(file_path):
    nf = NfDump(file_path)
    flows = []
    for record in nf:
        flows.append({
            "timestamp": record.start_time.isoformat(),
            "src_ip": record.src_addr,
            "dst_ip": record.dst_addr,
            "src_port": record.src_port,
            "dst_port": record.dst_port,
            "protocol": record.proto.lower(),
            "packets": record.dPkts,
            "bytes": record.dOctets,
            "duration_seconds": record.duration,
            "tcp_flags": record.tcp_flags,
        })
    return pd.DataFrame(flows)
```

### Streaming Detection

Extend to real-time detection with Kafka/Redis:

```python
from kafka import KafkaConsumer
from src.detect.predict import predict_single

def stream_detection():
    consumer = KafkaConsumer('netflow-topic')
    for msg in consumer:
        flow = parse_flow(msg.value)
        prediction = predict_single(flow)
        if prediction['label'] != 'benign' and prediction['confidence'] > 0.9:
            trigger_alert(prediction)
```

### Per-Service Baselines

Establish normal baselines per service to reduce false positives:

```python
def build_baselines(historical_flows):
    baselines = {}
    for service in ['http', 'dns', 'ssh']:
        service_flows = historical_flows[historical_flows['service'] == service]
        baselines[service] = {
            'pps_p95': service_flows['pps'].quantile(0.95),
            'bps_p95': service_flows['bps'].quantile(0.95),
        }
    return baselines
```

### Alert Thresholds

Configure dynamic thresholds based on service baselines:

```python
def check_thresholds(flow, baselines):
    service = identify_service(flow)
    baseline = baselines[service]
    
    if flow['pps'] > baseline['pps_p95'] * 10:
        return {'alert': True, 'reason': 'pps_exceeded'}
    if flow['bps'] > baseline['bps_p95'] * 10:
        return {'alert': True, 'reason': 'bps_exceeded'}
    return {'alert': False}
```

### Additional Features

Add more sophisticated features:
- **Temporal features**: Time of day, day of week patterns
- **Spatial features**: AS number, geolocation of source IPs
- **Behavioral features**: New source IPs, port scanning detection
- **Protocol-specific features**: HTTP user-agent analysis (if available)

### Model Improvements

- **Ensemble methods**: Combine RF with XGBoost, LightGBM
- **Deep learning**: LSTM for temporal patterns, GNN for network topology
- **Online learning**: Incremental model updates with new data
- **Explainability**: SHAP values for model interpretability

### Integration with SIEM

Export alerts to SIEM platforms:

```python
import json
from elasticsearch import Elasticsearch

def send_to_siem(alert):
    es = Elasticsearch(['siem-server:9200'])
    es.index(index='ddos-alerts', document={
        'timestamp': alert['timestamp'],
        'attack_type': 'ddos_syn_flood',
        'confidence': alert['confidence'],
        'src_ip': alert['src_ip'],
        'dst_ip': alert['dst_ip'],
        'severity': 'high'
    })
```

## Development

### Running Tests

```bash
pytest tests/
```

### Code Style

This project follows PEP 8 style guidelines. Consider using:
- `black` for code formatting
- `flake8` for linting
- `mypy` for type checking

## License

This project is provided as-is for educational and defensive security purposes.

## Contributing

Contributions are welcome! Please ensure:
1. All tests pass
2. New features include documentation
3. Code follows existing style patterns

## Support

For questions or issues, please open an issue on the GitHub repository.

## Disclaimer

This tool is for defensive security analysis only. Do not use for malicious purposes. Always comply with applicable laws and regulations when analyzing network traffic.
