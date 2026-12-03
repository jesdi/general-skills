from check_mermaid import PROBE, blocks, check, render

BODY = "## Flow\n\n```mermaid\nflowchart LR\n  a --> b\n```\n\n```diff\n+x\n```\n\n```mermaid  \nBROKEN\n```\n"


def test_blocks_takes_only_mermaid_fences():
    assert blocks(BODY) == ["flowchart LR\n  a --> b\n", "BROKEN\n"]


def test_all_blocks_parse():
    assert check(BODY, render=lambda source: None) == (0, [])


def test_broken_block_is_named():
    assert check(BODY, render=lambda source: "Parse error" if "BROKEN" in source else None) == (
        1, ["block 2: Parse error"])


def test_unavailable_tool_is_not_a_parse_failure():
    code, lines = check(BODY, render=lambda source: "no chromium")
    assert code == 2 and "not parse-checked" in lines[0]


def test_body_without_diagrams_never_runs_the_tool():
    def boom(source):
        raise AssertionError(source)
    assert check("## Why\n\ntypo\n", render=boom) == (0, [])
    assert PROBE.startswith("flowchart")


def npx(monkeypatch, tmp_path, script):
    """A fake npx, first on PATH."""
    fake = tmp_path / "npx"
    fake.write_text("#!/bin/sh\n" + script)
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))


def test_render_passes_a_diagram_the_tool_renders(monkeypatch, tmp_path):
    npx(monkeypatch, tmp_path, "/bin/cat \"$5\" > /dev/null\n")
    assert render(PROBE) is None


def test_render_returns_the_parse_error_without_the_stack(monkeypatch, tmp_path):
    npx(monkeypatch, tmp_path, "echo 'Error: Parse error on line 2:' >&2\necho '    at fromText (x.mjs:1:1)' >&2\nexit 1\n")
    assert render("BROKEN") == "Error: Parse error on line 2:"


def test_render_reports_a_missing_tool(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert "npx" in render(PROBE)
