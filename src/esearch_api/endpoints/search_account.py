# esearch_api/endpoints/search_account.py

from typing import List, Iterable
from flask_restful import Resource, reqparse
from sqlalchemy import and_, func
from datetime import timedelta, datetime

from esearch_api.auth import authenticate
from esearch_api.db import session_maker
from esearch_api.endpoints.helper import reputation_to_score
from esearch_api.model import AccountCache

# RPC + profile helpers you added earlier
from esearch_api.rpc import lookup_accounts, get_accounts
from esearch_api.profile import extract_profile  # extracts {name, about} from posting/json_metadata


def chunked(items: List[str], size: int) -> Iterable[List[str]]:
    buf = []
    for x in items:
        buf.append(x)
        if len(buf) >= size:
            yield buf
            buf = []
    if buf:
        yield buf


class SearchAccount(Resource):
    method_decorators = [authenticate]

    def post(self):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', location=['json'])
        parser.add_argument('limit', type=int, choices=(5, 10, 20, 40), default=20, location=['json'])
        parser.add_argument('random', type=int, choices=(0, 1), default=1, location=['json'])
        args = parser.parse_args()

        q = args['q']
        limit = args['limit']
        want_random = args['random']

        # ------- Query path: use RPC prefix search + hydrate -------
        if q:
            # 1) lookup names by prefix (cap sizes to be sane)
            try:
                names = lookup_accounts(q, 1000) or []
            except Exception:
                names = []
            # Dedup & cap
            seen = set()
            names_uniq = []
            for n in names:
                if n and n not in seen:
                    seen.add(n)
                    names_uniq.append(n)
            names_uniq = names_uniq[:500]

            # 2) hydrate accounts in batches
            accs = []
            for batch in chunked(names_uniq, 100):
                try:
                    res = get_accounts(batch) or []
                    accs.extend(res)
                except Exception:
                    # skip failed batch; keep going
                    continue

            # 3) filter + shape + score
            rows = []
            for acc in accs:
                prof = extract_profile(acc)
                if not (prof.get("name") or prof.get("about")):
                    continue

                # reputation_to_score already accepts str or int
                rep_raw = acc.get('reputation', 0)
                rep_score = float(f"{reputation_to_score(rep_raw):.2f}")

                # ISO timestamps from RPC sort correctly as strings
                last_activity = acc.get('last_post') or acc.get('last_vote_time') or ""

                rows.append({
                    'name': acc.get('name', ''),
                    'full_name': prof.get('name') or '',
                    'about': prof.get('about') or '',
                    'reputation': rep_score,
                    'last_activity': last_activity,  # used only for sorting, removed from response
                })

            # 4) rank by reputation desc, then recent activity, then name
            rows.sort(key=lambda x: (x['reputation'], x['last_activity'], x['name']), reverse=True)

            # 5) trim & drop helper field
            out = [{
                'name': r['name'],
                'full_name': r['full_name'],
                'about': r['about'],
                'reputation': r['reputation'],
            } for r in rows[:limit]]

            return out

        # ------- Fallback path: random recent from local AccountCache -------
        session = session_maker()
        try:
            min_date = datetime.utcnow() - timedelta(days=30)
            q_ = (session.query(AccountCache)
                  .filter(AccountCache.updated > min_date)
                  .filter(AccountCache.about != '')
                  .filter(AccountCache.full_name != ''))

            if want_random:
                q_ = q_.order_by(func.random())
            else:
                # deterministic fallback when random=0
                q_ = q_.order_by(AccountCache.updated.desc())

            rows = q_.limit(limit).all()

            return [{
                'name': x.name,
                'full_name': x.full_name,
                'about': x.about,
                'reputation': float(f"{reputation_to_score(x.reputation):.2f}")
            } for x in rows]
        finally:
            session.close()
