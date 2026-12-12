#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kiddush_levana.py – מודול קידוש לבנה דטרמיניסטי

לוגיקה: 4 הודעות בחודש בלבד (3 בתשרי/אב).
  1. ערב פתיחת אשכנזים         → אשכנזים ✅, ספרדים מליל X
  2. למחרת                     → אשכנזים ✅, ספרדים מליל X (תזכורת)
  3. ערב פתיחת ספרדים           → שניהם ✅
  4. הלילה האחרון               → הזדמנות אחרונה!

עיקרון: "הלילה" = הערב של today.
  ליל X (עברי) מתחיל בערב X-1 (לועזי) — אלא אם הפתיחה כבר בערב.
  באב (מוצאי ט"ב 21:00) ובתשרי (מוצאי יו"כ 20:30) — לא מזיזים.
"""

import json
from datetime import datetime, timedelta, date
from pathlib import Path
from typing import Optional
import pytz

ISRAEL_TZ = pytz.timezone("Asia/Jerusalem")

_CALENDAR_FILE = Path(__file__).parent / "kiddush_levana.json"
_CALENDAR = None


def _load_calendar() -> list[dict]:
    global _CALENDAR
    if _CALENDAR is None:
        with open(_CALENDAR_FILE, "r", encoding="utf-8") as f:
            _CALENDAR = json.load(f)["months"]
    return _CALENDAR


def _parse_dt(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=ISRAEL_TZ)


def _parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def _evening_of(dt: datetime) -> date:
    """
    מחזיר את התאריך הלועזי שבערבו מתחיל הלילה הראשון שאחרי הפתיחה.
    פתיחה לפני עלות השחר (< 05:00) נופלת בתוך הלילה שהתחיל אתמול בערב.
    כל פתיחה אחרת – הלילה הראשון הוא ערב אותו יום.

    (סף קודם של 20:00 הקדים לילה שלם כל פתיחה ביום: פתיחה בשבת 12.12.2026
    בשעה 17:11 הוכרזה כ"הלילה" כבר ביום שישי – בליל שבת, לפני הפתיחה.)
    """
    if dt.hour < 5:
        return dt.date() - timedelta(days=1)
    return dt.date()


def _no_kl_night(d: date) -> Optional[str]:
    """האם בערב d נכנסת שבת או יו"ט – אז לא מקדשים את הלבנה באותו לילה.

    מחזיר "שבת"/"החג" כשאסור, אחרת None.
    """
    if d.weekday() == 4:
        return "שבת"
    from pyluach import dates as pdates
    night_h = pdates.HebrewDate.from_pydate(d) + 1
    if night_h.festival(israel=True, include_working_days=False):
        return "החג"
    return None


def _find_entry(today: date) -> Optional[dict]:
    for e in _load_calendar():
        ash_eve = _evening_of(_parse_dt(e["ashkenaz_open"]))
        last = _parse_date(e["last_night"])
        if ash_eve <= today <= last:
            return e
    return None


def get_kiddush_levana_text(now: Optional[datetime] = None) -> Optional[str]:
    if now is None:
        now = datetime.now(ISRAEL_TZ)

    today = now.date()
    blocked = _no_kl_night(today)
    text = _text_for_evening(today)
    if blocked:
        # ליל שבת/חג: מה שהיה נאמר "הלילה" עובר למוצאי שבת/החג
        if text:
            text = text.replace("אפשר לומר הלילה", f"אפשר ממוצאי {blocked} (לא בליל {blocked})")
        return text
    if text is None and _no_kl_night(today - timedelta(days=1)):
        # מוצאי שבת/חג: ההודעה שנדחתה מאתמול
        text = _text_for_evening(today - timedelta(days=1))
    return text


def _text_for_evening(today: date) -> Optional[str]:
    entry = _find_entry(today)
    if entry is None:
        return None

    ash_evening = _evening_of(_parse_dt(entry["ashkenaz_open"]))
    sep_evening = _evening_of(_parse_dt(entry["sephardic_open"]))
    last_date   = _parse_date(entry["last_night"])
    # הלילה האחרון שבו באמת אפשר לברך – לא ליל שבת/חג
    while last_date > ash_evening and _no_kl_night(last_date):
        last_date -= timedelta(days=1)

    sep_display = _parse_dt(entry["sephardic_open"]).date()
    sep_night   = f"ליל {sep_display.strftime('%d/%m')}"

    # ── הודעה 3: הלילה האחרון (עדיפות עליונה) ──
    if today == last_date:
        return (
            "*קידוש לבנה / ברכת הלבנה:*\n"
            "*שימו לב!* – הלילה הזדמנות אחרונה!"
        )

    # ── הודעה 2: ספרדים נפתחים ──
    if today == sep_evening:
        return (
            "*קידוש לבנה / ברכת הלבנה:*\n"
            "אשכנזים וספרדים – אפשר לומר הלילה ✅"
        )

    # ── הודעה 1: אשכנזים (ערב פתיחה + למחרת) ──
    if today == ash_evening or today == ash_evening + timedelta(days=1):
        # תשרי/אב: ספרדים פתוחים באותו זמן → הודעה 2
        if sep_evening <= today:
            return (
                "*קידוש לבנה / ברכת הלבנה:*\n"
                "אשכנזים וספרדים – אפשר לומר הלילה ✅"
            )
        return (
            "*קידוש לבנה / ברכת הלבנה:*\n"
            f"*אשכנזים* – אפשר לומר הלילה ✅\n"
            f"*ספרדים* – החל מ{sep_night}"
        )

    return None


if __name__ == "__main__":
    now = datetime.now(ISRAEL_TZ)
    print(f"עכשיו: {now.strftime('%d/%m/%Y %H:%M')}\n")
    text = get_kiddush_levana_text(now)
    print(text if text else "(שתיקה)")
