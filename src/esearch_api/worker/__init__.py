import os
import time
from datetime import timedelta
import logging

from sqlalchemy import create_engine

from esearch_api.constants import *
from esearch_api.db import session_maker
from esearch_api.model import *
from esearch_api.util import assert_env_vars
from esearch_api.util import now_utc

assert_env_vars('ESYNC_URI')

logging.basicConfig(level=logging.INFO)

STEEM_RATE = 5


def get_transfers(payment_key):
    remote_db_url = os.environ.get('ESYNC_URI')
    remote_db_engine = create_engine(remote_db_url)
    sql = """SELECT id, amount, "timestamp" FROM sdb_transfers WHERE memo='{}' ORDER BY id DESC LIMIT 1""".format(
        payment_key)
    row = remote_db_engine.execute(sql).fetchone()

    remote_db_engine.dispose()

    if row is None:
        return None

    return {
        'id': row.id,
        'amount': row.amount,
        'timestamp': row.timestamp
    }


def payment_verifier():
    session = session_maker()

    in_list = (API_KEY_STATUS_NEW, API_KEY_STATUS_ON)
    api_keys = session.query(ApiKey).filter(ApiKey.status.in_(in_list)).all()
    for key in api_keys:

        # Ignore free and unlimited packages
        if key.package_id in [PACKAGE_FREE, PACKAGE_UNLIMITED]:
            continue

        payment = get_transfers(key.payment_key)

        if payment is None:
            continue

        if key.last_payment_id is not None and payment['id'] <= key.last_payment_id:
            continue

        price_sbd = '{}.000 SBD'.format(key.package.price)
        price_steem = '{}.000 STEEM'.format(key.package.price * STEEM_RATE)

        if payment['amount'] not in [price_sbd, price_steem]:
            continue

        key.last_payment = payment['timestamp']
        key.last_payment_id = payment['id']

        # extend expire date if the key already in use
        if key.status == API_KEY_STATUS_ON:
            key.expires = key.expires + timedelta(API_KEY_EXPIRES)

        # activate it if it's new
        if key.status == API_KEY_STATUS_NEW:
            key.status = API_KEY_STATUS_ON

        logging.info('Payment verified. {} - {}'.format(price_sbd, key.id))

        key.total_payments += 1

    session.commit()
    session.close()


def expire_free():
    session = session_maker()

    min_date = now_utc() - timedelta(hours=24)
    api_keys = session.query(ApiKey) \
        .filter(ApiKey.package_id == PACKAGE_FREE) \
        .filter(ApiKey.status == API_KEY_STATUS_ON) \
        .filter(ApiKey.created < min_date).all()

    for k in api_keys:
        k.status = API_KEY_STATUS_EXPIRED

        logging.info('Free api key expired. {}'.format(k.id))

    session.commit()
    session.close()


def invalidate_unpaid():
    session = session_maker()

    min_date = now_utc() - timedelta(hours=1)
    api_keys = session.query(ApiKey) \
        .filter(ApiKey.status == API_KEY_STATUS_NEW) \
        .filter(ApiKey.created < min_date).all()

    for k in api_keys:
        k.status = API_KEY_STATUS_OFF

        logging.info('Api key invalidated. {}'.format(k.id))

    session.commit()
    session.close()


def expire():
    session = session_maker()

    api_keys = session.query(ApiKey) \
        .filter(ApiKey.status == API_KEY_STATUS_ON) \
        .filter(~ApiKey.package_id.in_((PACKAGE_FREE, PACKAGE_UNLIMITED))) \
        .filter(ApiKey.expires < now_utc()) \
        .all()

    for k in api_keys:

        # check with thresh date
        max_expires = k.expires + timedelta(days=API_KEY_EXPIRE_THRESHOLD)

        if max_expires < now_utc():
            k.status = API_KEY_STATUS_EXPIRED

            logging.info('Api key expired. {}'.format(k.id))

    session.commit()
    session.close()


def main():
    while True:
        payment_verifier()
        expire_free()
        invalidate_unpaid()
        expire()
        time.sleep(10)
