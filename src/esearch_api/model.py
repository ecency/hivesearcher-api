from sqlalchemy import (Column, String, DateTime, Integer, BigInteger, SmallInteger, ForeignKey, Index)
from sqlalchemy.ext.declarative import declarative_base

from esearch_api.constants import *
from esearch_api.util import now_utc

__all__ = ['Base', 'Package', 'ApiKey', 'ApiLog']

Base = declarative_base()


class Package(Base):
    __tablename__ = 'packages'

    id = Column('id', Integer, nullable=False, primary_key=True)

    name = Column('name', String, nullable=False)

    daily_limit = Column('daily_limit', SmallInteger)

    auto_approve = Column('auto_approve', SmallInteger, default=0, nullable=False)

    expires_in = Column('expires_in', SmallInteger, default=API_KEY_EXPIRES, nullable=False)


class ApiKey(Base):
    __tablename__ = 'api_keys'

    id = Column('id', Integer, nullable=False, primary_key=True)

    package = Column('package', BigInteger, ForeignKey('packages.id'), nullable=False)

    token = Column('token', String, nullable=False)

    status = Column('approved', SmallInteger, default=API_KEY_STATUS_NEW, nullable=False)

    created = Column('created', DateTime(timezone=True), nullable=False, default=now_utc)

    expires = Column('expires', DateTime(timezone=True), nullable=False)


class ApiLog(Base):
    __tablename__ = 'api_logs'

    id = Column('id', BigInteger, nullable=False, primary_key=True)

    api_key = Column('api_key', BigInteger, ForeignKey('api_keys.id'), nullable=False)

    query = Column('query', String, nullable=False)

    created = Column('created', DateTime(timezone=True), nullable=False, default=now_utc)


Index('ix_api_logs_01', ApiLog.api_key)
