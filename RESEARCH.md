# Why Only Change?

On December 12, 2026, I searched public catalogs on GitHub for tools that could verify a small edit across several files. One use case stood out. When someone updates a deadline in a report, can a tool catch both an old date left in a slide’s speaker notes and an unintended change to a fee in a spreadsheet?

## What I reviewed

I downloaded the catalogs without running any code from them. I checked the Git object hashes of the local files against the hashes in the pinned GitHub commits. The dates below are the commit dates for the repositories that contain the catalogs.

| Source and pinned commit | Catalog file | Date | Entries |
|---|---|---|---:|
| [ClaudSkills Open Catalog](https://github.com/claudskills/catalog-public/tree/34a2bb28b3358f2e755c3df4d170a2448a3d0b1f) | skills.csv | August 11, 2026 | 179,054 |
| [Agentic Awesome Skills](https://github.com/sickn33/agentic-awesome-skills/tree/73a0b07d7b048b69e27705f4c619abbd3b17fcb0) | skills_index.json | December 11, 2026 | 3,434 |
| [Skill Atlas](https://github.com/wanikua/agent-skills-index/tree/b9c2e0b0f4ec1f02c4aaf9eab406803db7c08f8d) | index/skills.json | September 28, 2026 | 2,336 |
| [Agent Skill Observatory](https://github.com/imMamdouhaboammar/agent-skill-observatory/tree/75abe6881782666b2883d4630d14c6a5c7375858) | data/catalog.json | October 30, 2026 | 943 |

The four catalogs contained 185,767 entries. To create a comparison key for each entry, I combined its name and description, then normalized case and whitespace. If the name was missing, I used the `id` field or, if that was also missing, the `slug` field. This yielded 181,376 distinct keys. Copies of the same skill may still appear under different descriptions. The August snapshot of the largest catalog accounts for most of the entries.

I also searched 1,371 paths to `SKILL.md` files by name across the [Anthropic](https://github.com/anthropics/skills), [Anthropic Knowledge Work](https://github.com/anthropics/knowledge-work-plugins), [OpenAI Skills](https://github.com/openai/skills), [OpenAI Plugins](https://github.com/openai/plugins), [Google](https://github.com/google/skills), [Gemini](https://github.com/google-gemini/gemini-skills), [Stitch](https://github.com/google-labs-code/stitch-skills), [Microsoft](https://github.com/microsoft/skills), [Vercel](https://github.com/vercel-labs/agent-skills), and [Superpowers](https://github.com/obra/superpowers) repositories. I excluded those paths from the catalog totals.

## What I searched for

I used Python to apply two regular expressions to the combined names and descriptions. The first matched 198 entries containing phrases about changes outside the requested scope. The second matched 25 entries containing both an Office format or document type and a term related to comparisons or edits. None of the entries in the first group mentioned DOCX, PPTX, and XLSX together.

```python
import re
scope = r"(scope (creep|drift)|out.of.scope|unauthori.ed (changes|edits)|unintended (chang|edit|modif)|unrequested change|unexpected edits|only (the )?(requested|intended) (changes|edits)|unrelated (changes|edits))"
office_diff = r"^(?=.*\b(docx|pptx|xlsx|word documents?|spreadsheets?)\b)(?=.*\b(diff|diffing|unintended|out.of.scope|comparing versions|compare versions|exact replacement|redline|redlining)\b)"
# rows contains the entries from the four catalogs listed above.
keys = set()
for r in rows:
    name = r.get("name") or r.get("id") or r.get("slug") or ""
    keys.add(" ".join((name + " " + (r.get("description") or "")).casefold().split()))
a = [k for k in keys if re.search(scope, k)]
b = [k for k in keys if re.search(office_diff, k)]
print(len(keys), len(a), len(b), sum(all(t in k for t in ("docx","pptx","xlsx")) for k in a))
```

The search relied mainly on English terms. It may have missed skills with brief descriptions, descriptions in other languages, or different wording. I did not review the source code of every entry. These results cannot establish whether similar tools exist elsewhere on GitHub or beyond it.

## Closest examples

- [drift-check](https://github.com/alizaouane/dev-agent/blob/main/skills/drift-check/SKILL.md) checks a code diff against the defined scope after implementation.
- [spec-diff](https://github.com/Xindaan/claude-skills/blob/main/skills/spec-diff/SKILL.md) reports differences between versions of technical specifications.
- [Deck & Report QC](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/deck-report-qc/SKILL.md) performs an initial review of investment reports and presentations.

Only Change builds the expected version in memory by applying only the text edits the user authorized. It then compares that expected version with the revised file and flags any discrepancies. This saves the user from reviewing every difference between the original and the revision, especially when a folder contains a mix of plain text, code, and Office files. No skill code or instructions were taken from other projects.

The package excludes the catalog data. [ClaudSkills](https://github.com/claudskills/catalog-public) publishes its catalog under CC BY 4.0. This note includes only aggregate counts and the search method.
