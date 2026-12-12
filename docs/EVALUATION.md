# Evaluation

Official test observations: 16,000. Positive failures: 375. No-skill average precision: 0.02344.

| Detector | Average precision | Approx. bootstrap 95% interval | Precision at cost threshold | Recall at cost threshold | F1 | Cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Isolation Forest | 0.337 | 0.302–0.369 | 0.293 | 0.867 | 0.438 | 32,830 |
| One-Class SVM | 0.513 | 0.472–0.551 | 0.144 | 0.872 | 0.247 | 43,420 |
| Random Forest | 0.759 | 0.722–0.798 | 0.340 | 0.960 | 0.502 | 14,490 |
| Autoencoder | 0.417 | 0.382–0.471 | 0.131 | 0.824 | 0.226 | 53,510 |

The best cost threshold was selected independently for each detector on validation data. The reported cost includes 500 units per missed APS failure and 10 units per false alert, following the dataset benchmark. Neither the costs nor the error estimates establish a future financial outcome.

The initial Cloud training and full evaluation completed in 4.33 seconds with numerical threads capped at one. The local smoke test scored 31 measured records. Six Python tests cover metrics, threshold selection, preprocessing leakage, schema limits, actual sample scoring and official cohort evaluation. Browser checks exercise threshold selection, valid and invalid CSVs, sample execution, export and the mobile layout.

Ten warm Random Forest runs on the 32-record inspection fixture had a median of 7.8 ms. Peak benchmark-process RSS was 241,952 KiB. The upload endpoint uses a 1.5 MB, 2,000-row cap. Public cold starts and throughput have not been measured.
