"""Command line: lebenslauf init | check | render | letter | grade | match"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .checks import FIX, LEVELS, check, check_letter, estimated_pages, german_grade
from .match import match
from .profile import ProfileError, load
from .render import cv_html, cv_text, letter_html

EXIT_OK, EXIT_FIX, EXIT_INPUT = 0, 1, 2
EXAMPLE = Path(__file__).resolve().parent / "example_profile.json"


def _notes(notes) -> int:
    order = {lvl: i for i, lvl in enumerate(LEVELS)}
    for note in sorted(notes, key=lambda x: order[x.level]):
        print(f"[{note.level}] {note.code} ({note.where}): {note.message}")
    fixes = sum(n.level == FIX for n in notes)
    print(f"{fixes} to fix, {sum(n.level != FIX for n in notes)} to consider or note")
    return fixes


def cmd_init(args: argparse.Namespace) -> int:
    out = Path(args.path)
    if out.exists() and not args.force:
        print(f"error: {out} exists; use --force to overwrite", file=sys.stderr)
        return EXIT_INPUT
    out.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"wrote {out}; replace the example with your own details, then run: lebenslauf check {out}")
    return EXIT_OK


def cmd_check(args: argparse.Namespace) -> int:
    p = load(args.profile)
    print(f"{p.name}: about {estimated_pages(p)} page(s)")
    return EXIT_FIX if _notes(check(p)) else EXIT_OK


def cmd_render(args: argparse.Namespace) -> int:
    p = load(args.profile)
    if args.html:
        Path(args.html).write_text(cv_html(p), encoding="utf-8")
        print(f"wrote {args.html}; open it in a browser and print to PDF (A4, 100 %, no headers)", file=sys.stderr)
    if args.text or not args.html:
        text = cv_text(p)
        if args.text:
            Path(args.text).write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
    return EXIT_OK


def cmd_letter(args: argparse.Namespace) -> int:
    p = load(args.profile)
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    body = spec.get("body")
    if not isinstance(body, list) or not body:
        print("error: the letter needs a body: a list of paragraphs", file=sys.stderr)
        return EXIT_INPUT
    if args.html:
        Path(args.html).write_text(letter_html(p, spec), encoding="utf-8")
        print(f"wrote {args.html}", file=sys.stderr)
    contact_known = bool((spec.get("recipient") or {}).get("extra")) or not str(spec.get("salutation", "")).startswith(
        ("Sehr geehrte Damen", "Dear Sir"))
    notes = check_letter("\n\n".join([spec.get("salutation", "")] + body), contact_known, p.target_type)
    return EXIT_FIX if _notes(notes) else EXIT_OK


def cmd_match(args: argparse.Namespace) -> int:
    p = load(args.profile)
    ad = Path(args.ad).read_text(encoding="utf-8") if args.ad != "-" else sys.stdin.read()
    r = match(p, ad)
    fmt = lambda items: ", ".join(f"{t}" + (f" ×{c}" if c > 1 else "") for t, c in items) or "none"
    print(f"coverage of the ad's tools and skills: {r.score} %")
    print(f"\nTools and skills the ad names that your CV does not:\n  {fmt(r.tools_missing)}")
    print(f"\nAlready in your CV:\n  {fmt(r.tools_present)}")
    print(f"\nOther words from the ad, not in your CV:\n  {fmt(r.other_missing)}")
    print("\nAdd a missing term only if it is true for you, in the ad's own words. Never copy the ad into your CV.")
    return EXIT_OK


def cmd_grade(args: argparse.Namespace) -> int:
    try:
        x = german_grade(args.grade, args.best, args.pass_mark)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return EXIT_INPUT
    print(f"{x:.1f}".replace(".", ","))
    print(f"German scale (1,0 best, 4,0 pass), modified Bavarian formula. On the CV write it as "
          f"'{args.grade:g} (umgerechnet {x:.1f})'.".replace(f"{x:.1f})", f"{x:.1f}".replace(".", ",") + ")"))
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="lebenslauf", description="German CV and cover letter: German layout, "
                                "AGG-aware checks and a job-ad keyword match.")
    p.add_argument("--version", action="version", version=f"lebenslauf {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("init", help="write an example profile to start from")
    s.add_argument("path", nargs="?", default="profile.json")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_init)
    s = sub.add_parser("check", help="check the CV; exit 1 if something must be fixed")
    s.add_argument("profile")
    s.set_defaults(func=cmd_check)
    s = sub.add_parser("render", help="write the CV as a printable page or as text")
    s.add_argument("profile")
    s.add_argument("--html", metavar="FILE", help="A4 page to print or save as PDF")
    s.add_argument("--text", metavar="FILE", help="plain text for job portals (default: print it)")
    s.set_defaults(func=cmd_render)
    s = sub.add_parser("letter", help="render and check a cover letter (Anschreiben)")
    s.add_argument("profile")
    s.add_argument("spec", help="JSON: recipient, subject, salutation, body (list of paragraphs), date, enclosures")
    s.add_argument("--html", metavar="FILE")
    s.set_defaults(func=cmd_letter)
    s = sub.add_parser("grade", help="convert a foreign grade to the German scale (modified Bavarian formula)")
    s.add_argument("grade", type=float)
    s.add_argument("--best", type=float, required=True, help="best possible grade on that scale, e.g. 100 or 10")
    s.add_argument("--pass", dest="pass_mark", type=float, required=True, help="lowest passing grade, e.g. 40 or 4")
    s.set_defaults(func=cmd_grade)
    s = sub.add_parser("match", help="compare the CV with a job ad")
    s.add_argument("profile")
    s.add_argument("ad", help="text file with the job ad, or - for standard input")
    s.set_defaults(func=cmd_match)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ProfileError as e:
        print("error: the profile cannot be used", file=sys.stderr)
        for problem in e.problems:
            print(f"  - {problem}", file=sys.stderr)
        return EXIT_INPUT
    except OSError as e:
        print(f"error: {e.filename}: {e.strerror}", file=sys.stderr)
        return EXIT_INPUT
    except json.JSONDecodeError as e:
        print(f"error: not valid JSON: {e.msg} (line {e.lineno})", file=sys.stderr)
        return EXIT_INPUT
