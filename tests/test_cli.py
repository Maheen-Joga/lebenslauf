import json

import pytest

from lebenslauf.cli import main

from .helpers import EXAMPLES, data

PROFILE, LETTER, AD = (str(EXAMPLES / n) for n in ("profile.json", "letter.json", "job-ad.txt"))


def test_init_writes_a_working_profile(tmp_path, capsys):
    out = tmp_path / "me.json"
    assert main(["init", str(out)]) == 0
    assert json.loads(out.read_text())["personal"]["name"] == "Alex Beispiel"
    assert main(["init", str(out)]) == 2  # no silent overwrite
    assert main(["init", str(out), "--force"]) == 0


def test_check_example(capsys):
    assert main(["check", PROFILE]) == 0
    out = capsys.readouterr().out
    assert "about 1.3 page(s)" in out and "0 to fix" in out


def test_check_exits_one_when_something_must_be_fixed(tmp_path, capsys):
    d = data()
    d["personal"]["email"] = ""
    f = tmp_path / "p.json"
    f.write_text(json.dumps(d))
    assert main(["check", str(f)]) == 1
    assert "[fix] MISSING_CONTACT" in capsys.readouterr().out


def test_render_html_and_text(tmp_path, capsys):
    html, txt = tmp_path / "cv.html", tmp_path / "cv.txt"
    assert main(["render", PROFILE, "--html", str(html), "--text", str(txt)]) == 0
    assert html.read_text().startswith("<!doctype html>") and txt.read_text().startswith("Alex Beispiel")
    assert main(["render", PROFILE]) == 0
    assert "BERUFSERFAHRUNG" in capsys.readouterr().out


def test_letter(tmp_path, capsys):
    out = tmp_path / "letter.html"
    assert main(["letter", PROFILE, LETTER, "--html", str(out)]) == 0
    assert "Sehr geehrte Frau Muster," in out.read_text()
    assert "0 to fix, 0 to consider" in capsys.readouterr().out


def test_letter_needs_a_body(tmp_path, capsys):
    f = tmp_path / "l.json"
    f.write_text('{"body": []}')
    assert main(["letter", PROFILE, str(f)]) == 2


def test_match(capsys):
    assert main(["match", PROFILE, AD]) == 0
    out = capsys.readouterr().out
    assert "coverage of the ad's tools and skills: 62 %" in out
    assert "SQS, Terraform, CloudWatch, Docker, REST-APIs, SAP-Schnittstellen" in out
    assert "only if it is true for you" in out


def test_invalid_profile_lists_problems(tmp_path, capsys):
    f = tmp_path / "bad.json"
    f.write_text('{"personal": {}, "experience": [{"title": "x"}]}')
    assert main(["check", str(f)]) == 2
    err = capsys.readouterr().err
    assert "personal.name: missing" in err and "experience[0]" in err


def test_missing_file(capsys):
    assert main(["check", "/nope.json"]) == 2


def test_version(capsys):
    with pytest.raises(SystemExit):
        main(["--version"])
    assert "lebenslauf 0.1.0" in capsys.readouterr().out


def test_grade(capsys):
    assert main(["grade", "8.5", "--best", "10", "--pass", "4"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("1,7") and "umgerechnet 1,7" in out
    assert main(["grade", "30", "--best", "100", "--pass", "40"]) == 2
