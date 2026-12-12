---
title: RareSignal
emoji: "📈"
colorFrom: red
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
---

# RareSignal

<img src="assets/logo.svg" alt="RareSignal logo" width="64" />

RareSignal compares anomaly and rare-event detectors on heavy-vehicle telemetry. A detection threshold can reduce missed failures while sending more trucks for unnecessary inspection. The workspace makes that tradeoff explicit using measured test outcomes and the source dataset's cost weights.

## What it does

- Compares Isolation Forest, One-Class SVM, Random Forest and a bottleneck autoencoder.
- Shows test precision–recall curves, average precision with bootstrap intervals, precision, recall, F1 and cost at the selected operating point.
- Calibrates minimum-cost and best-F1 thresholds on a dedicated validation partition.
- Scores the measured examples or an uploaded compatible CSV, lists the largest observed sensor deviations and exports results.

## Architecture

```mermaid
flowchart LR
    UCI[Scania train and official test] --> Fit[Normal-only preprocessor and detector fit]
    Fit --> Calibration[Validation threshold and operating cost]
    Calibration --> Test[Official held-out evaluation]
    UI[React detection lab] --> API[FastAPI benchmark and scoring]
    Test --> API
    Fit --> API
```

```mermaid
flowchart TD
    Compare[Compare ranking quality] --> Choose[Choose a detector and validation percentile]
    Choose --> Inspect[Inspect test false alerts and missed failures]
    Choose --> Upload[Score compatible rows]
    Upload --> Export[Review threshold decisions and export]
```

React and TypeScript implement model and threshold changes with a Canvas precision–recall view. FastAPI serves the browser and scoring endpoints. NumPy and scikit-learn handle deterministic preprocessing, classifiers, novelty models and evaluation.

## Data and provenance

[APS Failure at Scania Trucks](https://doi.org/10.24432/C51S51), UCI Machine Learning Repository, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The dataset describes anonymized operational telemetry and whether a failure was related to the air pressure system. Train on a seeded, roughly prevalence-preserving subset of the official training set. Keep the official 16,000-row test set intact and select usable sensor fields from training data. The bundled NumPy archive stores measured values, retained column names and labels. Recreate it with `python tools/fetch_data.py`.

## Run locally

Use Python 3.12 and Node.js 24. With a virtual environment active:

```sh
python -m pip install -r requirements-dev.txt
npm --prefix web ci
npm --prefix web run build
python -m uvicorn rare.main:app --host 127.0.0.1 --port 3004
```

Open `http://127.0.0.1:3004`. For Vite development, serve the backend on port 3012. For Docker:

```sh
docker build -t raresignal .
docker run --rm -p 127.0.0.1:7860:7860 raresignal
```

Open `/docs` for the API schema. `GET /api/benchmark` exposes the full comparison. Download the schema and measured examples at `GET /api/sample.csv`. `POST /api/score?model=Random+Forest&percentile=96` accepts up to 2,000 rows of CSV. Use `GET /api/health` to check readiness.

## Screenshots

![RareSignal precision–recall and threshold workspace](docs/screenshots/workspace.png)

[Overview](docs/screenshots/overview.png) · [Mobile](docs/screenshots/mobile.png)

## Evaluation and limitations

The official test set has 375 positives among 16,000 rows. Random Forest scored 0.759 average precision and 96.0% recall at the validation-selected cost threshold, with 699 false alerts and 15 missed failures. The other three detectors use only normal training rows. Each threshold metric is reported against the official test set. Further tuning should use new evaluation data.

Sensor names are anonymized, so the explanation is a statistical deviation snapshot. The model uses historical labeled records from one source. It needs new calibration, a validation cohort and domain review before affecting maintenance decisions. The service validates content, limits upload duration and bytes, and stores no user files. Future work includes drift evaluation, group-level resampling and larger normal-only training sets.

See [architecture](docs/ARCHITECTURE.md), [methodology](docs/METHODOLOGY.md), [evaluation](docs/EVALUATION.md) and [originality and references](docs/ORIGINALITY_AUDIT.md).

## Public deployment

Public URL pending account authorization. See [deployment](docs/DEPLOYMENT.md).
