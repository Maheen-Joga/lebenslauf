"""The CV as data: a JSON profile, loaded and validated in one place.

Dates are months. Accepted spellings: "2024-03", "03/2024", "03.2024", or a year alone ("2024",
read as January for a start and December for an end). An entry with no end is ongoing.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

TARGET_TYPES = ("werkstudent", "praktikum", "vollzeit", "teilzeit", "ausbildung", "minijob")
LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2", "native")
LEVEL_ALIASES = {"muttersprache": "native", "native": "native", "mother tongue": "native", "muttersprachlich": "native"}


class ProfileError(ValueError):
    """The profile cannot be used; `problems` lists every reason with its JSON path."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("; ".join(problems))


@dataclass(frozen=True, order=True)
class Month:
    year: int
    month: int

    @property
    def index(self) -> int:
        return self.year * 12 + self.month - 1

    def __str__(self) -> str:
        return f"{self.month:02d}/{self.year}"


_YM = re.compile(r"^(\d{4})-(\d{1,2})$|^(\d{1,2})[./](\d{4})$|^(\d{4})$")


def parse_month(text: str, end: bool = False) -> Month:
    m = _YM.match(str(text).strip())
    if not m:
        raise ValueError(f"{text!r} is not a month like 2024-03 or 03/2024")
    if m.group(5):
        y, mo = int(m.group(5)), 12 if end else 1
    elif m.group(1):
        y, mo = int(m.group(1)), int(m.group(2))
    else:
        y, mo = int(m.group(4)), int(m.group(3))
    if not 1 <= mo <= 12 or not 1950 <= y <= 2100:
        raise ValueError(f"{text!r} is not a valid month")
    return Month(y, mo)


@dataclass(frozen=True)
class Entry:
    """A job, internship, degree or school: anything with a period."""
    title: str
    org: str
    start: Month
    end: Month | None  # None means ongoing
    place: str = ""
    bullets: tuple[str, ...] = ()
    grade: str = ""
    kind: str = "experience"  # or "education"

    @property
    def ongoing(self) -> bool:
        return self.end is None


@dataclass(frozen=True)
class Language:
    name: str
    level: str  # A1..C2 or native; "" if missing
    note: str = ""


@dataclass(frozen=True)
class Item:
    """A certification or a project."""
    name: str
    detail: str = ""  # issuer or description
    date: str = ""
    url: str = ""
    tech: tuple[str, ...] = ()


@dataclass(frozen=True)
class Profile:
    name: str
    email: str = ""
    phone: str = ""
    city: str = ""
    street: str = ""
    postcode: str = ""
    links: tuple[tuple[str, str], ...] = ()  # (label, url)
    optional: tuple[tuple[str, str], ...] = ()  # voluntary personal data, e.g. ("Geburtsdatum", "01.02.2002")
    photo: str = ""
    lang: str = "de"
    target_role: str = ""
    target_type: str = ""
    target_company: str = ""
    hours_per_week: int | None = None
    available_from: Month | None = None
    summary: str = ""
    experience: tuple[Entry, ...] = ()
    education: tuple[Entry, ...] = ()
    skills: tuple[tuple[str, tuple[str, ...]], ...] = ()  # (group, items)
    languages: tuple[Language, ...] = ()
    certifications: tuple[Item, ...] = ()
    projects: tuple[Item, ...] = ()
    interests: tuple[str, ...] = ()
    base_dir: Path = field(default=Path("."), compare=False)


OPTIONAL_FIELDS = (("birth_date", "Geburtsdatum", "Date of birth"), ("birth_place", "Geburtsort", "Place of birth"),
                   ("nationality", "Staatsangehörigkeit", "Nationality"), ("work_permit", "Arbeitserlaubnis", "Work permit"),
                   ("driving_licence", "Führerschein", "Driving licence"), ("marital_status", "Familienstand", "Marital status"),
                   ("religion", "Religion", "Religion"))


def _str(d: dict, key: str) -> str:
    v = d.get(key, "")
    return "" if v is None else str(v).strip()


def _list(d: dict, key: str) -> list:
    v = d.get(key) or []
    return v if isinstance(v, list) else [v]


def _entries(raw: list, kind: str, path: str, problems: list[str]) -> list[Entry]:
    out = []
    for i, e in enumerate(raw):
        p = f"{path}[{i}]"
        if not isinstance(e, dict):
            problems.append(f"{p}: must be an object")
            continue
        title = _str(e, "title") or _str(e, "degree")
        org = _str(e, "org") or _str(e, "company") or _str(e, "school")
        if not title:
            problems.append(f"{p}: missing title" + (" (or degree)" if kind == "education" else ""))
        if not org:
            problems.append(f"{p}: missing org")
        try:
            start = parse_month(_str(e, "start"))
        except ValueError as err:
            problems.append(f"{p}.start: {err}")
            continue
        end = None
        if _str(e, "end") and _str(e, "end").lower() not in {"heute", "present", "now", "ongoing", "laufend"}:
            try:
                end = parse_month(_str(e, "end"), end=True)
            except ValueError as err:
                problems.append(f"{p}.end: {err}")
                continue
            if end < start:
                problems.append(f"{p}: ends ({end}) before it starts ({start})")
        bullets = tuple(str(b).strip() for b in _list(e, "bullets") + _list(e, "details") if str(b).strip())
        out.append(Entry(title, org, start, end, _str(e, "place"), bullets, _str(e, "grade"), kind))
    return out


