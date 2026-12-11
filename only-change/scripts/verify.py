"""Compare a revision against literal edits derived from an independent baseline."""
import argparse
import codecs
import difflib
import json
from pathlib import Path
import stat
import sys

from office_text import read_office

OFFICE = {".docx", ".pptx", ".xlsx"}
BINARY = {".pdf", ".doc", ".xls", ".ppt", ".zip", ".png", ".jpg", ".jpeg", ".gif",
          ".webp", ".mp3", ".mp4", ".woff", ".woff2", ".xlsm", ".docm", ".pptm"}
LIMIT = 32 * 1024 * 1024
MAX_SAMPLES = 60


def check_path(path):
    s = path.lstat()
    if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Link or reparse point in selection: {path.name}")
    if not (stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode)):
        raise ValueError(f"Not a regular file or directory: {path.name}")


def inventory(root):
    check_path(root)
    if root.is_file():
        return {root.name: root}
    files = {}
    pending = [root]
    while pending:
        for path in pending.pop().iterdir():
            check_path(path)
            if path.is_dir():
                pending.append(path)
            else:
                files[path.relative_to(root).as_posix()] = path
            if len(files) + len(pending) > 5000:
                raise ValueError("Select at most 5,000 files in a focused directory")
    return files


def read_limited(path):
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("File exceeds 32 MiB")
    return data


def decode(data, suffix):
    if suffix in OFFICE:
        return read_office(data, suffix), "office"
    if suffix in BINARY or data.startswith((b"PK\x03\x04", b"%PDF-")):
        return {}, "bytes"
    for bom, enc in ((codecs.BOM_UTF32_LE, "utf-32-le"), (codecs.BOM_UTF32_BE, "utf-32-be"),
                     (codecs.BOM_UTF16_LE, "utf-16-le"), (codecs.BOM_UTF16_BE, "utf-16-be"),
                     (codecs.BOM_UTF8, "utf-8")):
        if data.startswith(bom):
            return {"text": data[len(bom):].decode(enc)}, enc + "-bom"
    try:
        if b"\0" not in data:
            return {"text": data.decode("utf-8")}, "utf-8"
    except UnicodeDecodeError:
        pass
    return {}, "bytes"


def unique_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"Duplicate plan key: {key}")
        out[key] = value
    return out


def validate(rules):
    if not isinstance(rules, list) or not 1 <= len(rules) <= 100:
        raise ValueError("Use a JSON list of 1 to 100 literal edits")
    for number, rule in enumerate(rules, 1):
        err = f"Invalid edit {number}"
        if not isinstance(rule, dict) or set(rule) - {"file", "part", "old", "new", "count"}:
            raise ValueError(err + " (allowed fields: file, part, old, new, count)")
        if not all(isinstance(rule.get(k), str) for k in ("old", "new")):
            raise ValueError(err + " (old and new must be strings)")
        if not rule["old"] or rule["old"] == rule["new"]:
            raise ValueError(err + " (empty source or no change)")
        if any(not isinstance(rule[k], str) or not rule[k] for k in ("file", "part") if k in rule):
            raise ValueError(err + " (file and part must be nonempty strings)")
        if "count" in rule and (type(rule["count"]) is not int or rule["count"] < 1):
            raise ValueError(err + " (count must be a positive integer)")


def expected_text(text, rules, hits):
    """Match only the original. Reject overlapping and self-overlapping spans."""
    spans = []
    growth = 0
    for i, rule in rules:
        old, new = rule["old"], rule["new"]
        start = text.find(old)
        while start >= 0:
            growth += max(0, len(new) - len(old))
            if len(spans) >= 100000 or len(text) + growth > LIMIT:
                raise ValueError("Too many matches or expanded text too large")
            spans.append((start, start + len(old), i, new))
            start = text.find(old, start + 1)
    if not spans:
        return text
    chunks, offset = [], 0
    for start, end, i, replacement in sorted(spans):
        if start < offset:
            raise ValueError("Overlapping edits. Use longer, disjoint context")
        chunks.extend((text[offset:start], replacement))
        offset = end
    chunks.append(text[offset:])
    result = "".join(chunks)
    if result == text:
        raise ValueError("Combined edits have no observable effect")
    for _, _, i, _ in spans:
        hits[i] += 1
    return result


