"""Render the CV and the cover letter.

The HTML is one self-contained A4 page set (system fonts only, the photo embedded), so it prints
to PDF from any browser and sends no request anywhere. The layout is the German tabular CV: dates on
the left, details on the right, newest first. All text is real text in reading order, so applicant
tracking systems can parse the PDF.
"""
from __future__ import annotations

import base64
import mimetypes
from datetime import date
from html import escape

from .checks import photo_path
from .profile import Entry, Profile, newest_first

LABELS = {
    "de": {"cv": "Lebenslauf", "profile": "Profil", "experience": "Berufserfahrung", "education": "Ausbildung",
           "skills": "Kenntnisse", "languages": "Sprachen", "certifications": "Zertifikate", "projects": "Projekte",
           "interests": "Interessen", "personal": "Persönliche Angaben", "present": "heute", "native": "Muttersprache",
           "availability": "Verfügbarkeit", "hours": "Std./Woche", "from": "ab", "grade": "Note", "subject": "Bewerbung als",
           "salutation": "Sehr geehrte Damen und Herren,", "closing": "Mit freundlichen Grüßen", "enclosures": "Anlagen"},
    "en": {"cv": "Curriculum Vitae", "profile": "Profile", "experience": "Experience", "education": "Education",
           "skills": "Skills", "languages": "Languages", "certifications": "Certifications", "projects": "Projects",
           "interests": "Interests", "personal": "Personal details", "present": "present", "native": "native",
           "availability": "Availability", "hours": "h/week", "from": "from", "grade": "Grade", "subject": "Application for",
           "salutation": "Dear Sir or Madam,", "closing": "Kind regards", "enclosures": "Enclosures"},
}
CEFR_DE = {"A1": "Grundkenntnisse", "A2": "Grundkenntnisse", "B1": "gute Kenntnisse", "B2": "sehr gute Kenntnisse",
           "C1": "verhandlungssicher", "C2": "nahezu muttersprachlich"}
CEFR_EN = {"A1": "beginner", "A2": "elementary", "B1": "intermediate", "B2": "upper intermediate", "C1": "advanced",
           "C2": "proficient"}

CSS = """
@page { size: A4; margin: 16mm 18mm 16mm 18mm; }
* { box-sizing: border-box; }
html { background: #ecebe7; }
body { margin: 0; font: 10pt/1.42 "Helvetica Neue", Helvetica, Arial, "Liberation Sans", sans-serif; color: #1b1d22; }
.sheet { width: 210mm; min-height: 297mm; margin: 8mm auto; padding: 16mm 18mm; background: #fff; box-shadow: 0 1px 6px rgba(0,0,0,.14); }
header { display: flex; justify-content: space-between; gap: 8mm; border-bottom: 1.2pt solid #1b1d22; padding-bottom: 4mm; margin-bottom: 5mm; }
h1 { font-size: 22pt; line-height: 1.05; margin: 0 0 1.5mm; letter-spacing: -.01em; }
.role { font-size: 11pt; color: #3d4a63; margin: 0 0 2mm; }
.contact { font-size: 9pt; color: #444; }
.contact span + span::before { content: " · "; color: #999; }
.photo { width: 30mm; height: 38mm; object-fit: cover; border-radius: 1.5mm; flex: none; }
h2 { font-size: 10.5pt; text-transform: uppercase; letter-spacing: .08em; color: #3d4a63; margin: 5mm 0 2mm;
     padding-bottom: 1mm; border-bottom: .5pt solid #c9ccd3; break-after: avoid; }
.summary { margin: 0 0 1mm; }
.row { display: grid; grid-template-columns: 34mm 1fr; gap: 0 5mm; margin-bottom: 3mm; break-inside: avoid; }
.when { color: #555; font-size: 9pt; padding-top: .3mm; font-variant-numeric: tabular-nums; white-space: nowrap; }
.what b { font-weight: 700; }
.what .org { color: #3d4a63; }
.what ul { margin: 1mm 0 0; padding-left: 4.2mm; }
.what li { margin: .4mm 0; }
.kv { display: grid; grid-template-columns: 34mm 1fr; gap: .8mm 5mm; margin: 0; }
.kv dt { color: #555; font-size: 9pt; }
.kv dd { margin: 0; }
.signature { margin-top: 8mm; color: #444; font-size: 9pt; }
.letter .from { font-size: 8pt; text-decoration: underline; text-decoration-thickness: .4pt; margin: 18mm 0 2mm; }
.letter .to div { line-height: 1.35; }
.letter .date { text-align: right; margin: 10mm 0 8mm; }
.letter .subject { font-weight: 700; margin: 0 0 6mm; }
.letter p { margin: 0 0 3.5mm; }
.letter .sign { margin-top: 6mm; }
.letter .sign .space { height: 12mm; }
@media print { html { background: #fff; } .sheet { margin: 0; padding: 0; box-shadow: none; width: auto; min-height: 0; } }
"""


