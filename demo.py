"""Run a disposable before/after experiment using only invented text."""
from pathlib import Path
from tempfile import TemporaryDirectory
from footprint import audit

head = "---\nname: chart-notes\ndescription: Write a caption for a chart.\n---\n"
core = "State the period, units, and the largest visible change.\n"
extra = "\n".join(f"Example {i}: Samples rose from {i} to {i+1} in March." for i in range(1,51))
with TemporaryDirectory() as temp:
    root = Path(temp)
    skill = root/"SKILL.md"
    skill.write_text(head + core + extra, encoding="utf8")
    before = audit(root)
    (root/"examples.md").write_text(extra, encoding="utf8")
    skill.write_text(head + core + "For more examples, read [examples](examples.md).\n", encoding="utf8")
    after = audit(root)
    for label, row in [("before",before),("after",after)]:
        print(label, "discovery", row["discovery_chars"], "body", row["skills"][0]["body_chars"])
