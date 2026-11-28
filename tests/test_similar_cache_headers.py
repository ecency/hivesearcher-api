"""Cache hints on /similar.

nginx caches /similar for a day. The endpoint lowers that with X-Accel-Expires:
0 for the ES error fallback, 600 for an empty result, no header otherwise.

Run from the repo root: PYTHONPATH=src python -m unittest discover tests
"""
import os
import unittest
from unittest import mock

# The app reads these at import; nothing connects to them in these tests.
os.environ.setdefault('DB_URI', 'sqlite://')
os.environ.setdefault('ES_URI', 'http://127.0.0.1:9200')
os.environ.setdefault('ES_INDEX', 'test_index')
os.environ.setdefault('ESYNC_URI', 'sqlite://')

import elasticsearch  # noqa: E402

from esearch_api.app import app  # noqa: E402
from esearch_api.endpoints import similar  # noqa: E402

PAYLOAD = {'author': 'alice', 'permlink': 'a-post', 'title': 'Hive', 'body': 'text', 'tags': ['hive']}


def es_response(hits):
    return {'took': 12, 'hits': {'total': {'value': len(hits)}, 'hits': hits}}


class SimilarCacheHeadersTest(unittest.TestCase):
    def setUp(self):
        # Skip API-key auth (it needs Postgres); the headers are set after it.
        patcher = mock.patch.object(similar.Similar, 'method_decorators', [])
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = app.test_client()

    def post(self):
        return self.client.post('/similar', json=PAYLOAD)

    def test_es_error_is_not_cached(self):
        err = elasticsearch.TransportError('connection failed')
        with mock.patch.object(similar.es, 'search', side_effect=err):
            res = self.post()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json(), {'took': 1, 'hits': 0, 'results': []})
        self.assertEqual(res.headers.get('X-Accel-Expires'), '0')

    def test_empty_result_is_cached_briefly(self):
        with mock.patch.object(similar.es, 'search', return_value=es_response([])):
            res = self.post()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()['results'], [])
        self.assertEqual(res.headers.get('X-Accel-Expires'), '600')

    def test_results_use_the_proxy_default(self):
        hit = {'_id': '1'}
        with mock.patch.object(similar.es, 'search', return_value=es_response([hit])), \
                mock.patch.object(similar, 'make_result', return_value={'id': 1}):
            res = self.post()
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()['results'], [{'id': 1}])
        self.assertEqual(res.get_json()['hits'], 1)
        self.assertNotIn('X-Accel-Expires', res.headers)


if __name__ == '__main__':
    unittest.main()
