import os
import time
from datetime import timedelta

from sqlalchemy import create_engine, text

from esearch_api.db import session_maker
from esearch_api.model import TagCache
from esearch_api.util import assert_env_vars
from esearch_api.util import now_utc

assert_env_vars('HIVE_DB_URI')

db_url = os.environ.get('HIVE_DB_URI')


def worker():
    # Get the most used tags in last 30 days.

    db_engine = create_engine(db_url)

    min_date = now_utc() - timedelta(days=30)

    sql = text("""SELECT
      ht.tag,
      sorted_tags."repeat"
    FROM (
           SELECT
             tag_id,
             count(tag_id) "repeat"
           FROM (
                  SELECT unnest(hp.tags_ids) tag_id
                  FROM hive_posts hp
                  WHERE hp.depth = 0 AND created_at >= :min_date AND hp.tags_ids IS NOT NULL
                  ORDER BY hp.id DESC) tags
           GROUP BY tag_id
           ORDER BY "repeat" DESC
         ) sorted_tags LEFT JOIN hive_tag_data ht ON ht.id = sorted_tags.tag_id
    WHERE sorted_tags."repeat" >= 10""")

    rows = db_engine.execute(sql, min_date=min_date)

    db_engine.dispose()

    db_session = session_maker()

    # delete old records
    db_session.query(TagCache).delete()

    for row in rows:

        # skip communities
        if "hive-" in row.tag:
            continue

        a = TagCache()
        a.tag = row.tag
        a.repeat = row.repeat

        db_session.add(a)

    # commit & close
    db_session.commit()
    db_session.close()


def main():
    while True:
        worker()
        time.sleep(3600)
