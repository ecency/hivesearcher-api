import os
from datetime import datetime

import pytz


def ms_to_s(ms):
    return (ms / 1000) % 60


def now_utc():
    return datetime.utcnow().replace(tzinfo=pytz.utc)


def now_utc_date():
    return datetime.utcnow().replace(tzinfo=pytz.utc).date()


def assert_env_vars(*args):
    for a in args:
        if os.environ.get(a) is None:
            raise AssertionError('{} environment variable required'.format(a))


def random_alphanum(length):
    import string
    import secrets

    chars = string.ascii_letters + string.digits

    return ''.join(secrets.choice(chars) for x in range(length))

