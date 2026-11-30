"""Identify official-index leads for human review, without changing data."""

import datetime as dt
import re


CORRECTION = re.compile(r'更正|订正|修正|修订|勘误|纠错|纠正|补充说明|补充公告')
HEALTH = r'(?:卫生健康|卫生计生|卫生)'
BULLETIN = rf'{HEALTH}(?:事业发展)?统计公报'
NATIONAL = rf'(?:我国|全国|中国){BULLETIN}'


def _compact(value):
    if not isinstance(value, str):
        raise ValueError('Notice title and text must be strings')
    return re.sub(r'\s+', '', value)


def candidate_title(title):
    """Select titles worth reading; a generic correction title is only a lead."""
    value = _compact(title)
    if not value or len(value) > 300:
        return False
    return bool(re.search(BULLETIN, value) or CORRECTION.search(value))


def identify_notice(title, text):
    """Return (classification, year): national, possible, or unrelated.

    A possible lead is retained for manual review; it is not a confirmed
    national bulletin or evidence of a revision. A year is returned only when
    directly attached to a bulletin reference, never from a publication date.
    """
    heading = _compact(title)
    body = _compact(text)
    combined = heading + '。' + body
    if re.search(r'[\u4e00-\u9fff]{2,10}(?:省|市|自治区|特别行政区)' + BULLETIN, heading) and not re.search(NATIONAL, heading):
        return 'unrelated', None
    if re.search(NATIONAL, combined):
        classification = 'national'
    elif re.search(BULLETIN, combined):
        classification = 'possible'
    elif CORRECTION.search(heading) and '公报' in combined:
        classification = 'possible'
    else:
        return 'unrelated', None

    # Year must directly precede a reference, including the shorthand 公报.
    # Do not infer a statistics year from the page's release date.
    years = {int(year) for year in re.findall(rf'(20\d{{2}})年[《「]?(?:我国|全国|中国)?(?:{BULLETIN}|公报)', combined)}
    years = {year for year in years if 2000 <= year <= dt.datetime.now(dt.timezone.utc).year}
    return classification, next(iter(years)) if len(years) == 1 else None
