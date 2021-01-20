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

    sql = text("""SELECT
          drv3.author AS name,
          ac.json_metadata,
          ac.posting_json_metadata,
          ac.reputation
        FROM (
               SELECT DISTINCT author
               FROM (
                      SELECT *
                      FROM (
                             SELECT
                               ha_pp.name       AS author,
                               ha_pp.reputation AS author_rep
                             FROM hive_posts hp
                               JOIN hive_accounts ha_pp ON ha_pp.id = hp.author_id
                             WHERE hp.depth = 0
                             ORDER BY hp.id DESC
                             LIMIT 60000
                           ) AS drv1
                      WHERE author_rep >= :min_rep
                      ORDER BY author_rep DESC)
                 AS drv2) AS drv3
          LEFT JOIN hive_accounts AS ac ON ac.name = drv3.author LIMIT 4000""")

    rows = db_engine.execute(sql, min_rep=min_rep)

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
            # name and about must be in profile. and about must not be empty
            assert "profile" in json_ and "name" in json_["profile"] and "about" in json_["profile"] and json_["profile"]["about"].strip() != ""
        except AssertionError:
            continue

        profile = json_["profile"]

        a = AccountCache()
        a.name = row.name
        a.full_name = profile["name"]
        a.about = profile["about"]
        a.reputation = row.reputation

        db_session.add(a)

    # commit & close
    db_session.commit()
    db_session.close()
