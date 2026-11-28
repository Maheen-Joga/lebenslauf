from lebenslauf import from_dict, match
from lebenslauf.match import is_tech, terms

from .helpers import EXAMPLES, data

AD = (EXAMPLES / "job-ad.txt").read_text(encoding="utf-8")


def test_example_ad():
    r = match(from_dict(data()), AD)
    missing = [t for t, _ in r.tools_missing]
    present = [t for t, _ in r.tools_present]
    assert missing == ["SQS", "Terraform", "CloudWatch", "Docker", "REST-APIs", "SAP-Schnittstellen"]
    assert present[:2] == ["AWS", "Python"] and "CloudFormation" in present and "GitHub Actions" in present
    assert r.score == 62


def test_boilerplate_company_and_verbs_are_ignored():
    found = {t.lower() for t in terms(AD, {"beispiel", "cloud", "gmbh"})}
    for word in ("m/w/d", "januar", "stunden", "woche", "entwickelst", "betreibt", "aufgaben", "profil"):
        assert word not in found, word


def test_phrases_only_from_adjacent_words():
    found = terms("Wir nutzen Machine Learning.\nPython, Docker und GitHub Actions")
    assert "Machine Learning" in found and "GitHub Actions" in found
    assert "Python Docker" not in found and "Learning Python" not in found


def test_tool_shapes():
    for t in ("AWS", "CloudWatch", "Node.js", "C#", "S/4HANA", "REST-APIs", "terraform", "Power BI"):
        assert is_tech(t), t
    for t in ("Studium", "Platform-Team", "Berlin"):
        assert not is_tech(t), t


def test_inflection_is_ignored():
    p = from_dict(data(summary="Erfahrung mit Datenbanken und Schnittstelle"))
    r = match(p, "Kenntnisse in Datenbank und Schnittstellen")
    assert {t for t, _ in r.other_present} >= {"Datenbank", "Schnittstellen"}


def test_empty_ad():
    r = match(from_dict(data()), "")
    assert r.score == 0 and r.tools_missing == []
