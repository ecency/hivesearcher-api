import logging

from esearch_api.db import db_engine, session_maker
from esearch_api.model import *
from esearch_api.constants import *

logging.basicConfig(level=logging.INFO)


def create_db():
    Base.metadata.create_all(bind=db_engine)
    logging.info("OK")


def create_data():
    session = session_maker()

    package1 = Package(PACKAGE_FREE, 'Free')
    package1.price = 0
    package1.request_limit = 3000
    session.add(package1)

    session.commit()
    session.close()
    logging.info("OK")


if __name__ == "__main__":
    create_db()
    create_data()
