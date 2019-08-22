import logging

from esearch_api.db import db_engine, session_maker
from esearch_api.model import *

logging.basicConfig(level=logging.INFO)


def create_db():
    Base.metadata.create_all(bind=db_engine)
    logging.info("OK")


def create_data():
    session = session_maker()

    package1 = Package(1, 'Hobby')
    package1.price = 0
    package1.request_limit = 400
    package1.auto_approve = 1
    session.add(package1)

    package2 = Package(2, 'Standard')
    package2.price = 40
    package2.request_limit = 5000
    session.add(package2)

    package3 = Package(3, 'Plus')
    package3.price = 75
    package3.request_limit = 10000
    session.add(package3)

    package4 = Package(443, 'Unlimited')
    package4.list_flag = 0
    session.add(package4)

    session.commit()
    session.close()
    logging.info("OK")


if __name__ == "__main__":
    create_db()
    create_data()
