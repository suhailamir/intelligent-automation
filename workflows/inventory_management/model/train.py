from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Tuple

import boto3
import numpy as np
import pandas as pd
import tensorflow as tf


def load_dataset(csv_path: Path, horizon: int) -> Tuple[np.ndarray, np.ndarray]:
    df = pd.read_csv(csv_path, parse_dates=["date"])
    df = df.sort_values(["sku", "date"])

    feature_cols = ["units_sold", "price", "promo_flag", "inventory_level"]
    targets = []
    features = []

    for sku, group in df.groupby("sku"):
        values = group[feature_cols].values.astype("float32")
        for idx in range(len(values) - horizon):
            window = values[idx : idx + horizon]
            target = values[idx + horizon][0]  # next-day units_sold
            features.append(window)
            targets.append(target)

    X = np.stack(features)
    y = np.array(targets).reshape(-1, 1)
    return X, y


def build_model(horizon: int, feature_dim: int) -> tf.keras.Model:
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(horizon, feature_dim)),
            tf.keras.layers.LSTM(64),
            tf.keras.layers.Dense(32, activation="relu"),
            tf.keras.layers.Dense(1, activation="relu"),
        ]
    )
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    return model


def upload_model(model: tf.keras.Model, export_dir: Path, s3_uri: str) -> None:
    model.save(export_dir, include_optimizer=False)
    bucket, key = s3_uri.replace("s3://", "").split("/", 1)
    s3 = boto3.client("s3")
    for local_path in export_dir.rglob("*"):
        if local_path.is_file():
            remote_key = os.path.join(key, local_path.relative_to(export_dir).as_posix())
            s3.upload_file(str(local_path), bucket, remote_key)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path("data/sample_sales.csv"))
    parser.add_argument("--horizon", type=int, default=7)
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--export-dir", type=Path, default=Path("artifacts/model"))
    parser.add_argument("--model-s3-uri", type=str, required=True)
    args = parser.parse_args()

    args.export_dir.mkdir(parents=True, exist_ok=True)

    X, y = load_dataset(args.dataset, args.horizon)
    model = build_model(horizon=args.horizon, feature_dim=X.shape[-1])

    callbacks = [
        tf.keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True),
    ]
    history = model.fit(
        X,
        y,
        epochs=args.epochs,
        batch_size=args.batch_size,
        validation_split=0.2,
        callbacks=callbacks,
        verbose=2,
    )

    metrics_path = args.export_dir / "training_metrics.json"
    with metrics_path.open("w", encoding="utf-8") as handle:
        json.dump(history.history, handle, indent=2)

    upload_model(model, args.export_dir / "saved_model", args.model_s3_uri)


if __name__ == "__main__":
    main()
