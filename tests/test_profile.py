import json

import pytest

from lebenslauf import ProfileError, from_dict, load
from lebenslauf.profile import Month, newest_first, parse_month

from .helpers import BASE, EXAMPLES, data


@pytest.mark.parametrize("text, end, expected", [
    ("2024-03", False, Month(2024, 3)), ("03/2024", False, Month(2024, 3)), ("3.2024", False, Month(2024, 3)),
    ("2024", False, Month(2024, 1)), ("2024", True, Month(2024, 12)),
])
def test_parse_month(text, end, expected):
    assert parse_month(text, end) == expected


@pytest.mark.parametrize("text", ["2024-13", "March 2024", "", "1800-01", "24-03"])
def test_bad_months(text):
    with pytest.raises(ValueError):
        parse_month(text)


def test_load_example():
    p = load(EXAMPLES / "profile.json")
    assert p.name == "Alex Beispiel" and p.lang == "de" and p.target_type == "werkstudent"
    assert p.hours_per_week == 20 and p.available_from == Month(2027, 1)
    assert p.experience[0].ongoing and p.education[1].grade == "1,9"
    assert [lg.level for lg in p.languages] == ["C1", "B1", "native"]
    assert ("GitHub", "github.com/alex-beispiel") in p.links


def test_present_words_mean_ongoing():
    for word in ("heute", "present", "", "laufend"):
        d = data()
        d["experience"][0]["end"] = word
        assert from_dict(d).experience[0].ongoing


def test_every_problem_is_reported_with_its_path():
    d = data(language="fr")
    d["personal"]["name"] = ""
    d["experience"][1]["start"] = "soon"
    d["education"][0]["end"] = "2020-01"
    d["languages"].append({"level": "B2"})
    d["target"]["type"] = "boss"
    with pytest.raises(ProfileError) as e:
        from_dict(d)
    text = " | ".join(e.value.problems)
    for expected in ("personal.name: missing", "language: 'fr'", "experience[1].start", "education[0]: ends",
                     "languages[3]: needs a name", "target.type"):
        assert expected in text, expected


def test_optional_personal_data_is_labelled_in_the_cv_language():
    d = data()
    d["personal"].update({"birth_date": "01.02.2003", "nationality": "deutsch"})
    assert from_dict(d).optional == (("Geburtsdatum", "01.02.2003"), ("Staatsangehörigkeit", "deutsch"))
    d["language"] = "en"
    assert from_dict(d).optional[0][0] == "Date of birth"


def test_newest_first():
    p = load(EXAMPLES / "profile.json")
    shuffled = tuple(reversed(p.experience))
    assert newest_first(shuffled)[0].ongoing


def test_invalid_json_file(tmp_path):
    f = tmp_path / "p.json"
    f.write_text("{oops")
    with pytest.raises(ProfileError, match="not valid JSON"):
        load(f)


def test_non_object(tmp_path):
    with pytest.raises(ProfileError):
        from_dict([])
