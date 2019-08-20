import os
import logging

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

logging.basicConfig(level=logging.INFO)

db_url = os.environ.get('DB_URI')

db_engine = create_engine(db_url)

session_args = {'autocommit': False, 'autoflush': False}

session_maker = sessionmaker(bind=db_engine, **session_args)
