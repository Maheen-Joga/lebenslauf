import re

from lebenslauf import cv_html, cv_text, from_dict, letter_html

from .helpers import data, personal

LETTER = {"recipient": {"name": "Firma <GmbH>", "street": "Weg 1", "postcode": "10115", "city": "Berlin"},
          "date": "2026-11-25", "body": ["Erster Absatz.", "Zweiter Absatz."], "enclosures": ["Lebenslauf"]}


def test_html_is_self_contained_and_escaped():
    d = data(summary="<b>bold</b> & more")
    html = cv_html(from_dict(d))
    assert "&lt;b&gt;bold&lt;/b&gt; &amp; more" in html
    assert "http" not in html and "<script" not in html and 'lang="de"' in html
    assert "size: A4" in html


def test_sections_and_order():
    html = cv_html(from_dict(data()))
    order = [html.index(x) for x in ("Profil", "Berufserfahrung", "Ausbildung", "Projekte", "Kenntnisse", "Sprachen")]
    assert order == sorted(order)
    assert html.index("04/2025 – heute") < html.index("02/2024 – 03/2025")  # newest first


def test_availability_is_in_the_header():
    html = cv_html(from_dict(data()))
    assert re.search(r'class="role">Werkstudent Cloud Engineering · 20 Std\./Woche ab 01/2027<', html)


def test_language_levels_are_explained():
    html = cv_html(from_dict(data()))
    assert "C1 (verhandlungssicher)" in html and "Muttersprache" in html
    en = cv_html(from_dict(data(language="en")))
    assert "C1 (advanced)" in en and "Experience" in en and "present" in en


def test_photo_is_embedded(tmp_path):
    (tmp_path / "me.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    html = cv_html(from_dict(personal(photo="me.png"), tmp_path))
    assert 'src="data:image/png;base64,' in html


def test_optional_data_appears_only_when_given():
    assert "Persönliche Angaben" not in cv_html(from_dict(data()))
    assert "Geburtsdatum" in cv_html(from_dict(personal(birth_date="01.02.2003")))


def test_plain_text():
    text = cv_text(from_dict(data()))
    lines = text.splitlines()
    assert lines[0] == "Alex Beispiel" and lines[1].startswith("Werkstudent Cloud Engineering · 20 Std./Woche")
    assert "BERUFSERFAHRUNG" in lines and "04/2025 – heute  Studentische Aushilfe Personalwesen, Logistikzentrum Beispiel, Berlin" in lines
    assert "Deutsch: B1 (gute Kenntnisse)" in lines


def test_letter():
    html = letter_html(from_dict(data()), LETTER)
    assert "Firma &lt;GmbH&gt;" in html and "Berlin, 25.11.2026" in html
    assert "Bewerbung als Werkstudent Cloud Engineering" in html and "Sehr geehrte Damen und Herren," in html
    assert html.count("<p>Erster Absatz.</p>") == 1 and "<b>Anlagen</b>" in html
    en = letter_html(from_dict(data(language="en")), LETTER)
    assert "Berlin, 25 November 2026" in en and "Kind regards" in en