def _level(text: str) -> str:
    t = text.strip()
    if t.lower() in LEVEL_ALIASES:
        return LEVEL_ALIASES[t.lower()]
    m = re.match(r"^([ABC][12])\b", t.upper())
    return m.group(1) if m else ""


def from_dict(data: dict, base_dir: Path = Path(".")) -> Profile:
    problems: list[str] = []
    if not isinstance(data, dict):
        raise ProfileError(["the profile must be a JSON object"])
    personal = data.get("personal") or {}
    target = data.get("target") or {}
    name = _str(personal, "name")
    if not name:
        problems.append("personal.name: missing")
    lang = _str(data, "language") or "de"
    if lang not in ("de", "en"):
        problems.append(f"language: {lang!r} must be 'de' or 'en'")
    ttype = _str(target, "type").lower()
    if ttype and ttype not in TARGET_TYPES:
        problems.append(f"target.type: {ttype!r} must be one of {', '.join(TARGET_TYPES)}")
    avail = target.get("availability") or {}
    hours = avail.get("hours_per_week")
    if hours is not None and (not isinstance(hours, (int, float)) or not 1 <= hours <= 60):
        problems.append("target.availability.hours_per_week: must be a number of hours between 1 and 60")
        hours = None
    available_from = None
    if _str(avail, "from"):
        try:
            available_from = parse_month(_str(avail, "from"))
        except ValueError as err:
            problems.append(f"target.availability.from: {err}")
    experience = _entries(_list(data, "experience"), "experience", "experience", problems)
    education = _entries(_list(data, "education"), "education", "education", problems)
    skills = []
    for i, g in enumerate(_list(data, "skills")):
        if isinstance(g, dict) and _list(g, "items"):
            skills.append((_str(g, "group"), tuple(str(x).strip() for x in _list(g, "items") if str(x).strip())))
        else:
            problems.append(f"skills[{i}]: needs a group and a list of items")
    languages = []
    for i, lg in enumerate(_list(data, "languages")):
        if not isinstance(lg, dict) or not _str(lg, "name"):
            problems.append(f"languages[{i}]: needs a name")
            continue
        languages.append(Language(_str(lg, "name"), _level(_str(lg, "level")), _str(lg, "note")))
    certs = [Item(_str(c, "name"), _str(c, "issuer"), _str(c, "date"), _str(c, "url"))
             for c in _list(data, "certifications") if isinstance(c, dict) and _str(c, "name")]
    projects = [Item(_str(p, "name"), _str(p, "description"), _str(p, "date"), _str(p, "url"),
                     tuple(str(t) for t in _list(p, "tech")))
                for p in _list(data, "projects") if isinstance(p, dict) and _str(p, "name")]
    links = tuple((label, _str(personal, key)) for key, label in
                  (("linkedin", "LinkedIn"), ("github", "GitHub"), ("website", "Web")) if _str(personal, key))
    optional = tuple((de if lang == "de" else en, _str(personal, key))
                     for key, de, en in OPTIONAL_FIELDS if _str(personal, key))
    if problems:
        raise ProfileError(problems)
    return Profile(
        name=name, email=_str(personal, "email"), phone=_str(personal, "phone"), city=_str(personal, "city"),
        street=_str(personal, "street"), postcode=_str(personal, "postcode"), links=links, optional=optional,
        photo=_str(personal, "photo"), lang=lang, target_role=_str(target, "role"), target_type=ttype,
        target_company=_str(target, "company"), hours_per_week=int(hours) if hours else None,
        available_from=available_from, summary=_str(data, "summary"), experience=tuple(experience),
        education=tuple(education), skills=tuple(skills), languages=tuple(languages), certifications=tuple(certs),
        projects=tuple(projects), interests=tuple(str(x) for x in _list(data, "interests")), base_dir=base_dir)


def load(path: str | Path) -> Profile:
    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ProfileError([f"{p.name} is not valid JSON: {e.msg} (line {e.lineno})"]) from None
    return from_dict(data, p.resolve().parent)


def newest_first(entries: tuple[Entry, ...]) -> list[Entry]:
    """Reverse chronological order, the German convention: ongoing entries first, then by end, then start."""
    return sorted(entries, key=lambda e: (e.end is None, e.end or e.start, e.start), reverse=True)
