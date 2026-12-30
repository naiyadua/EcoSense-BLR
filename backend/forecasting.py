# EcoSense BLR - 24 Hour Waste Fill Forecasting

import numpy as np

from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def generate_training_data(samples=1500):
    rng = np.random.default_rng(42)

    X = []
    y = []

    for _ in range(samples):
        start = rng.uniform(10, 75)
        hourly_growth = rng.uniform(0.05, 1.0)

        history = []

        for hour in range(72):
            noise = rng.normal(0, 1.5)

            value = np.clip(
                start + hour * hourly_growth + noise,
                0,
                100
            )

            history.append(value)

        future = np.clip(
            history[-1] + 24 * hourly_growth,
            0,
            100
        )

        X.append(history[-6:])
        y.append(future)

    return np.array(X), np.array(y)


X_train, y_train = generate_training_data()

models = {
    "Ridge": make_pipeline(
        StandardScaler(),
        Ridge(alpha=1.0)
    ),

    "MLP": make_pipeline(
        StandardScaler(),
        MLPRegressor(
            hidden_layer_sizes=(64, 32),
            max_iter=500,
            random_state=42
        )
    ),

    "Gradient Boosting": GradientBoostingRegressor(
        n_estimators=100,
        random_state=42
    )
}

for model in models.values():
    model.fit(X_train, y_train)


def forecast_fill_level(current_fill):
    current_fill = float(np.clip(current_fill, 0, 100))

    history = np.array([
        max(0, current_fill - 3),
        max(0, current_fill - 2.5),
        max(0, current_fill - 2),
        max(0, current_fill - 1.5),
        max(0, current_fill - 1),
        current_fill
    ]).reshape(1, -1)

    predictions = {
        "Persistence": round(current_fill, 2)
    }

    for name, model in models.items():
        prediction = model.predict(history)[0]

        predictions[name] = round(
            float(np.clip(prediction, 0, 100)),
            2
        )

    return {
        "current_fill": round(current_fill, 2),
        "forecast_24h": predictions
    }