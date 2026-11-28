"""Compare a job ad with the CV: which of the ad's terms does the CV already use, which not.

Applicant tracking systems and recruiters skim for the ad's own words. This lists the terms the ad
uses that the CV never mentions, tools and skills first, so you can check each one: if it is true for
you, say it in the ad's words; if it is not, leave it out. Matching ignores case and simple German and
English inflection (Kenntnisse/Kenntnis, systems/system).
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from .profile import Profile
from .render import cv_text

STOP = set("""
a an and are as at be been but by can could do does for from has have how i if in into is it its may more most
must not of on or our out over per should so such than that the their them then there these they this those to
up us was we were what when where which while who will with within without you your yours via also any all both
each etc e.g i.e eg ie plus ideally first good great strong
der die das den dem des ein eine einer eines einem einen und oder aber als auch auf aus bei bis da damit dass
durch für gegen hat haben ist im in ins mit nach nicht noch nur ob sich sie sind so über um unter vom von vor
wie wir wird werden zu zum zur ihr ihre ihren ihrem ihres dein deine deinen deinem du sowie bzw ggf z.b zb sowohl
idealerweise gerne gern sehr gute guten gutes erste ersten erstem wenn kann können sollte sollten wäre was wer
welche welcher alle allem allen jede jeden jeder unser unsere unseren unserem uns bieten bietet suchen suche
dich dir ein einen plus
""".split())
BOILERPLATE = set("""
m/w/d w/m/d m/f/d f/m/d d/m/w job jobs stelle stellen team teams aufgaben profil benefits bewerbung bewerben
unternehmen company role position candidate kandidat kandidatin freuen about apply application start
opportunity möglichkeit möglichkeiten arbeit work working experience erfahrung erfahrungen kenntnisse kenntnis
skills requirements anforderungen qualifikation qualifikationen tasks responsibilities offer offers angebot
gmbh ag se kg ohg ug inc ltd llc
januar februar märz april mai juni juli august september oktober november dezember january february march
june july october december stunde stunden woche wochen monat monate hours week weeks month months
""".split())
TECH = set("""
python java javascript typescript go golang rust kotlin swift php ruby scala c c++ c# r matlab bash powershell
sql nosql postgresql postgres mysql mariadb oracle mongodb redis elasticsearch kafka rabbitmq spark hadoop airflow
dbt snowflake databricks bigquery tableau excel vba react angular vue svelte node.js nodejs express django flask
fastapi spring .net html css sass tailwind figma docker kubernetes k8s helm terraform ansible pulumi linux unix
git github gitlab bitbucket jenkins circleci ci/cd devops mlops scrum kanban agile jira confluence aws azure gcp
lambda s3 ec2 ecs eks dynamodb rds eventbridge sqs sns cloudformation cloudwatch iam vpc cloudfront api gateway
prometheus grafana datadog splunk pandas numpy pytorch tensorflow keras scikit-learn sklearn llm nlp ml ai
rest graphql grpc soap api apis microservices serverless sap abap hana s/4hana fiori btp cpi odata salesforce
servicenow sharepoint power bi powerbi power automate tdd testing pytest junit selenium cypress playwright
security owasp oauth sso ldap networking tcp/ip itil lean six sigma kaizen sap-schnittstellen
""".split())
TECH_PHRASES = {"machine learning", "deep learning", "power bi", "github actions", "infrastructure as code",
                "data engineering", "rest apis", "rest api", "api gateway", "google cloud", "power automate",
                "test-driven development", "continuous integration", "six sigma"}
TOKEN = re.compile(r"[A-Za-zÄÖÜäöüß.][A-Za-zÄÖÜäöüß0-9+#./\-]*[A-Za-z0-9+#]|[A-Za-z]#?")


@dataclass(frozen=True)
class MatchResult:
    tools_present: list[tuple[str, int]]
    tools_missing: list[tuple[str, int]]
    other_present: list[tuple[str, int]]
    other_missing: list[tuple[str, int]]

    @property
    def score(self) -> int:
        """Share of the ad's tools and skills (by mentions) that the CV covers; other words if it lists none."""
        have, lack = (self.tools_present, self.tools_missing) if self.tools_present or self.tools_missing \
            else (self.other_present, self.other_missing)
        total = sum(c for _, c in have) + sum(c for _, c in lack)
        return round(100 * sum(c for _, c in have) / total) if total else 0


