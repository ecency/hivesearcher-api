import json
import unittest

from esearch_api.app import app
from esearch_api.db_tool import create_db, create_data, drop_db
from esearch_api.db import session_maker
from esearch_api.model import ApiKey
from esearch_api.constants import *


class ApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.testing = True

        drop_db(False)
        create_db()
        create_data()

        cls.app = app.test_client()
        cls.auth_token = 'ASECRETKEY'

        cls.db_session = session_maker()

        key = ApiKey()
        key.package_id = 1  # Free package
        key.secret = cls.auth_token
        key.status = API_KEY_STATUS_ON
        cls.db_session.add(key)
        cls.db_session.commit()

    def test_00(self):
        """
        Should raise 400. Requires auth.
        """
        rv = self.app.post('/search',
                           data=json.dumps(dict(q='lorem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_01(self):
        """
        Should raise 401. Wrong token sent.
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization='123132oeoo'),
                           data=json.dumps(dict(q='lorem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 401)

    def test_02(self):
        """
        Should raise 400. Empty query sent.
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_03(self):
        """
        Should raise 400. Query will be empty after parse.
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='author:talhasch tag:esteem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_04(self):
        """
        Should raise 400. Query will be empty after parse.
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='author:talhasch tag:esteem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_05(self):
        """
        Should raise 400. Invalid sort
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem', sort='foo')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_06(self):
        """
        Should raise 400. Long query
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='l' * 101)),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_07(self):
        """
        Should raise 400. Wrong type
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem type:foo')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_08(self):
        """
        Should raise 400. Too much tags
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem tag:lorem,foo,bar,baz,gaz tag:lolo')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_09(self):
        """
        Scroll test
        """
        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='my author:dunsky tag:esteem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)

        rv_json = json.loads(rv.data.decode('utf-8'))

        scroll_id = rv_json['scroll_id']
        first_id = rv_json['results'][0]['id']

        rv = self.app.post('/search',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='my author:dunsky tag:esteem', scroll_id=scroll_id)),
                           content_type='application/json')

        rv_json = json.loads(rv.data.decode('utf-8'))
        first_id_2 = rv_json['results'][0]['id']

        self.assertNotEqual(first_id, first_id_2)

    def test_10(self):
        """
        Paged search.
        """
        rv = self.app.post('/search-paged',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))

        self.assertEqual('hits' in rv_json, True)

    def test_11(self):
        """
        Paged search. Should raise 400. Invalid page
        """
        rv = self.app.post('/search-paged',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem', page=12)),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)

    def test_12(self):
        """
        Stats endpoint test
        """
        rv = self.app.get('/stats',
                          headers=dict(Authorization=self.auth_token),
                          content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))
        self.assertEqual(type(rv_json['hits']), int)

    def test_13(self):
        """
        State endpoint test
        """
        rv = self.app.get('/state',
                          headers=dict(Authorization=self.auth_token),
                          content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))
        self.assertEqual(rv_json['request_count'], 11)
        self.assertEqual(rv_json['request_limit'], 200)
        self.assertEqual(rv_json['key_expires'] is None, True)

    def test_14(self):
        """
        Search follower
        """
        rv = self.app.post('/search-follower/talhasch',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))
        self.assertEqual(type(rv_json), list)

    def test_15(self):
        """
        Search following
        """
        rv = self.app.post('/search-following/talhasch',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))
        self.assertEqual(type(rv_json), list)

    def test_16(self):
        """
        Search path
        """
        rv = self.app.post('/search-path',
                           headers=dict(Authorization=self.auth_token),
                           data=json.dumps(dict(q='lorem/ipsum')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))
        self.assertEqual(type(rv_json), list)

    def test_17(self):
        """
        State endpoint test
        """
        rv = self.app.get('/state',
                          headers=dict(Authorization=self.auth_token),
                          content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))
        self.assertEqual(rv_json['request_count'], 14)
        self.assertEqual(rv_json['request_limit'], 200)

    def test_18(self):
        """
        Generate api key test
        Create api key for free package
        """

        rv = self.app.post('/gen_key',
                           data=json.dumps(dict(p=1, u='user1')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))

        self.assertEqual(rv_json['payment_key'] is None, True)

        # api key should be working
        rv = self.app.post('/search',
                           headers=dict(Authorization=rv_json['api_key']),
                           data=json.dumps(dict(q='hello')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)

        key_obj = self.db_session.query(ApiKey).filter(ApiKey.secret == rv_json['api_key']).first()
        self.assertEqual(key_obj.expires is None, True)
        self.assertEqual(key_obj.payment_key is None, True)

    def test_19(self):
        """
        Generate api key test
        Create api key for standard package
        """

        rv = self.app.post('/gen_key',
                           data=json.dumps(dict(p=2, u='user2')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))

        self.assertEqual(rv_json['payment_key'] is not None, True)

        # api key should not be working
        rv = self.app.post('/search',
                           headers=dict(Authorization=rv_json['api_key']),
                           data=json.dumps(dict(q='hello')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 401)

        key_obj = self.db_session.query(ApiKey).filter(ApiKey.secret == rv_json['api_key']).first()
        self.assertEqual(key_obj.expires is not None, True)
        self.assertEqual(key_obj.payment_key is not None, True)

    def test_20(self):
        """
        Packages
        """

        rv = self.app.get('/packages',
                          content_type='application/json')

        self.assertEqual(rv.status_code, 200)
        rv_json = json.loads(rv.data.decode('utf-8'))

        self.assertEqual(type(rv_json), list)

    def test_21(self):
        """
        There can be only one active api key per user for free package
        """

        rv = self.app.post('/gen_key',
                           data=json.dumps(dict(p=1, u='user1')),
                           content_type='application/json')

        self.assertEqual(rv.status_code, 400)
        rv_json = json.loads(rv.data.decode('utf-8'))

        print(rv_json)
