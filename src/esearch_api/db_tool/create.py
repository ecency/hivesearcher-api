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

    package1 = Package(PACKAGE_FREE, 'Tester')
    package1.price = 0
    package1.request_limit = 200
    session.add(package1)

    package2 = Package(2, 'Standard')
    package2.price = 20
    package2.request_limit = 1000
    session.add(package2)

    package3 = Package(3, 'Medium')
    package3.price = 40
    package3.request_limit = 3000
    session.add(package3)

    package4 = Package(4, 'Plus')
    package4.price = 80
    package4.request_limit = 10000
    session.add(package4)

    package5 = Package(PACKAGE_UNLIMITED, 'Unlimited')
    package5.list_flag = 0
    session.add(package5)

    session.commit()
    session.close()
    logging.info("OK")


if __name__ == "__main__":
    create_db()
    create_data()
