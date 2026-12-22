#!/usr/bin/env python3
"""Build an iCalendar (.ics) feed of Beitar Jerusalem fixtures from FotMob.

* Source: the FotMob team page for team id 8173 (fixtures are embedded in it).
* Games whose date or kick-off time is still "TBD" are left out.
* Every event gets a reminder 2 days before kick-off.
* Standard library only, so it runs anywhere with Python 3.8+.

Usage: python3 generate_calendar.py [output.ics]
"""
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone

TEAM_ID = 8173
TEAM_URL = f"https://www.fotmob.com/teams/{TEAM_ID}/overview/beitar-jerusalem"
CAL_NAME = "Beitar Jerusalem"
MATCH_LENGTH = timedelta(hours=2)
ALERT = "-P2D"  # 2 days before kick-off
REFRESH = "PT6H"
COLOR_HEX = "#FFD700"  # yellow
COLOR_NAME = "gold"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def fetch_html(url, attempts=4):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # network errors, 403/5xx
            last = e
            time.sleep(2 ** i)
    raise SystemExit(f"Could not fetch {url}: {last}")


def extract_fixtures(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        raise SystemExit("FotMob page layout changed: __NEXT_DATA__ not found")
    data = json.loads(m.group(1))
    try:
        team = data["props"]["pageProps"]["fallback"][f"team-{TEAM_ID}"]
        return team["fixtures"]["allFixtures"]["fixtures"]
    except KeyError as e:
        raise SystemExit(f"FotMob page layout changed: missing {e}")


def has_kickoff_time(fx):
    st = fx.get("status", {})
    if st.get("matchDateTbd") or st.get("matchTimeTbd"):
        return False
    return bool(st.get("utcTime"))


def esc(text):
    return (
        str(text).replace("\\", "\\\\").replace(";", "\\;")
        .replace(",", "\\,").replace("\n", "\\n")
    )


def fold(line):
    """Fold to 75 octets per RFC 5545, never splitting a UTF-8 character."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    parts, cur, size = [], "", 0
    limit = 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if size + n > limit:
            parts.append(cur)
            cur, size, limit = "", 0, 74  # continuation lines start with a space
        cur += ch
        size += n
    parts.append(cur)
    return "\r\n ".join(parts)


def utc(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)


def fmt(dt):
    return dt.strftime("%Y%m%dT%H%M%SZ")


def build_event(fx):
    st = fx["status"]
    start = utc(st["utcTime"])
    home, away = fx["home"]["name"], fx["away"]["name"]
    t = fx.get("tournament", {})
    comp = t.get("name", "")
    desc = [comp] if comp else []
    if st.get("finished") and st.get("scoreStr"):
        desc.append(f"Final score: {home} {st['scoreStr']} {away}")
    if fx.get("pageUrl"):
        desc.append("https://www.fotmob.com" + fx["pageUrl"].split("#")[0])
    lines = [
        "BEGIN:VEVENT",
        f"UID:fotmob-{fx['id']}@beitar-jerusalem-calendar",
        # Stable DTSTAMP keeps the file byte-identical when nothing changed.
        f"DTSTAMP:{fmt(start)}",
        f"DTSTART:{fmt(start)}",
        f"DTEND:{fmt(start + MATCH_LENGTH)}",
        f"SUMMARY:{esc(f'{home} vs {away}')}",
        f"DESCRIPTION:{esc(chr(10).join(desc))}",
        "STATUS:CONFIRMED",
        "TRANSP:TRANSPARENT",
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{esc(f'In 2 days: {home} vs {away}')}",
        f"TRIGGER:{ALERT}",
        "END:VALARM",
        "END:VEVENT",
    ]
    return lines


def build_calendar(fixtures):
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//beitar-jerusalem-calendar//FotMob//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{CAL_NAME}",
        "X-WR-TIMEZONE:Asia/Jerusalem",
        # Colour hints: honoured by some clients (macOS, Google); iOS may ignore them.
        f"X-APPLE-CALENDAR-COLOR:{COLOR_HEX}",
        f"COLOR:{COLOR_NAME}",
        f"REFRESH-INTERVAL;VALUE=DURATION:{REFRESH}",
        f"X-PUBLISHED-TTL:{REFRESH}",
    ]
    for fx in sorted(fixtures, key=lambda f: f["status"]["utcTime"]):
        lines += build_event(fx)
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "beitar-jerusalem.ics"
    fixtures = extract_fixtures(fetch_html(TEAM_URL))
    kept = [f for f in fixtures if has_kickoff_time(f) and not f["status"].get("cancelled")]
    if not kept:
        # Never overwrite a good feed with an empty one.
        raise SystemExit("No fixtures with a kick-off time found; leaving feed untouched")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(build_calendar(kept))
    print(f"{len(kept)} events written to {out} "
          f"({len(fixtures) - len(kept)} hidden: no kick-off time or cancelled)")


if __name__ == "__main__":
    main()
