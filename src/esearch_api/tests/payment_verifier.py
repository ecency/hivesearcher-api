import unittest
import json

from esearch_api.app import app
from esearch_api.db import session_maker
from unittest.mock import patch
from esearch_api.payment_verifier import verifier
from esearch_api.util import now_utc
from esearch_api.model import ApiKey
from esearch_api.constants import *


class PaymentVerifierTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.testing = True

        cls.app = app.test_client()
        cls.db_session = session_maker()
        cls.api_key = None

    @patch('esearch_api.payment_verifier.get_transfers')
    def test_00(self, mocked):
        """
        Generate api key test (standard package)
        """

        mocked.return_value = {
            'id': 12332,
            'amount': '20.000 SBD',
            'timestamp': now_utc()
        }

        rv = self.app.post('/gen_key',
                           data=json.dumps(dict(p=2, u='user33')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))

        self.assertEqual(rv_json['payment_key'] is not None, True)

        api_key = rv_json['api_key']

        # api key should not be working
        rv = self.app.post('/search',
                           headers=dict(Authorization=rv_json['api_key']),
                           data=json.dumps(dict(q='hello')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 401)

        # verify payment
        verifier()

        key_obj = self.db_session.query(ApiKey).filter(ApiKey.secret == api_key).first()
        self.assertEqual(key_obj.status, API_KEY_STATUS_ON)
        self.assertEqual(key_obj.last_payment_id, 12332)

        # api key should be working
        rv = self.app.post('/search',
                           headers=dict(Authorization=rv_json['api_key']),
                           data=json.dumps(dict(q='hello')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)

        # run verifier again
        verifier()

        key_obj = self.db_session.query(ApiKey).filter(ApiKey.secret == api_key).first()
        self.assertEqual(key_obj.total_payments, 1)

    @patch('esearch_api.payment_verifier.get_transfers')
    def test_01(self, mocked):
        """
        Generate api key test (medium package)
        """

        mocked.return_value = None

        rv = self.app.post('/gen_key',
                           data=json.dumps(dict(p=3, u='user44')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))

        self.assertEqual(rv_json['payment_key'] is not None, True)

        self.api_key = rv_json['api_key']

        # api key should not be working
        rv = self.app.post('/search',
                           headers=dict(Authorization=rv_json['api_key']),
                           data=json.dumps(dict(q='hello')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 401)

        # verify payment
        verifier()

        # api key still should not be working
        rv = self.app.post('/search',
                           headers=dict(Authorization=rv_json['api_key']),
                           data=json.dumps(dict(q='hello')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 401)