def _period(e: Entry, L: dict) -> str:
    return f"{e.start} – {L['present'] if e.ongoing else e.end}"


def _photo_tag(p: Profile) -> str:
    path = photo_path(p)
    if not path:
        return ""
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    data = base64.b64encode(path.read_bytes()).decode()
    return f'<img class="photo" src="data:{mime};base64,{data}" alt="">'


def _contact(p: Profile) -> list[str]:
    addr = ", ".join(x for x in (p.street, f"{p.postcode} {p.city}".strip()) if x)
    items = [addr, p.phone, p.email] + [url for _, url in p.links]
    return [i for i in items if i]


def _availability(p: Profile, L: dict) -> str:
    """'20 Std./Woche ab 01/2027': for a Werkstudent the first thing a recruiter looks for, so it goes to the top."""
    bits = [f"{p.hours_per_week} {L['hours']}" if p.hours_per_week else "",
            f"{L['from']} {p.available_from}" if p.available_from else ""]
    return " ".join(b for b in bits if b)


def _level(lang: str, level: str, L: dict) -> str:
    if level == "native":
        return L["native"]
    names = CEFR_DE if lang == "de" else CEFR_EN
    return f"{level} ({names[level]})" if level in names else level


def _entries_html(entries, L) -> str:
    out = []
    for e in newest_first(entries):
        org = escape(e.org) + (f", {escape(e.place)}" if e.place else "")
        grade = f" · {L['grade']} {escape(e.grade)}" if e.grade else ""
        bullets = "".join(f"<li>{escape(b)}</li>" for b in e.bullets)
        out.append(f'<div class="row"><div class="when">{_period(e, L)}</div><div class="what"><b>{escape(e.title)}</b><br>'
                   f'<span class="org">{org}</span>{grade}{f"<ul>{bullets}</ul>" if bullets else ""}</div></div>')
    return "".join(out)


def cv_html(p: Profile) -> str:
    L = LABELS[p.lang]
    parts = [f'<header><div><h1>{escape(p.name)}</h1>']
    role = " · ".join(x for x in (p.target_role, _availability(p, L)) if x)
    if role:
        parts.append(f'<p class="role">{escape(role)}</p>')
    parts.append('<div class="contact">' + "".join(f"<span>{escape(c)}</span>" for c in _contact(p)) + "</div></div>")
    parts.append(_photo_tag(p) + "</header>")
    if p.summary:
        parts.append(f'<h2>{L["profile"]}</h2><p class="summary">{escape(p.summary)}</p>')
    if p.experience:
        parts.append(f'<h2>{L["experience"]}</h2>' + _entries_html(p.experience, L))
    if p.education:
        parts.append(f'<h2>{L["education"]}</h2>' + _entries_html(p.education, L))
    if p.projects:
        rows = []
        for it in p.projects:
            tech = f' <span class="org">· {escape(", ".join(it.tech))}</span>' if it.tech else ""
            url = f'<br><span class="org">{escape(it.url)}</span>' if it.url else ""
            rows.append(f'<div class="row"><div class="when">{escape(it.date)}</div><div class="what"><b>{escape(it.name)}</b>'
                        f'{tech}<br>{escape(it.detail)}{url}</div></div>')
        parts.append(f'<h2>{L["projects"]}</h2>' + "".join(rows))
    if p.skills:
        kv = "".join(f"<dt>{escape(g)}</dt><dd>{escape(', '.join(items))}</dd>" for g, items in p.skills)
        parts.append(f'<h2>{L["skills"]}</h2><dl class="kv">{kv}</dl>')
    if p.languages:
        kv = "".join(f"<dt>{escape(lg.name)}</dt><dd>{escape(_level(p.lang, lg.level, L))}"
                     f"{(' · ' + escape(lg.note)) if lg.note else ''}</dd>" for lg in p.languages)
        parts.append(f'<h2>{L["languages"]}</h2><dl class="kv">{kv}</dl>')
    if p.certifications:
        kv = "".join(f"<dt>{escape(c.date)}</dt><dd><b>{escape(c.name)}</b>{(', ' + escape(c.detail)) if c.detail else ''}</dd>"
                     for c in p.certifications)
        parts.append(f'<h2>{L["certifications"]}</h2><dl class="kv">{kv}</dl>')
    personal = list(p.optional)
    if personal:
        kv = "".join(f"<dt>{escape(k)}</dt><dd>{escape(v)}</dd>" for k, v in personal)
        parts.append(f'<h2>{L["personal"]}</h2><dl class="kv">{kv}</dl>')
    if p.interests:
        parts.append(f'<h2>{L["interests"]}</h2><p>{escape(", ".join(p.interests))}</p>')
    title = f"{L['cv']} {p.name}"
    return (f'<!doctype html><html lang="{p.lang}"><head><meta charset="utf-8"><title>{escape(title)}</title>'
            f'<style>{CSS}</style></head><body><main class="sheet">{"".join(parts)}</main></body></html>\n')


