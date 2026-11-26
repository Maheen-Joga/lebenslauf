import pytest

from lebenslauf import check, check_letter, from_dict
from lebenslauf.checks import estimated_pages
from lebenslauf.profile import Month

from .helpers import data, personal

NOW = Month(2026, 11)


def codes(d, now=NOW):
    return sorted({n.code for n in check(from_dict(d), now)})


def test_example_only_flags_its_real_gap():
    notes = check(from_dict(data()), NOW)
    assert [(n.code, n.level) for n in notes] == [("GAP", "consider")]
    assert "07/2023 to 01/2024" in notes[0].message


def test_missing_contact_details_must_be_fixed():
    assert "MISSING_CONTACT" in codes(personal(email="", phone=""))


def test_agg_notes_are_information_and_religion_is_advice():
    d = personal(birth_date="01.01.2003", religion="evangelisch", marital_status="ledig")
    notes = {(n.code, n.level) for n in check(from_dict(d), NOW)}
    assert ("AGG_OPTIONAL", "info") in notes and ("REMOVE_SENSITIVE", "consider") in notes


def test_photo_file_must_exist(tmp_path):
    d = personal(photo="me.jpg")
    assert "PHOTO_NOT_FOUND" in codes(d)
    (tmp_path / "me.jpg").write_bytes(b"\xff\xd8\xff")
    p = from_dict(d, tmp_path)
    assert {n.code for n in check(p, NOW)} >= {"AGG_OPTIONAL"} and "PHOTO_NOT_FOUND" not in {n.code for n in check(p, NOW)}


def test_language_without_level():
    d = data()
    d["languages"].append({"name": "Spanisch"})
    assert "LANGUAGE_LEVEL" in codes(d)


def test_german_level_is_expected_for_german_cvs():
    d = data()
    d["languages"] = [x for x in d["languages"] if x["name"] != "Deutsch"]
    assert "GERMAN_LEVEL" in codes(d)
    d["language"] = "en"
    assert "GERMAN_LEVEL" not in codes(d)


def test_weak_long_and_unquantified_bullets():
    d = data()
    d["experience"][0]["bullets"] = ["Verantwortlich für die Ablage", "Responsible for reports",
                                     "Daten gepflegt", "Telefonate geführt", "x" * 230]
    found = codes(d)
    assert {"WEAK_BULLET", "LONG_BULLET", "FEW_NUMBERS"} <= set(found)


def test_written_numbers_count_as_numbers():
    d = data()
    d["experience"][0]["bullets"] = ["zwei Teams geführt", "drei Prozesse verbessert", "Berichte erstellt", "zwölf Kurse"]
    assert "FEW_NUMBERS" not in codes(d)


def test_gaps_are_measured_against_today():
    d = data()
    d["experience"][0]["end"] = "2026-05"
    d["education"][0]["end"] = "2026-05"
    gaps = [n.message for n in check(from_dict(d), NOW) if n.code == "GAP"]
    assert any("06/2026 to 11/2026" in g for g in gaps)


def test_three_month_gap_is_fine_four_is_not():
    base = data(experience=[], projects=[])
    base["education"] = [{"degree": "A", "org": "X", "start": "2020-01", "end": "2020-06"},
                         {"degree": "B", "org": "Y", "start": "2020-10", "end": ""}]
    assert "GAP" not in codes(base)
    base["education"][1]["start"] = "2020-11"
    assert "GAP" in codes(base)


def test_placeholders():
    d = data(summary="Motivierter Student mit TODO und [Firma]")
    assert "PLACEHOLDER" in codes(d)


def test_werkstudent_rules():
    d = data()
    d["target"]["availability"] = {}
    assert "WERKSTUDENT_HOURS" in codes(d)
    d["target"]["availability"] = {"hours_per_week": 30}
    notes = [n for n in check(from_dict(d), NOW) if n.code == "WERKSTUDENT_HOURS"]
    assert notes[0].level == "consider" and "26 weeks" in notes[0].message
    d["education"][0]["end"] = "2025-09"
    assert "NOT_ENROLLED" in codes(d)


def test_unsorted_entries_are_noted():
    d = data()
    d["experience"] = list(reversed(d["experience"]))
    assert "NOT_NEWEST_FIRST" in codes(d)


def test_page_estimate_and_length_warning():
    assert estimated_pages(from_dict(data())) == 1.3
    d = data()
    d["experience"] = d["experience"] * 6
    assert "TOO_LONG" in codes(d)


def test_letter_checks():
    good = "Sehr geehrte Frau Muster,\n\n" + " ".join(["Ihre Plattform passt zu meinem Studium."] * 30) + " 20 Stunden pro Woche."
    assert check_letter(good, contact_known=True, target_type="werkstudent") == []
    cliche = "Sehr geehrte Damen und Herren,\n\nhiermit bewerbe ich mich. " + "Ich würde gern, ich könnte, ich möchte, ich hätte. " * 5
    found = {n.code for n in check_letter(cliche, contact_known=True, target_type="werkstudent")}
    assert {"CLICHE_OPENER", "TOO_TENTATIVE", "GENERIC_SALUTATION", "LETTER_SHORT", "LETTER_HOURS"} <= found
    assert "LETTER_LONG" in {n.code for n in check_letter("Wort " * 500)}


def test_modified_bavarian_formula():
    import pytest
    from lebenslauf.checks import german_grade
    assert german_grade(100, 100, 40) == 1.0 and german_grade(40, 100, 40) == 4.0
    assert german_grade(75, 100, 40) == 2.2  # 2.25 cut to 2.2
    assert german_grade(8.5, 10, 4) == 1.7  # Indian CGPA on 10 with pass 4: 1.75 cut to 1.7
    assert german_grade(1.0, 1.0, 5.0) == 1.0  # lower-is-better scales work too
    with pytest.raises(ValueError):
        german_grade(30, 100, 40)


@pytest.mark.parametrize("swiss, german", [(6, 1.0), (5.75, 1.3), (5.5, 1.7), (5.25, 2.1), (5, 2.5), (4.75, 2.8),
                                           (4.5, 3.2), (4.25, 3.6), (4, 4.0)])
def test_matches_goettingen_swiss_table(swiss, german):
    from lebenslauf.checks import german_grade
    assert german_grade(swiss, 6, 4) == german
