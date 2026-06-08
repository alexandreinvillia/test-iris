from pathlib import Path
import sys


def main():
    failures = []

    targets = []
    targets.extend(Path("agents").glob("*.md"))
    targets.extend(Path("skills").glob("*/SKILL.md"))

    for path in targets:
        text = path.read_text(encoding="utf-8", errors="replace")
        if not text.startswith("---\n"):
            failures.append(f"{path}: missing opening frontmatter delimiter")
            continue

        end = text.find("\n---\n", 4)
        if end == -1:
            failures.append(f"{path}: missing closing frontmatter delimiter")
            continue

        header = text[4:end].strip()
        if "name:" not in header:
            failures.append(f"{path}: frontmatter missing name field")
        if "description:" not in header:
            failures.append(f"{path}: frontmatter missing description field")

    if failures:
        for failure in failures:
            print(failure)
        return 1

    print("Customization contracts look valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
