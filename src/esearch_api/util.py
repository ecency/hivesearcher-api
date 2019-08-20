from datetime import datetime

import pytz


def ms_to_s(ms):
    return (ms / 1000) % 60


def now_utc():
    return datetime.utcnow().replace(tzinfo=pytz.utc)
