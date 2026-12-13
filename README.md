# Skill Footprint

A read-only CLI for people maintaining a collection of Agent Skills. See which descriptions grew, which instructions are long, and where identical paragraphs occur. Run it locally or set a size budget in CI. By Ryan R.

## Try the experiment

Use Python 3.10+ and PyYAML 6. From the project directory, in a virtual environment, run the following commands.

~~~sh
python -m pip install -r requirements.txt
python demo.py
python -m unittest -v
~~~

The demo builds a temporary skill with 50 invented examples, then moves the examples into a linked file. The result is reproducible.

| Layout | Name + description | Main body |
|---|---:|---:|
| Inline examples | 39 | 2,480 |
| Linked examples | 39 | 106 |

The first column of counts stays flat. If an agent always follows the link, the total text read can actually grow. Before changing a real skill, test a typical request and a tricky one. Keep required decisions and safeguards in the main instructions.

## Check your skills

~~~sh
python footprint.py ./skills
python footprint.py ./skills --min-chars 120 --json
python footprint.py ./skills --max-discovery 4000 --max-body 12000
~~~

The limits above are examples. The first applies to the sum of all names and descriptions. The other applies to each body individually. Exit status 0 means within budget, 1 means a limit was exceeded, and 2 means the scan could not be completed or no skills were found. Duplicate paragraphs are review hints only. Paths and line numbers point to each occurrence. Reports omit the matching text itself.

## What the two numbers mean

[Agent Skills progressive disclosure](https://agentskills.io/specification) separates discovery metadata, activated instructions and optional resources. [OpenAI's description of skill loading](https://developers.openai.com/blog/skills-agents-sdk) gives an implementation example.

* Discovery counts Unicode characters in the decoded YAML name and description. Formatting, metadata wrappers and other fields are excluded.
* Body counts characters after the closing front matter delimiter, including code examples and normalized line endings. It excludes linked files. This is a size indicator. Runtime context, cost and task success require separate measurements.
* The scanner recursively reads regular SKILL.md files. It skips symlinks and .git directories. It uses a simple paragraph heuristic, ignores fenced examples and heading lines, and compares exact blocks after trimming outer whitespace. The default threshold is 100 characters. Similar wording, nested Markdown and semantic conflicts need manual review.
* Run on trusted local trees. No network calls, skill execution, content rewriting or model credentials are required. Relative paths may contain private names. Review output before sharing.

## JSON integration

Use the top-level discovery_chars and over_budget fields for CI. Each entry in skills contains file, discovery_chars and body_chars. Each repeats entry reports chars, extra_chars and locations. Repeated text across independent skills may be necessary. An errors entry means the totals are partial.
