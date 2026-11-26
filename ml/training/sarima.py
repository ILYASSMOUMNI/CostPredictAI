"""Direct forecast from observations available at each origin, for longer nonconstant histories."""

import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from statsmodels.tsa.statespace.sarimax import SARIMAX


class SeasonalArima(RegressorMixin, BaseEstimator):
    def __init__(self, horizon=1):
        self.horizon = horizon

    def fit(self, X, y):
        # Labels supplied to fit end at the forecast origin in expanding-window evaluation.
        self.result_ = SARIMAX(
            np.asarray(y),
            order=(1, 1, 0),
            seasonal_order=(0, 0, 1, 12),
            enforce_invertibility=False,
        ).fit(disp=False, maxiter=60)
        return self

    def predict(self, X):
        if len(X) != 1:
            raise ValueError("SARIMA attend une seule origine")
        return self.result_.forecast(self.horizon)[-1:]