def is_tech(term: str) -> bool:
    low = term.lower()
    if low in TECH or low in TECH_PHRASES:
        return True
    if "-" in term.strip("-") and any(is_tech(part) for part in term.split("-") if part):
        return True  # REST-APIs, AWS-Kenntnisse
    return bool(re.fullmatch(r"[A-Z0-9]{2,6}s?", term)  # AWS, SQL, REST, APIs
                or re.search(r"[a-z][A-Z]", term)  # CloudWatch, EventBridge, JavaScript
                or re.search(r"[0-9+#/]|\.[a-z]", term))  # S/4HANA, C#, Node.js


def _stem(word: str) -> str:
    w = word.lower().strip(".-/")
    for suffix in ("ungen", "ung", "nisse", "nis", "en", "es", "er", "e", "s"):
        if len(w) > len(suffix) + 3 and w.endswith(suffix):
            return w[: -len(suffix)]
    return w


def _ignored(word: str, extra: set[str]) -> bool:
    low = word.lower()
    return low in STOP or low in BOILERPLATE or low in extra or len(word) < 2 and word not in {"C", "R"}


def terms(text: str, ignore: set[str] = frozenset()) -> Counter:
    """Words and two-word phrases worth matching. Lower-case words count only if they are known tools,
    since in German every noun is capitalised and lower case is mostly verbs and adjectives. Two words
    form a phrase only when they stand side by side in the ad (not across a comma or a line)."""
    tokens = [(m.group(0).strip(".-/"), m.start(), m.end()) for m in TOKEN.finditer(text)]
    found = Counter()
    for i, (w, s, e) in enumerate(tokens):
        if not w or _ignored(w, ignore):
            continue
        if w[0].isupper() or is_tech(w):
            found[w] += 1
        if i + 1 < len(tokens):
            nxt, s2, _ = tokens[i + 1]
            gap = text[e:s2]
            if nxt and gap.strip() == "" and "\n" not in gap and not _ignored(nxt, ignore):
                phrase = f"{w} {nxt}"
                if phrase.lower() in TECH_PHRASES or (w[0].isupper() and nxt[0].isupper()
                                                      and not (is_tech(w) and is_tech(nxt))):
                    found[phrase] += 1
    merged: dict[str, tuple[str, int]] = {}
    for w, c in found.items():
        best, total = merged.get(w.lower(), (w, 0))
        merged[w.lower()] = (best if found[best] >= c else w, total + c)
    return Counter({w: c for w, c in merged.values()})


def match(p: Profile, ad: str, limit: int = 20) -> MatchResult:
    cv = cv_text(p).lower()
    cv_stems = {_stem(w) for w in TOKEN.findall(cv)}
    ignore = {w.lower() for w in TOKEN.findall(p.target_company)}
    buckets = {k: [] for k in ("tp", "tm", "op", "om")}
    for term, count in terms(ad, ignore).most_common():
        words = term.lower().split()
        have = term.lower() in cv or all(_stem(w) in cv_stems for w in words)
        tech = is_tech(term) or all(is_tech(w) for w in term.split())
        buckets[("t" if tech else "o") + ("p" if have else "m")].append((term, count))
    # Drop a phrase when every word in it is already listed on its own in the same bucket.
    for k, items in buckets.items():
        singles = {t.lower() for t, _ in items if " " not in t}
        buckets[k] = [(t, c) for t, c in items if " " not in t or not all(w in singles for w in t.lower().split())]
    return MatchResult(buckets["tp"][:limit], buckets["tm"][:limit], buckets["op"][:limit], buckets["om"][:limit])
