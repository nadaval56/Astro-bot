#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
שורת התאריך (fix_date_line) – תמיד שורה אחת בדיוק.

ב-13.12.2026 המודל כתב את שורת התאריך מודגשת ("*13.12.2026 | ג׳ טבת*"),
התיקון לא זיהה אותה והוסיף שורה נכונה מעליה – נשלחו שתי שורות תאריך.
"""
from helpers import S, Results, freeze

CORRECT = "13.12.2026 | ג׳ טבת תשפ״ז"


def fixed(body: str) -> str:
    freeze("2026-12-13 15:52")
    payload = {"jdate": S.get_jewish_date_info()}
    return S.fix_date_line(body, payload)


def main() -> None:
    r = Results("📅 שורת תאריך – שורה אחת")

    cases = {
        "מודגשת": "צהריים טובים\n*13.12.2026 | ג׳ טבת תשפ״ז*\n\nגוף",
        "רגילה": "צהריים טובים\n13.12.2026 | ג׳ טבת תשפ״ז\n\nגוף",
        "תאריך שגוי": "צהריים טובים\n12.12.2026 | ב׳ טבת\n\nגוף",
        "חסרה": "צהריים טובים\n\nגוף",
        "מודגשת עם סימן כיווניות": "צהריים טובים\n‏*13.12.2026 | ג׳ טבת*\n\nגוף",
    }
    for name, body in cases.items():
        got = fixed(body)
        r.check(f"{name} – מופיעה פעם אחת", str(got.count("2026 |")), "1")
        r.check(f"{name} – השורה השנייה נכונה", got.split("\n")[1], CORRECT)

    once = fixed(cases["מודגשת"])
    r.check("הרצה כפולה לא משנה", fixed(once), once)
    r.done()


if __name__ == "__main__":
    main()
