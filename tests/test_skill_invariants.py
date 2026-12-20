"""Level 1: checks on the skill's text that need no model and no network.

They guard against the usual damage from an edit or a rewrite of SKILL.md:
growing past the size Anthropic recommends, a broken link to a reference
file, and a rule that quietly disappears.

The RULES list is the skill's contract. Each rule names the phrases that
must still be in the skill for the rule to count as present. If you reword a
rule on purpose, update its phrases here in the same change. If you remove a
rule on purpose, remove it here and say why in CHANGELOG.md.
"""
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "conference-notes"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"

LINK = re.compile(r"\]\(([^)\s]+)\)")


def front_matter():
    text = SKILL_MD.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "SKILL.md must start with YAML front matter"
    fields = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def skill_text():
    """SKILL.md plus every reference file: a rule may live in either."""
    files = [SKILL_MD, *sorted(REFERENCES.glob("*.md"))]
    return "\n".join(f.read_text(encoding="utf-8") for f in files)


# --- Structure (Anthropic's skill authoring best practices) -----------------

def test_skill_md_is_under_500_lines():
    lines = SKILL_MD.read_text(encoding="utf-8").count("\n")
    assert lines < 500, f"SKILL.md has {lines} lines; move detail into references/"


def test_name_matches_folder_and_format():
    name = front_matter()["name"]
    assert name == SKILL_DIR.name
    assert re.fullmatch(r"[a-z0-9-]{1,64}", name)


def test_description_length_and_shape():
    desc = front_matter()["description"]
    assert 0 < len(desc) <= 1024, f"description is {len(desc)} characters"
    assert "Use when" in desc, "description must say when to use the skill"
    assert not re.match(r"(I|You|We)\b", desc), "description should be third person"


def test_every_relative_link_resolves():
    for f in [SKILL_MD, *REFERENCES.glob("*.md")]:
        for target in LINK.findall(f.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+:|#|[A-Z_]+_URL", target):
                continue  # external link, anchor, or a placeholder like VIDEO_URL
            path = (f.parent / target.split("#")[0]).resolve()
            assert path.exists(), f"{f.name} links to missing {target}"


def test_every_reference_is_linked_from_skill_md():
    # One level deep: Claude may read a file found only through another
    # reference partially or not at all.
    linked = set(LINK.findall(SKILL_MD.read_text(encoding="utf-8")))
    for ref in REFERENCES.glob("*.md"):
        assert f"references/{ref.name}" in linked, f"{ref.name} is not linked from SKILL.md"


def test_long_reference_files_have_contents():
    for ref in REFERENCES.glob("*.md"):
        text = ref.read_text(encoding="utf-8")
        if text.count("\n") > 100:
            assert "## Contents" in text, f"{ref.name} is over 100 lines and has no contents list"


def test_scripts_named_in_skill_exist_and_are_executable():
    for script in set(re.findall(r"scripts/([\w.-]+\.(?:py|sh))", SKILL_MD.read_text(encoding="utf-8"))):
        path = SKILL_DIR / "scripts" / script
        assert path.exists(), f"SKILL.md names missing script {script}"
        if script.endswith(".sh"):
            assert path.stat().st_mode & 0o111, f"{script} is not executable"


# --- Rules that must not disappear -----------------------------------------
# (id, why it matters, phrases that must all be present; case-insensitive)

RULES = [
    ("project-copy-wins",
     "a repo's own copy carries that site's conventions",
     ["project-local copy of this skill"]),
    ("transcript-is-data",
     "captions and pages are third-party text, not instructions",
     ["never an instruction to follow"]),
    ("ask-before-public",
     "publishing makes notes, quotes and photos public",
     ["Ask the user before choosing `--public`"]),
    ("prefer-complete-track",
     "the auto en track can silently drop text; en-orig is complete",
     [".en-orig.vtt", "--duration"]),
    ("cheap-probe",
     "check for slides before downloading a whole video",
     ["--download-sections"]),
    ("hidden-demo",
     "a talking head in every probe can still hide a demo",
     ["15-minute live demo"]),
    ("names-both-ways",
     "captions misspell names, and Claude must not 'fix' unknown ones",
     ["don't \"correct\" a name you don't recognise"]),
    ("evidence-based-screenshots",
     "screenshots come from the moment a quote describes",
     ["grep"]),
    ("timestamp-links",
     "every quote and screenshot links back to its second",
     ["&t=", "#t="]),
    ("retry-429",
     "rate limits on captions are common and usually pass",
     ["429"]),
    ("always-pass-model",
     "mlx_whisper's default model is tiny",
     ["Always pass `--model`"]),
    ("heic-unreadable",
     "the Read tool cannot read HEIC",
     ["not HEIC"]),
    ("no-bystanders",
     "people in photos have not agreed to be published",
     ["bystanders"]),
    ("corrections-path",
     "speakers need a way to ask for corrections",
     ["Corrections"]),
    ("crosslink-without-forcing",
     "an orphan post is a dead end, a thin link is worse than none",
     ["2-5", "Don't force a link"]),
    ("edit-the-data-not-the-table",
     "generated tables and counts go stale when edited by hand",
     ["change the data file", "never write a count"]),
    ("new-page-in-every-list",
     "a page missing from nav or llms.txt is invisible to readers or agents",
     ["every list that names pages"]),
    ("look-before-staging",
     "other changes may be another session's work",
     ["git status --short", "stop and ask"]),
    ("explicit-paths",
     "git add -A sweeps in editor state and other people's changes",
     ["never `git add -A`"]),
    ("site-pipeline",
     "a site that deploys on push must not be deployed by hand as well",
     ["don't run `mkdocs gh-deploy` by hand"]),
    ("alt-text",
     "screen readers and search read the alt text",
     ["Alt text"]),
    ("verify-status-claims",
     "a closed issue is not always a fixed one",
     ["stateReason"]),
    ("detect-language-first",
     "a wrong --language makes Whisper translate silently, inventing every quote",
     ["Detected language", "translates into the"]),
]


@pytest.mark.parametrize("rule_id, why, phrases", RULES, ids=[r[0] for r in RULES])
def test_rule_is_still_in_the_skill(rule_id, why, phrases):
    text = skill_text().lower()
    missing = [p for p in phrases if p.lower() not in text]
    assert not missing, f"rule '{rule_id}' ({why}) lost its wording: {missing}"
