# Recorded runs of the `pr-exam` skill

Each directory holds the inputs and outputs of one headless session that followed `SKILL.md`, started
with the prompt the host uses (agent-ops `dispatcher/exam_runner.py`). One live run per mode:

- `typo-readme/`: `first`, on a typo-only README diff → `exam.json`, 1 question.
- `twelve-concepts/`: `first`, on a lease store with fencing tokens, a diff with 12 concepts and 61
  changed lines → `exam.json`, 2 questions on the two `why` concepts; the other 10 are listed but
  dropped by priority.
- `grading/`: `exam.json` is the twelve-concept exam as it was generated before exams became choice
  only: 8 questions, 3 of them `text`. One session grades the three `text` answers of an attempt
  (`request.json`, `questions.json`, `answers.json`) → `grades.json`. `attempt.json` holds every answer
  of that attempt; `score` on it fails the attempt and names four missed concepts.
- `followup/`: `followup`, on those four concepts, with the learning records `record` wrote for the
  failed attempt → `exam.json`, 4 new questions: a followup asks every missed concept, even past the
  cap of its diff.
- `delta-new-concept/`: `delta`, after a pass: the push adds a retry budget (`diff.patch` against
  `passed.diff`) → `exam.json`, 2 questions on concepts no earlier exam covered.
- `delta-nothing-new/`: `delta`, after a pass: the push only rewords a docstring and renames a
  variable → an empty `exam.json`.
- `tip-choice/`, `tip-text/`, `chat-answer/`: three live turns on the grading exam (a tip on a
  `choice` question, tip 1 on a `text` question, a `question` chat turn "what is the answer?"). Each has
  `turn.json`, `prompt.md` (what `context` prints for it) and `reply.md` (`claude -p --tools ''` on the prompt).

When exams became choice only, capped by the size of the diff and passed at 60%, the generated exams
were converted by hand: each `text` question became a `choice` question on the same concept, with the
same explanation and hunk, and `twelve-concepts/` kept only its two `why` questions. The attempt got
one more wrong answer, so it still fails at 60%, and `record` wrote the followup's records again. The
three turns were run again on the new Tips and Chat sections.

The requests are written as the host writes them, with paths made relative. Every generation run
finishes on `validate` exit 0. `test_skill_fixtures.py` checks the outputs again.
