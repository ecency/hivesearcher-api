import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from xonfig import get_option

logging.basicConfig(level=logging.INFO)

db_url = get_option('DB', 'URI')

db_engine = create_engine(db_url)

session_args = {'autocommit': False, 'autoflush': False}

session_maker = sessionmaker(bind=db_engine, **session_args)
