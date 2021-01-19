import json
import os
from datetime import timedelta
from json.decoder import JSONDecodeError

from sqlalchemy import create_engine, text

from esearch_api.db import session_maker
from esearch_api.model import AccountCache
from esearch_api.util import assert_env_vars
from esearch_api.util import now_utc

assert_env_vars('HIVE_DB_URI')

db_url = os.environ.get('HIVE_DB_URI')
db_engine = create_engine(db_url)


def main():
    min_rep = "13466634908505"  # around 62
    min_date = (now_utc() - timedelta(days=30)).isoformat()

    sql = text('''SELECT "name", reputation, posting_json_metadata, json_metadata FROM hive_accounts 
          WHERE reputation>= :min_rep and lastread_at>= :min_date ORDER BY lastread_at DESC LIMIT 2000''')

    rows = db_engine.execute(sql, min_rep=min_rep, min_date=min_date)

    db_session = session_maker()

    # delete old records
    db_session.query(AccountCache).delete()

    for row in rows:
        try:
            json_ = json.loads(row.posting_json_metadata)
        except JSONDecodeError:
            try:
                json_ = json.loads(row.json_metadata)
            except JSONDecodeError:
                continue

        try:
            assert "profile" in json_ and "name" in json_["profile"] and "about" in json_["profile"]
        except AssertionError:
            continue

        profile = json_["profile"]

        a = AccountCache()
        a.name = row.name
        a.display_name = profile["name"]
        a.about = profile["about"]
        a.reputation = row.reputation

        db_session.add(a)

    # commit & close
    db_session.commit()
    db_session.close()
