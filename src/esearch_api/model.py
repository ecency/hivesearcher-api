from sqlalchemy import (Column, String, DateTime, Integer, BigInteger, SmallInteger, Index, UniqueConstraint, JSON,
                        Float, Date, ForeignKey)
from sqlalchemy.ext.declarative import declarative_base

from esearch_api.util import now_utc
from esearch_api.constants import *

__all__ = ['Package']

Base = declarative_base()


class Package(Base):
    __tablename__ = 'packages'

    id = Column('id', Integer, nullable=False, primary_key=True)

    name = Column('name', String, nullable=False)

    daily_limit = Column('daily_limit', SmallInteger)

    auto_approve = Column('auto_approve', SmallInteger, default=0, nullable=False)

    expires_in = Column('expires_in', SmallInteger, default=API_KEY_EXPIRES_IN, nullable=False)


class ApiKeys(Base):
    id = Column('id', Integer, nullable=False, primary_key=True)

    package = Column('package', BigInteger, ForeignKey('packages.id'), nullable=False)

    token = Column('token', String, nullable=False)

    created = Column('created', DateTime(timezone=True), nullable=False, default=now_utc)

    status = Column('approved', SmallInteger, default=0, nullable=False)


class ApiLog(Base):
    __tablename__ = 'api_logs'

    id = Column('id', BigInteger, nullable=False, primary_key=True)
