"""Checks a careful German recruiter, or a careful friend, would make before the CV goes out.

Three levels: `fix` (something is missing or wrong), `consider` (common advice that usually helps,
your call), `info` (worth knowing). The AGG notes are information, not judgement: photo, date of
birth and nationality are voluntary, and including them is a personal decision.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .profile import Entry, Month, Profile, newest_first

FIX, CONSIDER, INFO = "fix", "consider", "info"
LEVELS = (FIX, CONSIDER, INFO)


@dataclass(frozen=True)
class Note:
    code: str
    level: str
    where: str
    message: str  # English


GAP_MONTHS = 3  # gaps of more than three months are worth a line
PLACEHOLDER = re.compile(r"\b(?:TODO|TBD|lorem ipsum|xxx+)\b|\[[^\]]*\]|\{\{.*?\}\}", re.I)
WEAK_START = re.compile(r"^(?:verantwortlich für|zuständig für|mithilfe bei|unterstützung bei|responsible for|"
                        r"helped|assisted with|worked on|duties included|tasks included)\b", re.I)
NUMBER = re.compile(r"\d|\b(?:zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|hundert|tausend|"
                    r"two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|hundred|thousand|dozen)\b", re.I)


def today_month() -> Month:
    t = date.today()
    return Month(t.year, t.month)


def _gaps(entries: list[Entry], now: Month) -> list[tuple[Month, Month]]:
    """Periods of more than GAP_MONTHS covered by no entry, between the first start and now."""
    spans = sorted((e.start.index, (e.end or now).index) for e in entries)
    gaps, covered_to = [], None
    for s, e in spans:
        if covered_to is not None and s - covered_to - 1 > GAP_MONTHS:
            gaps.append((covered_to + 1, s - 1))
        covered_to = e if covered_to is None else max(covered_to, e)
    if covered_to is not None and now.index - covered_to > GAP_MONTHS:
        gaps.append((covered_to + 1, now.index))
    return [(Month(a // 12, a % 12 + 1), Month(b // 12, b % 12 + 1)) for a, b in gaps]


def _lines(text: str, width: int) -> int:
    return max(1, -(-len(text) // width)) if text else 0


def estimated_pages(p: Profile) -> float:
    """Pages of the bundled A4 layout, from a line count calibrated against the rendered page
    (about 51 lines of 10 pt text fit between the margins). Good to about a tenth of a page."""
    sections = sum(bool(x) for x in (p.summary, p.experience, p.education, p.projects, p.skills, p.languages,
                                     p.certifications, p.optional, p.interests))
    lines = 6.5 + sections * 2.4 + _lines(p.summary, 98)
    for e in p.experience + p.education:
        lines += 2.6 + sum(_lines(b, 86) for b in e.bullets)
    for it in p.projects:
        lines += 1.6 + _lines(it.detail, 86) + (1 if it.url else 0)
    lines += sum(_lines(", ".join(items), 80) for _, items in p.skills) * 1.05
    lines += len(p.languages) * 1.05 + len(p.certifications) * 1.05 + len(p.optional) * 1.05
    lines += _lines(", ".join(p.interests), 98)
    return round(lines / 51, 1)


def check(p: Profile, now: Month | None = None) -> list[Note]:
    now = now or today_month()
    n: list[Note] = []
    add = lambda code, level, where, msg: n.append(Note(code, level, where, msg))

    for field_, label in (("email", "an email address"), ("phone", "a phone number"), ("city", "your city")):
        if not getattr(p, field_):
            add("MISSING_CONTACT", FIX, "personal", f"add {label}; recruiters call or write before they read")
    if p.photo and not (p.base_dir / p.photo).is_file():
        add("PHOTO_NOT_FOUND", FIX, "personal.photo", f"the photo file {p.photo!r} does not exist")
    if p.photo:
        add("AGG_OPTIONAL", INFO, "personal.photo", "a photo is voluntary in Germany (AGG); keep it if you want to, "
            "leave it out for international or anonymised applications")
    for label, _ in p.optional:
        if label in ("Religion",):
            add("REMOVE_SENSITIVE", CONSIDER, "personal.religion",
                "religion plays no part in hiring and employers may not ask for it (§§ 1, 7 AGG); most CVs leave it out")
        elif label in ("Familienstand", "Marital status"):
            add("REMOVE_SENSITIVE", CONSIDER, "personal.marital_status",
                "marital status is voluntary and no longer usual; leave it out unless you want it there")
    if any(label in ("Geburtsdatum", "Date of birth") for label, _ in p.optional):
        add("AGG_OPTIONAL", INFO, "personal.birth_date", "date of birth is voluntary (AGG); still common in German CVs")

    if not p.summary:
        add("NO_SUMMARY", CONSIDER, "summary", "two or three lines at the top (who you are, what you want, your strongest "
            "proof) help a recruiter who reads for ten seconds")
    if not p.experience and not p.projects:
        add("NO_EXPERIENCE", CONSIDER, "experience", "no jobs yet is normal for students; add projects, volunteering or "
            "student jobs so the reader sees what you can do")
    for section, entries in (("experience", p.experience), ("education", p.education)):
        if list(entries) != newest_first(entries):
            add("NOT_NEWEST_FIRST", INFO, section, "entries are not newest first; the rendered CV sorts them, "
                "the German convention (antichronologisch)")
        for i, e in enumerate(entries):
            where = f"{section}[{i}]"
            for b in e.bullets:
                if WEAK_START.match(b):
                    add("WEAK_BULLET", CONSIDER, where, f"start with what you did, not your duty: {b[:60]!r}")
                if len(b) > 220:
                    add("LONG_BULLET", CONSIDER, where, f"a bullet of {len(b)} characters; aim for one line or two")
    bullets = [b for e in p.experience for b in e.bullets]
    if len(bullets) >= 4 and sum(bool(NUMBER.search(b)) for b in bullets) / len(bullets) < 0.3:
        add("FEW_NUMBERS", CONSIDER, "experience", "few bullets have numbers; quantify where honest "
            "(people trained, error rate, hours saved, team size)")

    for start, end in _gaps(list(p.experience) + list(p.education), now):
        add("GAP", CONSIDER, "timeline", f"nothing covers {start} to {end}; one honest line (travel, care, job search, "
            "language course) reads better than a silent gap")

    for i, lg in enumerate(p.languages):
        if not lg.level:
            add("LANGUAGE_LEVEL", FIX, f"languages[{i}]", f"give a level for {lg.name}: A1 to C2 (CEFR) or native")
    if p.lang == "de" and not any(lg.name.lower() in ("deutsch", "german") for lg in p.languages):
        add("GERMAN_LEVEL", CONSIDER, "languages", "German employers look for your German level first; state it, "
            "even if it is A2")

    texts = [p.summary, *[b for e in p.experience + p.education for b in e.bullets], *[e.title for e in p.experience]]
    for t in texts:
        if t and PLACEHOLDER.search(t):
            add("PLACEHOLDER", FIX, "text", f"placeholder text left in: {PLACEHOLDER.search(t).group(0)!r}")

    if p.target_type == "werkstudent":
        if p.hours_per_week is None:
            add("WERKSTUDENT_HOURS", FIX, "target.availability", "say how many hours a week you can work and from when; "
                "it is the first question for a Werkstudent role")
        elif p.hours_per_week > 20:
            add("WERKSTUDENT_HOURS", CONSIDER, "target.availability", f"{p.hours_per_week} h a week: during the lecture "
                "period Werkstudenten usually work at most 20 h, more only in semester breaks, evenings or weekends "
                "and for at most 26 weeks a year")
        if not any(e.ongoing or (e.end and e.end >= now) for e in p.education):
            add("NOT_ENROLLED", FIX, "education", "a Werkstudent must be enrolled; show your current degree as ongoing")
    pages = estimated_pages(p)
    if pages > 2:
        add("TOO_LONG", CONSIDER, "cv", f"about {pages} pages; keep it to two (one is plenty for a student)")
    return n


# --- cover letter checks -------------------------------------------------------------------------

CLICHE_OPENERS = re.compile(r"^\s*(?:hiermit bewerbe ich mich|mit großem interesse habe ich|i am writing to apply|"
                            r"i am writing to express my interest|please accept this letter)", re.I)
KONJUNKTIV = re.compile(r"\b(?:würde|würden|könnte|könnten|möchte|möchten|hätte|wäre)\b", re.I)


def check_letter(text: str, contact_known: bool = False, target_type: str = "") -> list[Note]:
    n: list[Note] = []
    body = text.strip()
    words = len(body.split())
    if words > 420:
        n.append(Note("LETTER_LONG", CONSIDER, "letter", f"{words} words; a cover letter fits on one page (about 250 to 400)"))
    if words < 120:
        n.append(Note("LETTER_SHORT", CONSIDER, "letter", f"only {words} words; say why this company and what you bring"))
    paragraphs = [x for x in re.split(r"\n\s*\n", body) if x.strip()]
    first = next((x for x in paragraphs if not re.match(r"^\s*(sehr geehrte|liebe|hallo|dear|hello)", x, re.I)), "")
    if CLICHE_OPENERS.match(first):
        n.append(Note("CLICHE_OPENER", CONSIDER, "letter", "the first sentence is the one every letter has; open with why "
                      "you want this job or your strongest fit"))
    k = len(KONJUNKTIV.findall(body))
    if k > 3:
        n.append(Note("TOO_TENTATIVE", CONSIDER, "letter", f"{k} times würde/könnte/möchte; say what you will do "
                      "('ich bringe mit', 'ich freue mich') instead of what you would"))
    if contact_known and re.search(r"sehr geehrte damen und herren|dear sir or madam|to whom it may concern", body, re.I):
        n.append(Note("GENERIC_SALUTATION", CONSIDER, "letter", "you know the contact's name; address them directly"))
    if target_type == "werkstudent" and not re.search(r"\b\d{1,2}\s*(?:std|stunden|h|hours)\b", body, re.I):
        n.append(Note("LETTER_HOURS", CONSIDER, "letter", "mention your hours per week and start date; for a Werkstudent "
                      "role this is the deciding detail"))
    if PLACEHOLDER.search(body):
        n.append(Note("PLACEHOLDER", FIX, "letter", f"placeholder text left in: {PLACEHOLDER.search(body).group(0)!r}"))
    return n


def photo_path(p: Profile) -> Path | None:
    return (p.base_dir / p.photo) if p.photo and (p.base_dir / p.photo).is_file() else None


def german_grade(grade: float, best: float, pass_mark: float) -> float:
    """Convert a foreign grade to the German 1.0 to 4.0 scale with the modified Bavarian formula,
    x = 1 + 3 (best - grade) / (best - pass_mark), as used by German universities and employers.
    Works for scales where higher is better (India: best 100 %, pass 40 %) and where lower is better.

    The result is cut after the first decimal, not rounded, as in Göttingen's published tables
    (Switzerland 5.75 -> 1.3). Some universities round instead, which can give 0.1 better."""
    if best == pass_mark:
        raise ValueError("best and pass mark must differ")
    x = 1 + 3 * (best - grade) / (best - pass_mark)
    if x > 4.0 + 1e-9:
        raise ValueError("the grade is below the pass mark")
    return max(1.0, math.floor(x * 10 + 1e-9) / 10)
