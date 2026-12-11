"""Acceptance tests: `pr_exam.py validate` and `pr_exam.py public`, run as subprocesses.

Interface: `validate --request <request.json> <exam.json>` exits 0 and prints a summary for a valid
exam; for an invalid one it exits 1 with every broken rule, one per line, on stderr.
`public <exam.json>` prints the served projection as JSON.
Spec specs/pr-exam: requirements 2-5; design.md "Data model".
DIFF has more than 400 changed lines, so its cap is the largest, 6 questions; `diff_of` builds smaller ones.
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent / "pr_exam.py"
SHA = "a" * 40
HEAD = "diff --git a/lease.py b/lease.py\n--- a/lease.py\n+++ b/lease.py\n@@ -1,2 +1,2 @@\n context\n"


def diff_of(changed):
    """A diff with exactly `changed` changed lines, besides its file headers and a context line."""
    return HEAD + "+def take_lease(): ...\n-def old_lease(): ...\n" + "".join(f"+line {i}\n" for i in range(changed - 2))


DIFF = diff_of(500)
KINDS = ["why", "concept", "architecture", "risk", "behaviour"]


def cid(kind, n=0):
    return f"{kind}-{n}"


def question(qid, concept, kind):
    q = {"id": qid, "concept": concept, "type": "text" if kind == "text" else "choice", "prompt": f"Prompt {qid}?"}
    if kind == "choice":
        q["options"] = ["alpha beta", "gamma delta", "zeta eta"]
    return q


def key_for(q):
    entry = {"explanation": "Because.", "hunk": "+def take_lease(): ..."}
    if q["type"] == "text":
        entry["rubric"] = {"pass": "Names the lease.", "partial": "Mentions locking."}
    else:
        entry["answer"] = 1
    return entry


def make_exam(concepts, questions, **over):
    """concepts: [(slug, kind)]; questions: [(slug, 'text'|'choice')] in order."""
    qs = [question(f"q{i + 1}", slug, t) for i, (slug, t) in enumerate(questions)]
    exam = {
        "version": 1, "mode": "first", "repo": "jesdi/general-skills", "pr": 240, "head_sha": SHA,
        "concepts": [{"id": s, "title": s.title(), "kind": k} for s, k in concepts],
        "questions": qs,
        "key": {q["id"]: key_for(q) for q in qs},
    }
    exam.update(over)
    return exam


def five():
    concepts = [("c-why", "why"), ("c-con", "concept"), ("c-arch", "architecture"),
                ("c-risk", "risk"), ("c-beh", "behaviour")]
    return make_exam(concepts, [(s, "choice") for s, _ in concepts])


def run(tmp_path, exam, request_over=None, command="validate", diff=DIFF):
    (tmp_path / "records").mkdir(exist_ok=True)
    (tmp_path / "diff.patch").write_text(diff)
    request = {"mode": "first", "repo": "jesdi/general-skills", "pr": 240, "head_sha": SHA,
               "diff": str(tmp_path / "diff.patch"), "body": str(tmp_path / "body.md"), "glossary": None,
               "records": str(tmp_path / "records"), "today": "2026-11-18",
               "only_concepts": [], "prior_concepts": [], "prior_prompts": [], "out": str(tmp_path / "exam.json")}
    request.update(request_over or {})
    (tmp_path / "body.md").write_text("body")
    (tmp_path / "request.json").write_text(json.dumps(request))
    (tmp_path / "exam.json").write_text(json.dumps(exam))
    args = ["validate", "--request", str(tmp_path / "request.json")] if command == "validate" else ["public"]
    return subprocess.run([sys.executable, str(SCRIPT), *args, str(tmp_path / "exam.json")],
                          capture_output=True, text=True)


def refused(result, *words):
    assert result.returncode == 1, (result.returncode, result.stdout, result.stderr)
    for w in words:
        assert w in result.stderr, (w, result.stderr)


def test_well_formed_five_question_exam_is_valid(tmp_path):
    r = run(tmp_path, five())
    assert r.returncode == 0, r.stderr or r.stdout
    assert r.stdout.strip()


@pytest.mark.parametrize("concepts", [[("only", "behaviour")], [("no-concept-fallback", "behaviour")]])
def test_trivial_pr_validates_only_with_exactly_one_question(tmp_path, concepts):
    # the second fixture is the design's fallback for a PR with no concept: one listed behaviour concept
    slug = concepts[0][0]
    assert run(tmp_path, make_exam(concepts, [(slug, "choice")])).returncode == 0
    refused(run(tmp_path, make_exam(concepts, [])))
    refused(run(tmp_path, with_extra_question(make_exam(concepts, [(slug, "choice")]), "ghost")))


def test_zero_concepts_and_zero_questions_is_refused(tmp_path):
    refused(run(tmp_path, make_exam([], [])))


def twelve():
    kinds = ["why"] * 2 + ["concept"] * 2 + ["architecture"] * 2 + ["risk"] * 2 + ["behaviour"] * 4
    return [(f"k{i}", k) for i, k in enumerate(kinds)]


def choices(slugs):
    return [(s, "choice") for s in slugs]


def test_twelve_concepts_validate_with_six_questions_by_priority(tmp_path):
    cs = twelve()
    r = run(tmp_path, make_exam(cs, choices(s for s, _ in cs[:6])))
    assert r.returncode == 0, r.stderr


def test_twelve_concepts_with_seven_questions_is_refused(tmp_path):
    cs = twelve()
    refused(run(tmp_path, make_exam(cs, choices(s for s, _ in cs[:7]))), "question count 7", "1-6")


def test_risk_asked_while_a_why_is_dropped_is_refused(tmp_path):
    cs = twelve()
    asked = ["k0"] + [s for s, _ in cs[2:6]] + ["k6"]
    refused(run(tmp_path, make_exam(cs, choices(asked))), "concept k1: dropped")


@pytest.mark.parametrize("changed, cap", [(1, 2), (100, 2), (101, 4), (400, 4), (401, 6)])
def test_the_question_cap_follows_the_changed_lines_of_the_diff(tmp_path, changed, cap):
    cs = [(f"c{i}", "concept") for i in range(cap + 1)]
    diff = diff_of(changed)
    full = run(tmp_path, make_exam(cs, choices(s for s, _ in cs[:cap])), diff=diff)
    assert full.returncode == 0, full.stderr
    refused(run(tmp_path, make_exam(cs, choices(s for s, _ in cs)), diff=diff),
            f"question count {cap + 1} is outside the allowed range 1-{cap}")
    refused(run(tmp_path, make_exam(cs, choices(s for s, _ in cs[:cap - 1])), diff=diff),
            f"not asked, but only {cap - 1} of {cap} questions used")


def test_file_headers_and_context_lines_are_not_changed_lines(tmp_path):
    # 100 changed lines, plus a second file's headers and context: still the cap of 2
    diff = diff_of(100) + "diff --git a/b.py b/b.py\n--- a/b.py\n+++ b/b.py\n@@ -1 +1 @@\n same\n"
    cs = [(f"c{i}", "concept") for i in range(3)]
    refused(run(tmp_path, make_exam(cs, choices(s for s, _ in cs)), diff=diff), "allowed range 1-2")


def test_choice_options_with_different_word_counts_name_the_question(tmp_path):
    e = five()
    e["questions"][2]["options"] = ["alpha beta", "gamma", "zeta eta"]
    refused(run(tmp_path, e), "q3")


def with_extra_question(e, concept):
    q = question("q6", concept, "choice")
    e["questions"].append(q)
    e["key"]["q6"] = key_for(q)
    return e


def mut_dup_concept(e): return with_extra_question(e, "c-why")
def mut_unlisted(e): return with_extra_question(e, "ghost")
def mut_field(e): e["questions"][0]["hint"] = "x"
def mut_key_missing(e): del e["key"]["q2"]
def mut_key_extra(e): e["key"]["q9"] = copy.deepcopy(e["key"]["q3"])
def mut_answer(e): e["key"]["q3"]["answer"] = 7
def mut_hunk(e): e["key"]["q3"]["hunk"] = "+not in the diff"
def mut_repo(e): e["repo"] = "jesdi/other"
def mut_pr(e): e["pr"] = 241
def mut_sha(e): e["head_sha"] = "b" * 40
def mut_version(e): e["version"] = 2


@pytest.mark.parametrize("mutate,words", [
    (mut_dup_concept, ["c-why"]), (mut_unlisted, ["ghost"]), (mut_field, ["hint"]),
    (mut_key_missing, ["q2", "key"]), (mut_key_extra, ["q9", "key"]), (mut_answer, ["answer", "q3"]),
    (mut_hunk, ["hunk", "q3"]),
    (mut_repo, ["repo"]), (mut_pr, ["pr"]), (mut_sha, ["head_sha"]), (mut_version, ["version"]),
])
def test_each_broken_rule_is_refused_with_its_own_message(tmp_path, mutate, words):
    e = five()
    e = mutate(e) or e
    refused(run(tmp_path, e), *words)


def test_a_text_question_is_refused_and_choice_only_is_valid(tmp_path):
    cs = [("c-why", "why"), ("c-beh", "behaviour")]
    r = run(tmp_path, make_exam(cs, [("c-why", "text"), ("c-beh", "choice")]))
    refused(r)
    assert "question q1: a generated exam asks choice questions only, not text" in r.stderr.splitlines(), r.stderr
    ok = run(tmp_path, make_exam(cs, choices(["c-why", "c-beh"])))
    assert ok.returncode == 0, ok.stderr


def test_an_exam_breaking_three_rules_prints_all_three_errors(tmp_path):
    e = five()
    e["version"] = 2
    e["repo"] = "jesdi/other"
    e["head_sha"] = "b" * 40
    refused(run(tmp_path, e), "version", "repo", "head_sha")
    assert len([ln for ln in run(tmp_path, e).stderr.splitlines() if ln.strip()]) >= 3


def test_public_prints_only_what_the_page_may_see_and_still_serves_an_older_text_question(tmp_path):
    e = five()
    e["questions"][0] = question("q1", "c-why", "text")
    e["key"]["q1"] = key_for(e["questions"][0])
    r = run(tmp_path, e, command="public")
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out == {
        "version": 1, "repo": "jesdi/general-skills", "pr": 240, "head_sha": SHA,
        "questions": [{k: q[k] for k in ("id", "type", "prompt", "options") if k in q} for q in e["questions"]],
    }
    for word in ("key", "concepts", "answer", "rubric", "explanation", "hunk"):
        assert f'"{word}"' not in r.stdout


def mut_not_object(e): return [e]
def mut_questions_not_list(e): e["questions"] = {q["id"]: q for q in e["questions"]}
def mut_one_option(e): e["questions"][2]["options"] = ["alpha beta"]
def mut_mode(e): e["mode"] = "final"


@pytest.mark.parametrize("mutate,words", [
    (mut_not_object, ["exam must be a JSON object"]),
    (mut_questions_not_list, ["questions must be a list of objects"]),
    (mut_one_option, ["q3", "choice needs a list of options", "answer is not an index"]),
    (mut_mode, ["mode must be first, followup or delta", "differs from the request"]),
])
def test_each_shape_and_mode_rule_is_refused_with_its_own_message(tmp_path, mutate, words):
    e = five()
    e = mutate(e) or e
    refused(run(tmp_path, e), *words)


def mut_empty_id(e): e["questions"][2]["id"] = ""
def mut_empty_prompt(e): e["questions"][2]["prompt"] = ""
def mut_empty_option(e): e["questions"][2]["options"] = ["alpha beta", "", "zeta eta"]
def mut_kind(e): e["concepts"][4]["kind"] = "trivia"
def mut_listed_twice(e): e["concepts"].append(copy.deepcopy(e["concepts"][4]))
def mut_duplicate_options(e): e["questions"][2]["options"] = ["alpha beta", "alpha beta", "zeta eta"]
def mut_choice_rubric(e): e["key"]["q3"]["rubric"] = {"pass": "p", "partial": "q"}
def mut_explanation(e): e["key"]["q3"]["explanation"] = ""
def mut_empty_hunk(e): e["key"]["q3"]["hunk"] = ""
def mut_entry(e): e["key"]["q3"] = "the second option"


@pytest.mark.parametrize("mutate,message", [
    (mut_empty_id, "question '': id must be a non-empty string"),
    (mut_empty_prompt, "question q3: prompt must be a non-empty string"),
    (mut_empty_option, "question q3: options must be non-empty strings"),
    (mut_kind, f"concept c-beh: kind must be one of {KINDS}"),
    (mut_listed_twice, "concept c-beh: listed twice"),
    (mut_duplicate_options, "question q3: options contain duplicates"),
    (mut_choice_rubric, "key q3: choice question must not have a rubric"),
    (mut_explanation, "key q3: explanation must be non-empty"),
    (mut_empty_hunk, "key q3: hunk must be non-empty"),
    (mut_entry, "key q3: entry must be an object"),
])
def test_each_question_concept_and_key_rule_prints_its_exact_message(tmp_path, mutate, message):
    e = five()
    mutate(e)
    r = run(tmp_path, e)
    refused(r)
    assert message in r.stderr.splitlines(), r.stderr
