import hashlib
from datetime import timedelta

from esearch_api.constants import *
from esearch_api.util import now_utc, random_alphanum


def gen_api_key_secret():
    return random_alphanum(60).upper()


def gen_payment_key():
    s = '{}-{}'.format(now_utc().isoformat(), 'esteem')
    return hashlib.md5(s.encode('utf-8')).hexdigest()


def gen_expire_date():
    return now_utc() + timedelta(days=API_KEY_EXPIRES)
