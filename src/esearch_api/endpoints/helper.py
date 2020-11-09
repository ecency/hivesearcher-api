import json
import math


def name_from_json(json_metadata):
    try:
        js = json.loads(json_metadata)
    except BaseException:
        return ""

    if "profile" in js and "name" in js["profile"]:
        return js["profile"]["name"]

    return ""


def reputation_to_score(rep):
    """
    Copied from beem
    Converts the account reputation value into the reputation score
    """
    if isinstance(rep, str):
        rep = int(rep)

    if rep == 0:
        return 25.0
    score = max([math.log10(abs(rep)) - 9, 0])
    if rep < 0:
        score *= -1
    score = (score * 9.0) + 25.0
    return score
