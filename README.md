# lebenslauf

[![tests](https://github.com/Maheen-Joga/lebenslauf/actions/workflows/tests.yml/badge.svg)](https://github.com/Maheen-Joga/lebenslauf/actions/workflows/tests.yml)

**A German CV and cover letter that a German recruiter reads without friction.** For Werkstudent,
internship, Ausbildung and junior applications, especially if you are new to how it works here.

<p>
<img src="docs/example-cv.png" alt="An example Lebenslauf: tabular layout, newest first" width="49%">
<img src="docs/example-letter.png" alt="The matching Anschreiben" width="49%">
</p>

Your CV lives in one JSON file. The tool lays it out the German way (tabular, newest first, language
levels in CEFR, availability at the top for Werkstudent roles), checks what recruiters check, compares
it with the job ad, and prints a matching one-page cover letter. Pure Python 3.10+, no dependencies,
MIT licensed. The example person is invented.

## Use it as a Claude skill

```bash
git clone https://github.com/Maheen-Joga/lebenslauf ~/.claude/skills/lebenslauf
```

Then tell Claude about the job: *"Help me apply for this Werkstudent position"* and paste the ad, your
old CV or just your story. Claude asks only for what is missing, writes the profile, fixes what the
checks find, goes through the ad's keywords with you, and writes the Anschreiben. It never invents
experience: if a bullet needs a number, it asks you for one. The instructions are in [SKILL.md](SKILL.md).

## Use it from the command line

```bash
pip install git+https://github.com/Maheen-Joga/lebenslauf
lebenslauf init profile.json                  # an example to fill in
lebenslauf check profile.json                 # what to fix, what to consider
lebenslauf render profile.json --html cv.html # print to PDF: A4, 100 %, no headers
lebenslauf match profile.json job-ad.txt      # which of the ad's tools and skills your CV misses
lebenslauf letter profile.json letter.json --html anschreiben.html
lebenslauf grade 8.4 --best 10 --pass 4       # foreign grade to the German scale
```

```text
$ lebenslauf match examples/profile.json examples/job-ad.txt
coverage of the ad's tools and skills: 62 %

Tools and skills the ad names that your CV does not:
  SQS, Terraform, CloudWatch, Docker, REST-APIs, SAP-Schnittstellen

Already in your CV:
  AWS ×2, Python ×2, Lambda, EventBridge, CloudFormation, GitHub, GitHub Actions, SQL
```

## What it checks

| Check | Why |
|---|---|
| Contact details, current enrolment, hours per week and start date | for a Werkstudent role these are the first questions |
| More than 20 h a week for a Werkstudent | the 20-hour rule in the lecture period; more only in breaks, evenings or weekends, for at most 26 weeks a year |
| Gaps of more than three months | one honest line reads better than a silent gap |
| Languages without a level, a German CV without a German level | employers look for the CEFR level first |
| Bullets that start with "Verantwortlich für", lack numbers, or run long | results read better than duties |
| Photo, date of birth, religion, marital status | voluntary under the AGG; the tool says so and leaves the choice to you |
| Placeholders, entries not newest first, more than two pages | a calibrated page estimate, accurate to about a tenth of a page |
| Cover letter: length, "hiermit bewerbe ich mich", too much würde/könnte, generic salutation when a name is known, missing hours | the usual reasons a letter sounds like every other letter |

`check` exits 1 when something must be fixed, so it can run in a script.

## Foreign grades

`lebenslauf grade` uses the modified Bavarian formula German universities and employers use:
x = 1 + 3 × (best − yours) / (best − pass). The result is cut after the first decimal, matching
published university tables (tested against Göttingen's table for Swiss grades); some institutions round
instead. Write both on the CV: "8,4 von 10 (umgerechnet 1,7)".

## Privacy

Everything stays on your machine. The rendered pages use system fonts and embed the photo, so opening
them sends no request anywhere.

## Limits

It does not decide what to write; it checks and lays out what you give it. The keyword match is
literal: it finds the ad's words, not their meaning, and it should never be used to stuff a CV with terms
that are not true. Grade conversion is an approximation; for official recognition see anabin and the
university or employer.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
