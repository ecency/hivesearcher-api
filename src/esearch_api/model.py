from sqlalchemy import (Column, String, DateTime, Date, Integer, BigInteger, SmallInteger, JSON, ForeignKey, Index,
                        UniqueConstraint)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import backref, relationship

from esearch_api.constants import *
from esearch_api.helper import gen_api_key_secret
from esearch_api.util import now_utc, now_utc_date

__all__ = ['Base', 'Package', 'ApiKey', 'RequestLog', 'AccountCache', 'TagCache']

Base = declarative_base()


class Package(Base):
    __tablename__ = 'packages'

    id = Column('id', Integer, nullable=False, primary_key=True)

    name = Column('name', String, nullable=False)

    price = Column('price', Integer)

    request_limit = Column('request_limit', SmallInteger)

    list_flag = Column('list_flag', SmallInteger, default=1)

    def __init__(self, p_id, name):
        self.id = p_id
        self.name = name

    def __repr__(self):
        return self.name


class ApiKey(Base):
    __tablename__ = 'api_keys'

    id = Column('id', Integer, nullable=False, primary_key=True)

    package_id = Column('package', BigInteger, ForeignKey('packages.id'), nullable=False)

    package = relationship(Package, backref=backref('Package'))

    label = Column('label', String)

    secret = Column('secret', String, nullable=False, default=gen_api_key_secret)

    status = Column('status', SmallInteger, default=API_KEY_STATUS_NEW, nullable=False)

    created = Column('created', DateTime(timezone=True), nullable=False, default=now_utc)

    expires = Column('expires', DateTime(timezone=True))

    last_seen = Column('last_seen', DateTime(timezone=True))

    payment_key = Column('payment_key', String)

    last_payment = Column('last_payment', DateTime(timezone=True))

    last_payment_id = Column('last_payment_id', Integer)

    total_payments = Column('total_payments', Integer, nullable=False, default=0)


UniqueConstraint(ApiKey.secret, name='uix_api_keys_01')
UniqueConstraint(ApiKey.payment_key, name='uix_api_keys_02')


class RequestLog(Base):
    __tablename__ = 'request_logs'

    id = Column('id', BigInteger, nullable=False, primary_key=True)

    api_key = Column('api_key', BigInteger, ForeignKey('api_keys.id'), nullable=False)

    path = Column('path', String, nullable=False)

    json = Column('json', JSON)

    date = Column('date', Date, nullable=False, default=now_utc_date)

    datetime = Column('datetime', DateTime(timezone=True), nullable=False, default=now_utc)


Index('ix_request_logs_01', RequestLog.api_key, RequestLog.date.asc())


class AccountCache(Base):
    __tablename__ = 'account_cache'

    name = Column('name', String, nullable=False, primary_key=True)

    full_name = Column('full_name', String, nullable=False)

    about = Column('about', String, nullable=False)

    reputation = Column('reputation', BigInteger, nullable=False)

    updated = Column('updated', DateTime(timezone=True), nullable=False, default=now_utc)

    created = Column('created', DateTime(timezone=True), nullable=False, default=now_utc)


class TagCache(Base):
    __tablename__ = 'tag_cache'

    tag = Column('tag', String, nullable=False, primary_key=True)

    repeat = Column('repeat', Integer, nullable=False)

    created = Column('created', DateTime(timezone=True), nullable=False, default=now_utc)
