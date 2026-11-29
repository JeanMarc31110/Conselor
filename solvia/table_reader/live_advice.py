"""Montants affichés par le client, partagés avec le décodeur de scène."""
from html import unescape
import math
import re


def _amount_bb(value):
    """Parse a displayed chip amount; shared with the Qt snapshot decoder."""
    if not isinstance(value, str):
        return None
    plain = unescape(re.sub(r"<[^>]+>", "", value)).replace(
        "{ref:table_amounts_in_bigblind_txt}", "BB").replace("\xa0", " ").strip()
    match = re.fullmatch(r"(\d+(?:[,.]\d+)?)\s*BB", plain)
    if not match:
        return None
    amount = float(match.group(1).replace(",", "."))
    return amount if math.isfinite(amount) else None
