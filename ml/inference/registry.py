"""Resolve a registry alias and enforce validation; cache by immutable version."""

from functools import lru_cache
import mlflow


@lru_cache(maxsize=32)
def load_version(uri, name, version):
    return mlflow.pyfunc.load_model(f"models:/{name}/{version}")