def differences(before, expected, actual, preview):
    # Equality is exact. Line alignment is only used to explain failures.
    original = before.splitlines(True)
    wanted, got = expected.splitlines(True), actual.splitlines(True)
    if max(len(wanted), len(got)) > 25000 or max(len(expected), len(actual)) > 2000000:
        yield {"kind": "content_mismatch", "detail": "Large part. Narrow the comparison for locations."}
        return
    matcher = difflib.SequenceMatcher(None, wanted, got, autojunk=True)
    for op, i, j, a, b in matcher.get_opcodes():
        if op == "equal":
            continue
        chunks = [(i, j, a, b)]
        if op == "replace" and j - i == b - a:
            chunks = ((i+k, i+k+1, a+k, a+k+1) for k in range(j-i))
        for x, y, u, v in chunks:
            kind = "content_mismatch"
            if before == expected:
                kind = "extra_edit"
            elif len(original) == len(wanted) and y == x+1 and v == u+1:
                if original[x] == wanted[x]:
                    kind = "extra_edit"
                elif original[x] == got[u]:
                    kind = "missed_edit"
            elif before == actual:
                kind = "missed_edit"
            evidence = dict(kind=kind, expected_line=x+1, revised_line=u+1,
                            expected_lines=y-x, revised_lines=v-u)
            if preview:
                for key, lines, start, end in (("expected",wanted,x,y), ("found",got,u,v)):
                    evidence[key] = "".join(lines[start:min(start+3,end)])[:160]
            yield evidence


def verify(before, after, plan, preview=False):
    validate(plan)
    left, right = inventory(before), inventory(after)
    if before.is_file() != after.is_file():
        raise ValueError("Supply two files or two directories")
    if before.is_file():
        right = {before.name: after}
    report = dict(paired=0, baseline_matches=[0]*len(plan), verified_in_matching_parts=[0]*len(plan),
                  office_files=0, byte_only=0,
                  mismatches=0, issues=0, samples=[])
    hits = report["baseline_matches"]

    def add(file, kind, issue=False, **detail):
        report["issues" if issue else "mismatches"] += 1
        if len(report["samples"]) < MAX_SAMPLES:
            report["samples"].append(dict(file=file, kind=kind, **detail))

    for name in sorted(left.keys() | right.keys()):
        if name not in left or name not in right:
            add(name, "added_file" if name in right else "removed_file")
            continue
        applicable = [(i, r) for i, r in enumerate(plan) if r.get("file","*") in ("*",name)]
        try:
            a, b = read_limited(left[name]), read_limited(right[name])
            sa, sb = left[name].suffix.lower(), right[name].suffix.lower()
            if sa != sb and (sa in OFFICE or sb in OFFICE):
                raise ValueError("Office file types differ")
            old, fmt = decode(a, sa)
            now, fmt2 = decode(b, sb)
        except (OSError, ValueError) as err:
            add(name, "unreadable", issue=True, detail=str(err))
            continue
        report["paired"] += 1
        if "bytes" in (fmt, fmt2):
            report["byte_only"] += 1
            if a != b:
                add(name, "binary_changed")
            if applicable:
                add(name, "no_text_coverage", issue=True)
            continue
        if fmt != fmt2:
            add(name, "encoding_changed", expected=fmt, found=fmt2)
        if fmt == "office":
            report["office_files"] += 1
        for part in sorted(old.keys() | now.keys()):
            if part not in old:
                add(name, "added_part", part=part)
                continue
            scoped = [(i,r) for i,r in applicable if r.get("part","*") in ("*",part)]
            previous = hits.copy()
            try:
                wanted = expected_text(old[part], scoped, hits)
            except ValueError as err:
                add(name, "ambiguous_edit", issue=True, part=part, detail=str(err))
                continue
            if part not in now:
                add(name, "removed_part", part=part)
            elif now[part] != wanted:
                for mismatch in differences(old[part], wanted, now[part], preview):
                    add(name, part=part, **mismatch)
            else:
                for i, _ in scoped:
                    report["verified_in_matching_parts"][i] += hits[i] - previous[i]
    for i, rule in enumerate(plan):
        if not hits[i] or hits[i] != rule.get("count",hits[i]):
            add(rule.get("file","*"), "baseline_count", issue=True, rule=i+1,
                required=rule.get("count","at least one"), found=hits[i])
    report["omitted_samples"] = report["issues"] + report["mismatches"] - len(report["samples"])
    report["result"] = ("incomplete" if report["issues"] else
                        "different" if report["mismatches"] else "matches")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replace", nargs=2, action="append", metavar=("OLD","NEW"))
    mode.add_argument("--plan", type=Path, help="UTF-8 JSON list of edits")
    parser.add_argument("--preview", action="store_true", help="Include short text excerpts in the report")
    args = parser.parse_args()
    try:
        if args.plan:
            check_path(args.plan)
            plan = json.loads(read_limited(args.plan).decode("utf-8-sig"), object_pairs_hook=unique_keys)
        else:
            plan = [dict(old=a, new=b) for a,b in args.replace]
        report = verify(args.before, args.after, plan, args.preview)
    except (ValueError, OSError, RecursionError) as exc:
        report = {"result":"incomplete","error":str(exc)}
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return {"matches":0, "different":1, "incomplete":2}[report["result"]]


if __name__ == "__main__":
    sys.exit(main())
