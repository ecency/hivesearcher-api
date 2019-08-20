import logging
import os
import sys

from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

logging.basicConfig(level=logging.INFO)

db_url = os.environ.get('DB_URI')

db_engine = create_engine(db_url)

session_args = {'autocommit': False, 'autoflush': False}

session_maker = sessionmaker(bind=db_engine, **session_args)


def enable_test_mode():
    """
    Creates & switchs to testing database
    """
    global db_url, db_engine, session_maker

    # Modify db url in adding _testing suffix to it
    test_db_url = '{}_testing'.format(db_url)
    db_name = test_db_url.split('/')[-1]

    conn = db_engine.connect()
    conn.connection.connection.set_isolation_level(0)

    try:
        # Create testing database
        conn.execute('DROP DATABASE IF EXISTS {}'.format(db_name))
        conn.execute('CREATE DATABASE {}'.format(db_name))
    except SQLAlchemyError as ex:
        logging.error('Could not create testing database. {}'.format(str(ex)))
        sys.exit(1)

    # Close current connection and dispose engine
    conn.close()
    db_engine.dispose()

    # Create new engine
    db_engine = create_engine(test_db_url)
    db_engine.execute("SELECT 1")

    session_maker = sessionmaker(bind=db_engine, **session_args)