def cv_text(p: Profile) -> str:
    """Plain text in the same order, for job portals that want pasted text."""
    L = LABELS[p.lang]
    out = [p.name]
    role = " · ".join(x for x in (p.target_role, _availability(p, L)) if x)
    if role:
        out.append(role)
    out.append(" · ".join(_contact(p)))
    if p.summary:
        out += ["", L["profile"].upper(), p.summary]
    for key, entries in (("experience", p.experience), ("education", p.education)):
        if entries:
            out += ["", L[key].upper()]
            for e in newest_first(entries):
                out.append(f"{_period(e, L)}  {e.title}, {e.org}" + (f", {e.place}" if e.place else "")
                           + (f" ({L['grade']} {e.grade})" if e.grade else ""))
                out += [f"  - {b}" for b in e.bullets]
    if p.projects:
        out += ["", L["projects"].upper()] + [f"{it.name}: {it.detail}" + (f" ({', '.join(it.tech)})" if it.tech else "")
                                              for it in p.projects]
    if p.skills:
        out += ["", L["skills"].upper()] + [f"{g}: {', '.join(items)}" for g, items in p.skills]
    if p.languages:
        out += ["", L["languages"].upper()] + [f"{lg.name}: {_level(p.lang, lg.level, L)}" for lg in p.languages]
    if p.certifications:
        out += ["", L["certifications"].upper()] + [f"{c.date} {c.name}" + (f", {c.detail}" if c.detail else "")
                                                   for c in p.certifications]
    return "\n".join(out).rstrip() + "\n"


def letter_html(p: Profile, spec: dict) -> str:
    """A one-page cover letter in the same style. `spec` keys: recipient (name, extra, street, postcode,
    city), subject, salutation, body (list of paragraphs), closing, place, date (YYYY-MM-DD), enclosures."""
    L = LABELS[p.lang]
    r = spec.get("recipient") or {}
    to = [r.get("name", ""), r.get("extra", ""), r.get("street", ""), f"{r.get('postcode', '')} {r.get('city', '')}".strip()]
    d = spec.get("date") or date.today().isoformat()
    y, m, dd = (int(x) for x in d.split("-"))
    day = f"{dd:02d}.{m:02d}.{y}" if p.lang == "de" else f"{dd} {date(y, m, dd).strftime('%B')} {y}"
    place = spec.get("place") or p.city
    subject = spec.get("subject") or f"{L['subject']} {p.target_role}".strip()
    body = "".join(f"<p>{escape(x)}</p>" for x in spec.get("body", []))
    encl = spec.get("enclosures") or []
    encl_html = (f'<p class="sign"><b>{L["enclosures"]}</b><br>' + "<br>".join(escape(e) for e in encl) + "</p>") if encl else ""
    sender = ", ".join(x for x in (p.name, p.street, f"{p.postcode} {p.city}".strip()) if x)
    head = (f'<header><div><h1>{escape(p.name)}</h1><div class="contact">'
            + "".join(f"<span>{escape(c)}</span>" for c in _contact(p)) + "</div></div></header>")
    return (f'<!doctype html><html lang="{p.lang}"><head><meta charset="utf-8"><title>{escape(subject)}</title>'
            f'<style>{CSS}</style></head><body><main class="sheet letter">{head}'
            f'<div class="from">{escape(sender)}</div><div class="to">'
            + "".join(f"<div>{escape(x)}</div>" for x in to if x) +
            f'</div><div class="date">{escape(place)}, {day}</div><p class="subject">{escape(subject)}</p>'
            f'<p>{escape(spec.get("salutation") or L["salutation"])}</p>{body}'
            f'<div class="sign">{escape(spec.get("closing") or L["closing"])}<div class="space"></div>{escape(p.name)}</div>'
            f'{encl_html}</main></body></html>\n')
