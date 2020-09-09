from esearch_api.util import random_alphanum


def gen_api_key_secret():
    return random_alphanum(60).upper()
