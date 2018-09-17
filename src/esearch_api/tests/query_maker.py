import unittest

from esearch_api.query_maker import make_query_body
from esearch_api.user_query_parser import UserQueryString


class QueryMakerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maxDiff = None

    def test_query_maker_01(self):
        """
        Simple query
        """
        user_query = UserQueryString('lorem ipsum')

        expected = {
            "query": {
                "bool": {
                    "must": {
                        "query_string": {
                            "fields": [
                                "searchable"
                            ],
                            "default_operator": "AND",
                            "allow_leading_wildcard": "false",
                            "query": "lorem ipsum"
                        }
                    },
                    "filter": {
                        "bool": {}
                    }
                }
            },
            "highlight": {
                "post_tags": [
                    "</mark>"
                ],
                "require_field_match": "false",
                "fields": [
                    {
                        "title": {
                            "number_of_fragments": 1,
                            "fragment_size": 100
                        }
                    },
                    {
                        "body_sanitized": {
                            "number_of_fragments": 1,
                            "fragment_size": 200
                        }
                    }
                ],
                "pre_tags": [
                    "<mark>"
                ]
            },
            "sort": {},
            "size": 20
        }

        res = make_query_body(user_query, 'relevance')
        self.assertEqual(res, expected)

    def test_query_maker_02(self):
        """
        Query with author
        """

        user_query = UserQueryString('lorem ipsum author:good-karma')

        expected = {
            "query": {
                "bool": {
                    "filter": {
                        "bool": {
                            "must": [
                                [
                                    {
                                        "term": {
                                            "author": "good-karma"
                                        }
                                    }
                                ]
                            ]
                        }
                    },
                    "must": {
                        "query_string": {
                            "fields": [
                                "searchable"
                            ],
                            "query": "lorem ipsum",
                            "allow_leading_wildcard": "false",
                            "default_operator": "AND"
                        }
                    }
                }
            },
            "highlight": {
                "fields": [
                    {
                        "title": {
                            "fragment_size": 100,
                            "number_of_fragments": 1
                        }
                    },
                    {
                        "body_sanitized": {
                            "fragment_size": 200,
                            "number_of_fragments": 1
                        }
                    }
                ],
                "require_field_match": "false",
                "post_tags": [
                    "</mark>"
                ],
                "pre_tags": [
                    "<mark>"
                ]
            },
            "sort": {},
            "size": 20
        }

        res = make_query_body(user_query, 'relevance')
        self.assertEqual(res, expected)

    def test_query_maker_03(self):
        """
        Query with author and tags
        """

        user_query = UserQueryString('lorem ipsum author:good-karma tag:esteem tag:surfer')

        expected = {
            "query": {
                "bool": {
                    "filter": {
                        "bool": {
                            "must": [
                                [
                                    {
                                        "term": {
                                            "tags": "esteem"
                                        }
                                    },
                                    {
                                        "term": {
                                            "tags": "surfer"
                                        }
                                    },
                                    {
                                        "term": {
                                            "author": "good-karma"
                                        }
                                    }
                                ]
                            ]
                        }
                    },
                    "must": {
                        "query_string": {
                            "fields": [
                                "searchable"
                            ],
                            "query": "lorem ipsum",
                            "allow_leading_wildcard": "false",
                            "default_operator": "AND"
                        }
                    }
                }
            },
            "highlight": {
                "fields": [
                    {
                        "title": {
                            "fragment_size": 100,
                            "number_of_fragments": 1
                        }
                    },
                    {
                        "body_sanitized": {
                            "fragment_size": 200,
                            "number_of_fragments": 1
                        }
                    }
                ],
                "require_field_match": "false",
                "post_tags": [
                    "</mark>"
                ],
                "pre_tags": [
                    "<mark>"
                ]
            },
            "sort": {},
            "size": 20
        }

        res = make_query_body(user_query, 'relevance')
        self.assertEqual(res, expected)

    def test_query_maker_04(self):
        """
        Query with author, tags, type filters and popularity sort
        """

        user_query = UserQueryString('lorem ipsum author:good-karma tag:esteem tag:surfer type:post')

        expected = {
            "query": {
                "bool": {
                    "filter": {
                        "bool": {
                            "must": [
                                [
                                    {'range': {'depth': {'lte': 0}}},
                                    {
                                        "term": {
                                            "tags": "esteem"
                                        }
                                    },
                                    {
                                        "term": {
                                            "tags": "surfer"
                                        }
                                    },
                                    {
                                        "term": {
                                            "author": "good-karma"
                                        }
                                    }
                                ]
                            ]
                        }
                    },
                    "must": {
                        "query_string": {
                            "fields": [
                                "searchable"
                            ],
                            "query": "lorem ipsum",
                            "allow_leading_wildcard": "false",
                            "default_operator": "AND"
                        }
                    }
                }
            },
            "highlight": {
                "fields": [
                    {
                        "title": {
                            "fragment_size": 100,
                            "number_of_fragments": 1
                        }
                    },
                    {
                        "body_sanitized": {
                            "fragment_size": 200,
                            "number_of_fragments": 1
                        }
                    }
                ],
                "require_field_match": "false",
                "post_tags": [
                    "</mark>"
                ],
                "pre_tags": [
                    "<mark>"
                ]
            },
            "sort": [
                {"payout": {"order": "desc"}},
                {"up_votes": {"order": "desc"}},
                {"children": {"order": "desc"}},
                {"author_rep": {"order": "desc"}}
            ],
            "size": 20
        }

        res = make_query_body(user_query, 'popularity')
        self.assertEqual(res, expected)

    def test_query_maker_05(self):
        """
        Query with type
        """
        user_query = UserQueryString('* type:comment')

        expected = {
            "query": {
                "bool": {
                    "filter": {
                        "bool": {
                            "must": [
                                [
                                    {'range': {'depth': {'gte': 1}}}
                                ]
                            ]
                        }
                    },
                    "must": {
                        "query_string": {
                            "fields": [
                                "searchable"
                            ],
                            "query": "*",
                            "allow_leading_wildcard": "false",
                            "default_operator": "AND"
                        }
                    }
                }
            },
            "highlight": {
                "fields": [
                    {
                        "title": {
                            "fragment_size": 100,
                            "number_of_fragments": 1
                        }
                    },
                    {
                        "body_sanitized": {
                            "fragment_size": 200,
                            "number_of_fragments": 1
                        }
                    }
                ],
                "require_field_match": "false",
                "post_tags": [
                    "</mark>"
                ],
                "pre_tags": [
                    "<mark>"
                ]
            },
            "sort": {
                "created_at": {
                    "order": "desc"
                }
            },
            "size": 20
        }

        res = make_query_body(user_query, 'newest')
        self.assertEqual(res, expected)
