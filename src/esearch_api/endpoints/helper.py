import pytz
from dateutil import parser as date_parser
from collections import OrderedDict

from esearch_api.user_query_parser import UserQueryString


def query_validator(q):
    if q == '':
        raise ValueError('Query required')

    if len(q) > 100:
        raise ValueError('Query string too long! Max 50 characters.')

    parsed = UserQueryString(q)

    if len(parsed.tags) > 5:
        raise ValueError('Maximum 5 tags!')

    if parsed.type is not None and parsed.type not in ['post', 'comment']:
        raise ValueError('Type must be "comment" or "post"')

    if parsed.query_string == '':
        raise ValueError('Parsed query is empty!')

    return parsed


def make_result(doc):
    def format_date(str_date):
        return date_parser.parse(str_date).replace(tzinfo=pytz.utc).isoformat()

    source = doc['_source']

    title_marked = None
    body_marked = None

    if 'highlight' in doc:
        if 'title' in doc['highlight']:
            title_marked = doc['highlight']['title'][0]

        if 'body_sanitized' in doc['highlight']:
            body_marked = doc['highlight']['body_sanitized'][0]

    return OrderedDict([
        ('id', source['post_id']),
        ('author', source['author']),
        ('permlink', source['permlink']),
        ('category', source['category']),
        ('children', source['children']),
        ('author_rep', source['author_rep']),
        ('title', source['title']),
        ('title_marked', title_marked),
        ('body', source['body']),
        ('body_marked', body_marked),
        ('img_url', source['img_url']),
        ('payout', source['payout']),
        ('total_votes', source['total_votes']),
        ('up_votes', source['up_votes']),
        ('created_at', format_date(source['created_at'])),
        ('tags', source['tags']),
        ('app', source['app']),
        ('depth', source['depth'])
    ])
