"""The changelog for a release. Blood cannot build a file into a program, so the program has a copy of CHANGELOG.md in updates/history.blood.
Usage: python3 tools/changelog.py            writes that copy. Run it when a version gets its section
       python3 tools/changelog.py notes V    prints what CHANGELOG.md says about version V, for its release page. Fails when that is nothing"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COPY = f"{ROOT}/updates/history.blood"
HEAD = '''/// What CHANGELOG.md says about this version and those before it. Written by tools/changelog.py, so change CHANGELOG.md instead.
namespace vitals.updates

pub const HISTORY: str = """
'''


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def sections(text):
    """Version and the text below it, in the order of the file. What is not released yet is left out."""
    parts = re.split(r"^## (.*)\n", text, flags=re.M)[1:]
    return [(title, body.strip()) for title, body in zip(parts[::2], parts[1::2]) if re.match(r"\d+\.\d+\.\d+ \(\d{4}-\d\d-\d\d\)$", title)]


def copy_of(text):
    released = "\n\n".join(f"## {title}\n\n{body}" for title, body in sections(text))
    return HEAD + released.replace("\\", "\\\\").replace("$", "$$").replace('"""', '\\"\\"\\"') + '\n"""\n'


def notes(text, version):
    return next((body for title, body in sections(text) if title.split()[0] == version), "")


if __name__ == "__main__":
    changelog = read(f"{ROOT}/CHANGELOG.md")
    if sys.argv[1:2] == ["notes"] and len(sys.argv) == 3:
        found = notes(changelog, sys.argv[2])
        if not found:
            sys.exit(f"CHANGELOG.md has no section such as: ## {sys.argv[2]} (2026-12-30)")
        print(found)
    elif len(sys.argv) == 1:
        with open(COPY, "w", encoding="utf-8") as f:
            f.write(copy_of(changelog))
    else:
        sys.exit(__doc__)
