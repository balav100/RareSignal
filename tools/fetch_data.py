"""Make compact train and official test arrays from the UCI Scania archive."""
import argparse
import io
import zipfile
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd

URL = "https://archive.ics.uci.edu/static/public/421/aps+failure+at+scania+trucks.zip"


def parse(file):
    text = file.read().decode("ascii")
    start = text.index("class,")
    return pd.read_csv(io.StringIO(text[start:]), na_values="na")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    content = args.archive.read_bytes() if args.archive else urlopen(URL, timeout=50).read()
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        with archive.open("aps_failure_training_set.csv") as source:
            train = parse(source)
        with archive.open("aps_failure_test_set.csv") as source:
            test = parse(source)
    assert train.shape == (60_000, 171) and test.shape == (16_000, 171)
    assert list(train.columns) == list(test.columns)
    columns = train.columns[1:]
    normal = train.loc[train["class"].eq("neg"), columns]
    eligible = normal.notna().mean().ge(0.85) & normal.nunique().gt(10)
    channels = list(eligible[eligible].index)
    rng = np.random.default_rng(421)
    keep = np.concatenate([
        rng.choice(train.index[train["class"].eq("neg")], size=9800, replace=False),
        rng.choice(train.index[train["class"].eq("pos")], size=166, replace=False),
    ])
    rng.shuffle(keep)
    target = Path(__file__).resolve().parents[1] / "rare" / "data" / "aps.npz"
    np.savez_compressed(
        target,
        features=np.asarray(channels, dtype="U8"),
        train=train.loc[keep, channels].to_numpy(dtype=np.float32),
        test=test[channels].to_numpy(dtype=np.float32),
        train_label=train.loc[keep, "class"].eq("pos").to_numpy(dtype=np.uint8),
        test_label=test["class"].eq("pos").to_numpy(dtype=np.uint8),
    )


if __name__ == "__main__":
    main()
