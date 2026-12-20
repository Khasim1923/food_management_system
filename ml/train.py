"""Run python -m ml.train. All rows are simulated, for the hackathon only."""

from pathlib import Path
from datetime import date, timedelta
import random, csv
import numpy as np
import joblib
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

ROOT = Path(__file__).parent


def generate(strength=66):
    rng = random.Random(42)
    for i in range(180):
        day = date(2026, 1, 1) + timedelta(days=i)
        weekend = int(day.weekday() >= 5)
        for meal in (1, 2, 3):
            booked = round(strength * rng.uniform(0.6, 0.99))
            rate = 0.94 - 0.06 * weekend - 0.05 * (meal == 1)
            served = sum(rng.random() < rate for _ in range(booked))
            yield [day, booked, weekend, int(meal == 1), int(meal == 3), served]


def main():
    rows = list(generate())
    with (ROOT / "simulated.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["date", "bookings", "weekend", "breakfast", "dinner", "attendance"]
        )
        writer.writerows(rows)
    x = np.array([r[1:-1] for r in rows])
    y = np.array([r[-1] for r in rows])
    split = 144 * 3
    model = LinearRegression().fit(x[:split], y[:split])
    baseline = x[split:, 0]
    forecast = np.clip(model.predict(x[split:]).round(), 0, baseline)
    for name, values in [("Bookings", baseline), ("Regression", forecast)]:
        print(
            "Simulated test only",
            name,
            "MAE",
            round(mean_absolute_error(y[split:], values), 2),
            "RMSE",
            round(root_mean_squared_error(y[split:], values), 2),
        )
    joblib.dump(model.fit(x, y), ROOT / "demand.joblib")
    print("Saved ml/demand.joblib. Restart Django to reload.")


if __name__ == "__main__":
    main()
