"""Exercise verification from the same command line used by the skill."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "only-change" / "scripts" / "verify.py"


class VerifyTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.a, self.b = self.root / "before", self.root / "after"
        self.a.mkdir()
        self.b.mkdir()

    def pair(self, name, before, after):
        for root, data in [(self.a, before), (self.b, after)]:
            if data is not None:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data.encode("utf-8") if isinstance(data,str) else data)

    def verify(self, code, plan=None, single=None, preview=False):
        args = [sys.executable, "-B", str(TOOL)]
        args += [str(p / single if single else p) for p in (self.a, self.b)]
        if plan is not None:
            f = self.root / "edits.json"
            f.write_text(json.dumps(plan) if not isinstance(plan,str) else plan, encoding="utf-8")
            args += ["--plan", str(f)]
        else:
            args += ["--replace", "A", "B"]
        if preview:
            args.append("--preview")
        def state():
            return {p:p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = state()
        proc = subprocess.run(args,capture_output=True,timeout=10)
        self.assertEqual(state(),before)
        self.assertEqual(proc.returncode,code,proc.stdout+proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["result"],["matches","different","incomplete"][code])
        return result

    def test_existing_new_value_does_not_mask_missed_change(self):
        self.pair("t.txt","B\nA\nprice 20\n","B\nA\nprice 21\n")
        r = self.verify(1, single="t.txt")
        self.assertEqual([("missed_edit",2),("extra_edit",3)],
                         [(x["kind"],x["revised_line"]) for x in r["samples"]])
        self.assertNotIn("price",str(r))

    def test_identical_repeated_literals_in_different_roles(self):
        self.pair("en/café-hours.md","Opening day – May 14\nClosing day – May 14",
                  "Opening day – May 14\nClosing day – May 16")
        self.pair("old.txt","Closing day – May 14","Closing day – May 14")
        r = self.verify(0, [dict(file="en/café-hours.md",old="Closing day – May 14",new="Closing day – May 16",count=1)])
        self.assertEqual(r["baseline_matches"],[1])
        self.assertEqual(r["paired"],2)

    def test_cascading_edits_are_not_allowed(self):
        self.pair("a.csv","A,B,A","B,C,B")
        rules = [dict(old="A",new="B"),dict(old="B",new="C")]
        self.assertEqual(self.verify(0,rules)["baseline_matches"],[2,1])
        self.pair("a.csv","A,B,A","C,C,C")
        self.verify(1,rules)

    def test_deletion(self):
        self.pair("a.html","<b>A</b>","<b></b>")
        self.verify(0,[dict(old="A",new="")])

    def test_count_is_an_assertion(self):
        self.pair("a","AA","BB")
        self.assertEqual(self.verify(2,[dict(old="A",new="B",count=1)])["issues"],1)

    def test_overlapping_literals(self):
        self.pair("x","aba","B")
        self.verify(2,[dict(old="ab",new="B"),dict(old="ba",new="B")])
        self.pair("x","aaa","Ba")
        self.verify(2,[dict(old="aa",new="B")])

    def test_no_match_is_not_success(self):
        self.pair("x","B","B")
        self.verify(2)

    def test_invalid_or_duplicate_keys(self):
        self.pair("x","A","B")
        for plan in [[], [{}], [dict(old="A",new="A")], [dict(old="A",new="B",files="typo")],
                     '[{"old":"X","old":"A","new":"B"}]']:
            self.verify(2,plan)

    def test_encoding_and_line_endings(self):
        self.pair("x", b"A\r\n", b"B\n")
        self.verify(1)
        self.pair("x","A".encode("utf-16"),"B".encode("utf-16"))
        self.verify(0)
        self.pair("x","A".encode("utf-16"),"B")
        self.assertEqual(self.verify(1)["samples"][0]["kind"],"encoding_changed")

    def test_added_removed_and_unselected(self):
        self.pair("x","A","B")
        self.pair("other","A","B")
        self.pair("new",None,"new")
        self.pair("gone","gone",None)
        r=self.verify(1,[dict(old="A",new="B",file="x")])
        self.assertEqual({s["kind"] for s in r["samples"]},{"added_file","removed_file","extra_edit"})

    def test_binary_scope(self):
        self.pair("x","A","B")
        self.pair("logo.png",b"\x00",b"\x00")
        self.verify(2)
        rule=[dict(old="A",new="B",file="x")]
        self.verify(0,rule)
        self.pair("logo.png",b"\x00",b"\x01")
        self.verify(1,rule)

    def test_finding_and_incomplete_coexist(self):
        self.pair("x","A","A")
        self.pair("bad.docx",b"broken",b"broken")
        r=self.verify(2,preview=True)
        self.assertEqual(r["mismatches"],1)
        self.assertTrue(any(x.get("found")=="A" for x in r["samples"]))

    def test_cap_does_not_change_verdict(self):
        self.pair("x","A\n"*69,"B\n"+"C\n"*68)
        r=self.verify(1)
        self.assertEqual(r["omitted_samples"],8)
        self.assertEqual(r["mismatches"],68)

    def test_partial_verification_is_a_lower_bound(self):
        self.pair("ok.md","A A","B B")
        self.pair("mixed.md","A\n20","B\n30")
        self.pair("missed.md","A","A")
        r=self.verify(1)
        self.assertEqual(r["baseline_matches"],[4])
        self.assertEqual(r["verified_in_matching_parts"],[2])
        self.assertEqual(r["mismatches"],2)

    def test_shipped_mixed_format_example(self):
        fixture = TOOL.parents[2] / "examples"
        command = [sys.executable, "-B", str(TOOL),str(fixture/"before"),str(fixture/"after"),
                   "--replace","Applications close on December 14","Applications close on December 19","--preview"]
        proc = subprocess.run(command, capture_output=True, timeout=15)
        self.assertEqual(proc.returncode,1,proc.stdout+proc.stderr)
        r = json.loads(proc.stdout)
        self.assertEqual(r["paired"],4)
        self.assertEqual(r["baseline_matches"],[5])
        self.assertEqual(r["verified_in_matching_parts"],[4])
        self.assertEqual(r["issues"],0)
        self.assertEqual([(x["file"], x["part"], x["kind"], x["found"]) for x in r["samples"]],
                         [("event.pptx","notes 1","missed_edit","Applications close on December 14"),
                          ("schedule.xlsx","Plan!B2","extra_edit","1250")])


if __name__=="__main__":
    unittest.main()
