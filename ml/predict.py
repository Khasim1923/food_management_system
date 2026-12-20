from pathlib import Path
from functools import lru_cache
import logging


@lru_cache(maxsize=1)
def load():
    import joblib

    return joblib.load(Path(__file__).with_name("demand.joblib"))


def estimate(day, kind, booked):
    try:
        features = [[booked, int(day.weekday() >= 5), int(kind == 1), int(kind == 3)]]
        value = round(float(load().predict(features)[0]))
        return max(0, min(value, booked)), "Linear regression · simulated training data"
    except Exception:
        logging.getLogger(__name__).warning("Model unavailable. Using booking count.")
        return booked, "Booking count · model unavailable"
