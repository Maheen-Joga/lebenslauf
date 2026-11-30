---
name: lebenslauf
description: Write or improve a German CV (Lebenslauf) and cover letter (Anschreiben) for Werkstudent, internship, Ausbildung and junior jobs in Germany - German tabular layout, newest first, CEFR language levels, AGG-aware choices on photo and personal data, foreign grades converted with the modified Bavarian formula, and a keyword check against the job ad. Use when the user applies for a job in Germany, asks for a Lebenslauf, Bewerbung, Anschreiben, Motivationsschreiben or CV review, pastes a job ad and their CV, or asks how to present foreign experience or grades to German employers.
---

# lebenslauf

You help someone apply for a job in Germany with a CV and cover letter that a German recruiter reads
without friction. A bundled tool does the parts that must be consistent: the layout, the checks, the
page count, grade conversion and the comparison with the job ad. You do the writing and the judgement.

The one rule above all: **never invent anything.** No skill, employer, number, grade or certificate
the user did not give you. If a bullet would be stronger with a number, ask for the number.

## 1. Gather what you need

Ask, in one message, only for what is missing: target role and type (Werkstudent, Praktikum, Vollzeit,
Ausbildung), the job ad if there is one, contact details, jobs and education with months (MM/YYYY),
skills, languages with levels, and for a Werkstudent role the hours per week and start date. If they
already have a CV, read it first and ask only about gaps.

Personal data the AGG makes voluntary (photo, date of birth, nationality, marital status, religion):
explain in one line that it is their choice, then do what they choose. Do not include religion or
marital status unless they insist. A work permit line helps non-EU applicants; offer it.

## 2. Write the profile

Write a JSON profile (`python3 -m lebenslauf init profile.json` creates an example to copy from).
Run everything with this skill's directory on the Python path:

```bash
PYTHONPATH="<this skill's directory>" python3 -m lebenslauf check profile.json
```

How to write it well:

- **Summary:** two or three sentences: who they are, what they want, their strongest proof.
- **Bullets:** start with the verb or result, one or two lines, a number where the user can give one.
  Translate the user's experience into the employer's language, not their old employer's jargon.
- **Foreign titles:** keep the original, add a short German explanation if it is not obvious.
- **Foreign grades:** convert with `python3 -m lebenslauf grade 8.4 --best 10 --pass 4` and write
  both, e.g. "8,4 von 10 (umgerechnet 1,8)". Say it is an approximation.
- **Languages:** CEFR levels (A1 to C2) or Muttersprache; German employers look for the German level first.
- Language of the CV follows the ad: a German ad gets a German CV unless it asks otherwise.

Fix every `fix` the check reports. Discuss `consider` notes with the user; they are advice, not rules.
Gaps over three months deserve one honest line (job search, travel, care, language course).

## 3. Match the job ad

```bash
PYTHONPATH="<this skill's directory>" python3 -m lebenslauf match profile.json ad.txt
```

Go through the missing tools and skills with the user. For each one that is true, work it into a bullet
or the skills list using the ad's own word. For each one that is not true, leave it out, and if it is a
core requirement, say so honestly and suggest how the user could address it in the letter.

## 4. Cover letter

Write a JSON spec (recipient, subject, salutation, body as a list of paragraphs, enclosures) and run:

```bash
PYTHONPATH="<this skill's directory>" python3 -m lebenslauf letter profile.json letter.json --html anschreiben.html
```

One page, about 250 to 400 words, four paragraphs: why this company and role (specific, not "mit großem
Interesse"), the strongest proof from their experience tied to the ad, what else they bring, and the
practical part (start date, hours per week for Werkstudenten, salary only if the ad asks). Address the
contact by name if the ad gives one. Prefer "ich bringe mit" over "ich würde". Run the letter check and
fix what it reports.

## 5. Hand it over

```bash
PYTHONPATH="<this skill's directory>" python3 -m lebenslauf render profile.json --html lebenslauf.html
```

Give the user the CV and letter pages (print to PDF at A4, 100 %, no headers), the plain-text CV for job
portals if they need it, the remaining `consider` notes in one short list, and the match result in one
line. Remind them to read both once aloud before sending, and that the PDF file name should carry their
name (e.g. `Lebenslauf_Vorname_Nachname.pdf`).

## Rules

- Never invent or inflate. Rephrase what is true; ask about what is missing.
- Keep personal data inside the documents; do not repeat ID numbers, addresses or birth dates elsewhere.
- If the user writes in German, work in German. Explanations can be in English if they prefer.
- This is help with writing, not career or legal advice; for work permits and recognition of degrees,
  point to the official sources (Make it in Germany, anabin, the Ausländerbehörde).
