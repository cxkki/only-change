# Only Change

Check whether a revision contains exactly the edits you asked for. Only Change builds the expected result from the original files and your instructions, then compares it with the revised files. It catches missed edits and unexpected changes across text, code, Word, PowerPoint, and Excel.

[Download the skill](https://github.com/cxkki/only-change/releases/latest/download/only-change.zip) · [ChatGPT instructions](ChatGPT.txt) · [Example files](examples/) · [Research notes](RESEARCH.md)

## Try it

Give an assistant access to the [before](examples/before/) and [after](examples/after/) folders, then ask it to run this check.

> Use Only Change to compare `examples/before` and `examples/after`. The only requested edit was to move the application deadline from December 14 to December 19. Was it updated everywhere? Did anything else change? Leave the files untouched.

The example contains two deliberate mistakes. Four of the five deadline references were updated.

| Location | Expected | Found |
|---|---|---|
| `event.pptx`, speaker notes for slide 1 | December 19 | December 14 |
| `schedule.xlsx`, cell `Plan!B2` | 950 | 1,250 |

The first meeting should still be on December 14. Including the words “Applications close on” in the check protects that unrelated date.

## Install

Download [only-change.zip](https://github.com/cxkki/only-change/releases/latest/download/only-change.zip). For local tools, extract it and copy the `only-change` folder into the directory for your tool. The file immediately inside that folder should be `SKILL.md`.

| Tool | Personal skills directory | Invoke in a new chat |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `/only-change` |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `~/.agents/skills/` | `$only-change` |
| [Google Antigravity](https://antigravity.google/docs/skills/) | `~/.gemini/config/skills/` | `/only-change` |

For a shared Codex and Antigravity project, you can install the folder once under `.agents/skills/` in the project root.

- **[Claude on the web](https://support.claude.com/en/articles/12512180-use-skills-in-claude)** — Enable code execution and file creation, then upload the skill ZIP through Skills or Plugins.
- **[ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)** — If your workspace supports skill uploads, open **Skills → Add → Upload from your computer** and select the skill package.
- **[ChatGPT Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)** — If you do not have a Skills menu, paste the [standalone instructions](ChatGPT.txt) into your project instructions or chat. This gives the assistant a manual review workflow without installing the Python helper.

When using a web app, upload both versions or grant access to the files you want to compare.

## Run locally

The read-only checker runs offline with Python 3.9 or later and the standard library. To run the included example, clone or download this repository and run the following command from its root.

```sh
python -B only-change/scripts/verify.py examples/before examples/after --replace "Applications close on December 14" "Applications close on December 19" --preview
```

The example returns exit code **1** because the checker found both mistakes. Omit `--preview` to keep text excerpts out of the report. Use a [JSON plan](only-change/SKILL.md#verify) to restrict edits to specific files, slides, or cells.

| Exit code | Result | Meaning |
|---|---|---|
| 0 | `matches` | The inspected content matches the expected revision. |
| 1 | `different` | At least one difference remains. |
| 2 | `incomplete` | An input, ambiguous match, or coverage issue prevented full verification. |

## What the checker covers

- **Text and code** — Exact comparisons include whitespace, line endings, and encoding.
- **Word and PowerPoint** — Extracted text includes Word headers and footers and PowerPoint speaker notes.
- **Excel** — Raw cell values and formula text. Verify cell types, formatting, and calculated results separately.

Visual layout, images, and link destinations need separate review. The checker can compare other binary files byte by byte. It does not extract text from PDFs. The file size limit is 32 MiB, and the checker rejects symbolic links.

## Tests

```sh
python -B -m unittest discover -s tests -v
```

Three tests create Office files with `python-docx`, `python-pptx`, and `openpyxl`. They skip when their respective packages are missing. The checker and the bundled example work without those packages.

See the [research notes](RESEARCH.md) for the catalog snapshots, search method, and related projects.
