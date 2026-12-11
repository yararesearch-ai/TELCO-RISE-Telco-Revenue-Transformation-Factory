"""Guard test enforcing AGENTS.md Rule 7: zero em dashes (U+2014) in the project."""

from pathlib import Path

_SKIP_DIRS = {
    ".git",
    ".venv",
    "node_modules",
    ".svelte-kit",
    "build",
    ".pytest_cache",
    ".ruff_cache",
    ".agent-runtime",
    ".pnpm-store",
    "src/telco_rise.egg-info",
}


def test_no_em_dashes_anywhere_in_project() -> None:
    root = Path(".")
    offenders: list[str] = []
    for path in sorted(root.rglob("*")):
        rel = path.as_posix()
        if (
            not path.is_file()
            or any(part in _SKIP_DIRS for part in path.parts)
            or rel.startswith("src/telco_rise.egg-info/")
        ):
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if "\u2014" in content:
            offenders.append(rel)
    assert offenders == [], f"Found forbidden U+2014 em dashes in: {offenders}"
