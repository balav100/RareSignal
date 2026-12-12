# Architecture

At startup the service opens the static training and holdout arrays with NumPy's pickle loading disabled, fits the four models and computes held-out benchmark summaries. One fitted model set handles all requests. The client changes operating points using pre-computed metrics from the API. Scoring uses the same detector snapshot and selected validation quantile.

```mermaid
sequenceDiagram
    participant Browser
    participant API
    participant Detector
    Browser->>API: Request benchmark
    API-->>Browser: Curves and threshold summaries
    Browser->>API: CSV, detector and percentile
    API->>API: Validate and limit size and duration
    API->>Detector: Transform channels and score rows
    Detector-->>Browser: Scores, flags and deviations
```

The app serves one HTTP origin and runs as a non-root container. The request semaphore and input cap bound work in one instance. Network-level per-client request controls belong at the public edge.
