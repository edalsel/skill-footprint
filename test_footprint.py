import contextlib
import io
import tempfile
import unittest
from pathlib import Path
import footprint as f

HEADER = "---\nname: atlas\ndescription: |\n  Find a path.\n---\n"


class TestFootprint(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, folder, body, header=HEADER):
        p = self.root / folder / "SKILL.md"
        p.parent.mkdir(exist_ok=True)
        p.write_text(header+body, encoding="utf8")
        return p

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = f.main([str(self.root), *args])
        return code, out.getvalue()

    def test_split(self):
        self.put("a", "你好\n")
        r = f.audit(self.root)
        self.assertEqual(r["discovery_chars"], 5 + len("Find a path.\n"))
        self.assertEqual(r["skills"][0]["body_chars"], 3)

    def test_repeat(self):
        self.put("a", "# Heading\nOne long paragraph.\n\nOne long paragraph.")
        self.put("b", "One long paragraph.\n")
        g, = f.audit(self.root, 5)["repeats"]
        self.assertEqual([x["line"] for x in g["locations"]], [7,9,6])
        self.assertEqual(g["extra_chars"], 2*len("One long paragraph."))

    def test_no_body_echo(self):
        self.put("a", "SYNTHETIC_PRIVATE_TEXT\n\nSYNTHETIC_PRIVATE_TEXT")
        for args in [[],["--json"]]:
            self.assertNotIn("SYNTHETIC", self.cli("--min-chars","1",*args)[1])

    def test_fences(self):
        self.put("a", "~~~txt\nabc\n~~~\n```\nabc\n```\nabc")
        self.assertFalse(f.audit(self.root, 1)["repeats"])

    def test_budget(self):
        self.put("a","123")
        self.assertEqual(self.cli("--max-body","3")[0],0)
        self.assertEqual(self.cli("--max-body","2")[0],1)
        self.assertEqual(self.cli("--max-discovery","2")[0],1)

    def test_malformed(self):
        for h in ["", "---\n", "---\nname: x\n---\n", "---\nname: [SECRET\n---\n"]:
            self.put("a","example",h)
            code, report = self.cli("--json")
            self.assertEqual(code,2)
            self.assertNotIn("SECRET", report)

    def test_ignored(self):
        p=self.put(".git","hidden")
        (self.root/"SKILL.md").symlink_to(p)
        (self.root/"link").symlink_to(p.parent, target_is_directory=True)
        self.assertEqual(f.audit(self.root)["skills"],[])

    def test_moving_optional_text(self):
        p=self.put("a","X"*900)
        before=f.audit(self.root)
        (p.parent/"more.md").write_text("X"*900)
        self.put("a","See [more](more.md) if needed.")
        after=f.audit(self.root)
        self.assertEqual(before["discovery_chars"],after["discovery_chars"])
        self.assertEqual(after["skills"][0]["body_chars"],30)
