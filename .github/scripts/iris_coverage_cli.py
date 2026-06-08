import argparse
import json
import os
from pathlib import Path

from iris_coverage_lib import evaluate_coverage, write_github_outputs


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate Iris coverage gate from artifacts.")
    parser.add_argument("--config", default=".github/iris-config.yml")
    parser.add_argument("--head-path", default=".iris-artifacts/head")
    parser.add_argument("--base-path", default=".iris-artifacts/base")
    parser.add_argument("--changed-files", default="changed-files.txt")
    parser.add_argument("--json-output", default="")
    parser.add_argument("--github-output", default="")
    return parser.parse_args()


def main():
    args = parse_args()
    result = evaluate_coverage(
        config_path=args.config,
        head_path=args.head_path,
        base_path=args.base_path,
        changed_files_path=args.changed_files,
    )

    if args.json_output:
        Path(args.json_output).write_text(json.dumps(result, indent=2), encoding="utf-8")

    output_path = args.github_output or os.environ.get("GITHUB_OUTPUT", "")
    write_github_outputs(output_path, result)


if __name__ == "__main__":
    main()
