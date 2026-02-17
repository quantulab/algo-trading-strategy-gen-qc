---
noteId: "027c2b400ab411f19e648d993c6d17ab"
tags: []

---

# Quickstart: HVLF Lean Strategy

**Feature**: 001-hvlf-lean-strategy
**Date**: 2026-02-16

## Prerequisites

1. QuantConnect account with Lean CLI access
2. Python 3.13+ (for local development)
3. Pre-trained ML models uploaded to QC ObjectStore (optional)

## Project Setup

```bash
# Clone and navigate to project
cd /Users/nvega/Documents/src/algo/pipelines/strategy-generator

# Install dependencies
uv sync

# Verify QC Lean CLI is available
lean --version
```

## Directory Structure

```
src/qc/hvlf/
├── main.py              # Entry point (QCAlgorithm)
├── config.py            # Feature flags and configuration
├── screening/           # HVLF candidate screening (11 scanner types)
├── news/                # News intelligence
├── ml/                  # ML prediction
├── signals/             # Signal generation (long & short)
├── indicators/          # Technical + leading indicators
├── execution/           # Order execution
├── risk/                # Risk management
├── variants/            # Multi-variant execution & ensemble
├── config/              # YAML configuration files
└── models/              # Data classes
```

## Running Backtests

### Local Backtest (Lean CLI)

```bash
# Navigate to QC project directory
cd src/qc/hvlf

# Run backtest
lean backtest main.py

# Run with specific dates
lean backtest main.py --start 2023-01-01 --end 2023-12-31

# Run with parameters
lean backtest main.py --parameters "news_enabled=true,ml_enabled=false"
```

### QuantConnect Cloud

1. Upload `src/qc/hvlf/` to QuantConnect
2. Open `main.py` in QC IDE
3. Click "Backtest" button
4. Review results in Analytics tab

## Configuration Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `news_enabled` | bool | true | Enable news sentiment analysis |
| `ml_enabled` | bool | true | Enable ML predictions |
| `leading_enabled` | bool | true | Enable leading indicator exits |
| `shorts_enabled` | bool | true | Enable short selling signals |
| `max_risk_per_trade` | float | 0.02 | Max risk per trade (2%) |
| `max_position_pct` | float | 0.10 | Max position size per position (10%) |
| `max_aggregate_pct` | float | 0.50 | Max aggregate exposure across variants (50%) |
| `daily_loss_limit` | float | 0.05 | Daily loss limit (5%) |
| `screening_interval` | int | 15 | Screening interval (minutes) |
| `variants_config` | str | "default" | Variant configuration file name |

## ML Model Setup (Optional)

### Training Models Offline

```bash
# Navigate to ML training scripts (if available)
cd scripts/ml_training

# Train 1-hour model
python train_model.py --horizon 60 --output xgboost_1h.pkl

# Train 4-hour model
python train_model.py --horizon 240 --output xgboost_4h.pkl
```

### Upload to QC ObjectStore

```python
# In QC IDE or via API
from QuantConnect.Api import Api

api = Api()
api.object_store.save("hvlf_model_1h.pkl", open("xgboost_1h.pkl", "rb").read())
api.object_store.save("hvlf_model_4h.pkl", open("xgboost_4h.pkl", "rb").read())
```

## Testing

### Unit Tests

```bash
# Run all HVLF tests
pytest tests/qc/hvlf/ -v

# Run specific test file
pytest tests/qc/hvlf/test_screener.py -v

# Run with coverage
pytest tests/qc/hvlf/ --cov=src/qc/hvlf --cov-report=html
```

### Integration Tests

```bash
# Run integration tests (requires QC credentials)
pytest tests/qc/hvlf/test_integration.py -v --slow
```

## Feature Flags

Toggle features via algorithm parameters:

```python
# In QC Algorithm
def Initialize(self):
    # Disable ML for technical-only backtest
    self.SetParameter("ml_enabled", "false")

    # Disable news for speed comparison
    self.SetParameter("news_enabled", "false")
```

## Common Issues

### Issue: "Model not found in ObjectStore"

**Solution**: Strategy runs in technical-only mode. Upload models or set `ml_enabled=false`.

### Issue: "News API unavailable"

**Solution**: Strategy falls back to technical + ML only. Check QC alternative data subscription.

### Issue: "No HVLF candidates found"

**Solution**: Normal during low-volatility periods. Adjust screening criteria or backtest different dates.

### Issue: "Insufficient buying power"

**Solution**: Position sizing auto-scales to available capital. Check initial cash and margin settings.

## Performance Benchmarks

| Metric | Target | Notes |
|--------|--------|-------|
| Screening | < 5 sec | Per cycle, 20 candidates max |
| News Analysis | < 15 sec | Per candidate |
| ML Inference | < 2 sec | Per candidate |
| Signal Generation | < 30 sec | Full cycle |
| Backtest (1 year) | < 10 min | With all features |

## Next Steps

1. Review [spec.md](./spec.md) for full requirements
2. Review [data-model.md](./data-model.md) for entity definitions
3. Review [contracts/interfaces.py](./contracts/interfaces.py) for interface contracts
4. Run `/speckit.tasks` to generate implementation tasks
