# Methodology

- Keep channels with at least 85% completeness and more than ten distinct readings among the official training negatives. Sample 9,800 negative and 166 positive training rows using seed 421, then split 75/25 with stratification.
- Fit a log1p location and scale transform on only normal fit rows. Use the median and interdecile range. Put missing readings at the normal center and cap transformed values at ±12.
- Train a 100-tree class-weighted Random Forest on both classes. Train Isolation Forest, radial One-Class SVM and a bottleneck MLP autoencoder on the same seeded 2,200-row subset of fit negatives. The autoencoder uses 32–8–32 hidden units and mean squared reconstruction error.
- Use raw model scores within each detector. Search the validation quantiles from 0 through 100 by increments of 0.5. Select a cost point using the dataset's missed-failure weight of 500 and false-alert weight of 10. Find a separate maximum validation F1 threshold. Both points transfer to the official holdout unchanged.
- Compute average precision as the recall-weighted precision sum. Summarize uncertainty using a percentile interval from 40 stratified bootstrap resamples of held-out observations. The bootstrap treats observations as independent within each class.
- Show the largest observed log-scale sensor deviations for uploaded rows. These are relative to the normal training center and should be reviewed as evidence, independently of model attribution.

The comparators share preprocessing. Their access to supervised labels differs by design. The notebook-sized training subsets fit on CPU and may not match models trained on the complete official training set. Score percentiles are ranks in each detector's validation score distribution and are not estimated failure probabilities.
