"""Fit four detectors, calibrate operating points and evaluate on labeled APS data."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import average_precision_score, precision_recall_curve
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.svm import OneClassSVM
from threadpoolctl import threadpool_limits

DATA = Path(__file__).parent / "data" / "aps.npz"
MODELS = ("Isolation Forest", "One-Class SVM", "Random Forest", "Autoencoder")
FALSE_ALERT_COST = 10
MISS_COST = 500
PERCENTILES = np.arange(0, 100.01, 0.5)


def metrics(labels, scores, threshold):
    positive = scores >= threshold
    truth = labels == 1
    tp = int(np.count_nonzero(positive & truth))
    fp = int(np.count_nonzero(positive & ~truth))
    fn = int(np.count_nonzero(~positive & truth))
    tn = len(truth) - tp - fp - fn
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": tp / max(tp + fp, 1),
        "recall": tp / max(tp + fn, 1),
        "f1": 2 * tp / max(2 * tp + fp + fn, 1),
        "cost": fp * FALSE_ALERT_COST + fn * MISS_COST,
    }


@dataclass
class Transform:
    median: np.ndarray
    scale: np.ndarray

    @classmethod
    def fit(cls, values):
        x = np.log1p(np.maximum(values.astype(float), 0))
        center = np.nanmedian(x, axis=0)
        q10, q90 = np.nanquantile(x, [0.1, 0.9], axis=0)
        scale = q90 - q10
        return cls(np.nan_to_num(center), np.where(np.isfinite(scale) & (scale > 0.01), scale, 1.0))

    def apply(self, values):
        x = np.log1p(np.maximum(values.astype(float), 0))
        normalized = np.clip((x - self.median) / self.scale, -12, 12)
        return np.nan_to_num(normalized, nan=0.0)


@dataclass
class Detector:
    model: object
    name: str

    def score(self, values):
        if self.name == "Random Forest":
            return self.model.predict_proba(values)[:, 1]
        if self.name == "Autoencoder":
            return np.square(values - self.model.predict(values)).mean(axis=1)
        return -self.model.decision_function(values)


def optimize(labels, scores):
    thresholds = np.quantile(scores, PERCENTILES / 100)
    results = [metrics(labels, scores, threshold) for threshold in thresholds]
    cost_index = min(range(len(results)), key=lambda index: (results[index]["cost"], -results[index]["f1"]))
    f1_index = max(range(len(results)), key=lambda index: (results[index]["f1"], -results[index]["cost"]))
    return thresholds, int(cost_index), int(f1_index)


def precision_bounds(labels, scores, seed):
    random = np.random.default_rng(seed)
    positive = np.flatnonzero(labels == 1)
    negative = np.flatnonzero(labels == 0)
    distribution = []
    for _ in range(40):
        draw = np.concatenate([
            random.choice(positive, len(positive), replace=True),
            random.choice(negative, len(negative), replace=True),
        ])
        distribution.append(average_precision_score(labels[draw], scores[draw]))
    return [float(value) for value in np.quantile(distribution, [0.025, 0.975])]


@dataclass
class Lab:
    features: list[str]
    transform: Transform
    detectors: dict[str, Detector]
    thresholds: dict[str, np.ndarray]
    summaries: dict
    test_examples: np.ndarray
    test_example_labels: np.ndarray

    @classmethod
    def fit(cls, path=DATA):
        with np.load(path, allow_pickle=False) as archive:
            features = archive["features"].tolist()
            train = archive["train"]
            y = archive["train_label"]
            test = archive["test"]
            labels = archive["test_label"]
        fit, validation = train_test_split(np.arange(len(y)), test_size=0.25, random_state=421, stratify=y)
        transform = Transform.fit(train[fit][y[fit] == 0])
        x_fit = transform.apply(train[fit])
        x_val = transform.apply(train[validation])
        x_test = transform.apply(test)
        normal = x_fit[y[fit] == 0]
        rng = np.random.default_rng(421)
        novelty_fit = normal[rng.choice(len(normal), 2200, replace=False)]
        detector_models = (
            IsolationForest(n_estimators=64, max_samples=256, random_state=421, n_jobs=1),
            OneClassSVM(nu=0.03, gamma="scale"),
            RandomForestClassifier(n_estimators=100, min_samples_leaf=2, class_weight="balanced_subsample", random_state=421),
            MLPRegressor(
                hidden_layer_sizes=(32, 8, 32), max_iter=100, batch_size=128,
                early_stopping=True, n_iter_no_change=5, tol=0.001, random_state=421,
            ),
        )
        detectors = {}
        thresholds = {}
        summaries = {}
        with threadpool_limits(limits=1):
            for index, (name, model) in enumerate(zip(MODELS, detector_models)):
                if name == "Random Forest":
                    model.fit(x_fit, y[fit])
                elif name == "Autoencoder":
                    model.fit(novelty_fit, novelty_fit)
                else:
                    model.fit(novelty_fit)
                detector = Detector(model, name)
                detectors[name] = detector
                reference = detector.score(x_val)
                scores = detector.score(x_test)
                grid, best_cost, best_f1 = optimize(y[validation], reference)
                thresholds[name] = grid
                precision, recall, _ = precision_recall_curve(labels, scores)
                curve_indexes = np.linspace(0, len(precision) - 1, min(180, len(precision)), dtype=int)
                summaries[name] = {
                    "average_precision": float(average_precision_score(labels, scores)),
                    "ap_interval": precision_bounds(labels, scores, index + 421),
                    "cost_percentile": float(PERCENTILES[best_cost]),
                    "f1_percentile": float(PERCENTILES[best_f1]),
                    "default": metrics(labels, scores, grid[best_cost]),
                    "operating_points": [
                        {"percentile": float(percentile), "threshold": float(threshold), **metrics(labels, scores, threshold)}
                        for percentile, threshold in zip(PERCENTILES, grid)
                    ],
                    "curve": [
                        {"precision": float(precision[index]), "recall": float(recall[index])} for index in curve_indexes
                    ],
                }
        examples = np.concatenate([np.flatnonzero(labels == 1)[:8], np.flatnonzero(labels == 0)[:24]])
        summaries["population"] = {
            "fit": len(fit), "validation": len(validation), "test": len(labels), "positive": int(labels.sum()),
            "baseline_ap": float(labels.mean()), "features": len(features),
            "miss_cost": MISS_COST, "false_alert_cost": FALSE_ALERT_COST,
        }
        return cls(features, transform, detectors, thresholds, summaries, test[examples], labels[examples])

    def inspect(self, name, values, percentile):
        transformed = self.transform.apply(values)
        scores = self.detectors[name].score(transformed)
        threshold = self.thresholds[name][int(round(percentile * 2))]
        result = []
        for original, residuals, score in zip(values, transformed, scores):
            observed = np.flatnonzero(np.isfinite(original))
            extremes = observed[np.argsort(-np.abs(residuals[observed]))[:4]]
            result.append({
                "score": float(score), "flagged": bool(score >= threshold),
                "missing": len(self.features) - len(observed),
                "deviations": [
                    {"sensor": self.features[index], "reading": float(original[index]),
                     "scaled_deviation": round(float(residuals[index]), 3)}
                    for index in extremes
                ],
            })
        return result
