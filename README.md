# lebenslauf

German CV (Lebenslauf) and cover letter (Anschreiben) for Werkstudent, internship and junior roles:
German layout, AGG-aware checks and a job-ad keyword match. Pure Python, no dependencies.

**Status: early development.** Built in small steps; checked items exist and are tested.

- [x] CV profile as JSON, validated with exact error paths
- [x] Checks: AGG-aware personal data, gaps, language levels, Werkstudent rules, grade conversion
- [x] A4 CV and cover letter in the German layout, plus plain text
- [x] Job-ad keyword match: tools and skills the CV misses
- [x] Command line: init, check, render, letter, grade, match
- [ ] Claude skill (SKILL.md) and full documentation

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
