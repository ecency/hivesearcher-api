RESULT_PAGE_SIZE = 40
SCROLL_LIFETIME = '30s'

# Relevance-sort recency decay (see query_maker._RELEVANCE_RECENCY).
# A gentle, multi-year exponential decay layered on top of the BM25 x payout
# relevance score. Its only purpose is to stop Hive's 2016-2018 reward-era
# posts -- whose inflated payouts dominate ln2p(payout) -- from monopolising
# all-time relevance results. It is deliberately far softer than the
# popularity sort's 30-day Gaussian: posts in the last OFFSET get no penalty,
# and the score only halves ~SCALE past that, so strong older matches stay
# findable instead of being buried. Tune here, not in code.
RELEVANCE_RECENCY_OFFSET = '90d'    # full weight for the most recent 90 days
RELEVANCE_RECENCY_SCALE = '730d'    # ~2y: score halves ~2y past the offset
RELEVANCE_RECENCY_DECAY = 0.5

API_KEY_STATUS_NEW = 1
API_KEY_STATUS_ON = 2
API_KEY_STATUS_EXPIRED = 3
API_KEY_STATUS_OFF = 4

PACKAGE_FREE = 1
PACKAGE_UNLIMITED = 443
