import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET


def _get_num(cfg_text, key, default):
    match = re.search(rf"^\s*{re.escape(key)}\s*:\s*([-+]?\d+(?:\.\d+)?)\s*$", cfg_text, re.M)
    return float(match.group(1)) if match else float(default)


def _get_bool(cfg_text, key, default):
    match = re.search(rf"^\s*{re.escape(key)}\s*:\s*(true|false)\s*$", cfg_text, re.M | re.I)
    return (match.group(1).lower() == "true") if match else default


def load_iris_config(config_path):
    cfg_path = Path(config_path)
    cfg_text = cfg_path.read_text(encoding="utf-8") if cfg_path.exists() else ""
    return {
        "threshold": _get_num(cfg_text, "threshold", 80),
        "delta_threshold": _get_num(cfg_text, "delta_threshold", -2),
        "enforce": _get_bool(cfg_text, "enforce", True),
        "fail_open_on_missing_base": _get_bool(cfg_text, "fail_open_on_missing_base", True),
    }


def read_changed_files(changed_files_path):
    path = Path(changed_files_path)
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _parse_jacoco(xml_path, changed_files):
    tree = ET.parse(xml_path)
    root = tree.getroot()

    line_counter = None
    for counter in root.findall("counter"):
        if counter.get("type") == "LINE":
            line_counter = counter
            break
    if line_counter is None:
        return None

    missed = float(line_counter.get("missed", "0"))
    covered = float(line_counter.get("covered", "0"))
    total = covered + missed
    pct = (covered * 100.0 / total) if total > 0 else 0.0

    uncovered_methods = []
    changed_basenames = {Path(p).name for p in changed_files}
    for pkg in root.findall("package"):
        pkg_name = pkg.get("name", "").replace("/", ".")
        for cls in pkg.findall("class"):
            source_file = cls.get("sourcefilename", "")
            if changed_basenames and source_file and source_file not in changed_basenames:
                continue
            class_name = cls.get("name", "").split("/")[-1]
            for method in cls.findall("method"):
                method_name = method.get("name", "")
                line_missed = None
                line_cov = None
                for ctr in method.findall("counter"):
                    if ctr.get("type") == "LINE":
                        line_missed = int(ctr.get("missed", "0"))
                        line_cov = int(ctr.get("covered", "0"))
                        break
                if line_missed is not None and line_cov == 0 and line_missed > 0:
                    uncovered_methods.append(f"{pkg_name}.{class_name}#{method_name}")

    return pct, uncovered_methods


def _parse_cobertura(xml_path):
    tree = ET.parse(xml_path)
    root = tree.getroot()
    line_rate = root.attrib.get("line-rate")
    if line_rate is None:
        return None
    return float(line_rate) * 100.0, []


def _parse_pytest_json(json_path):
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    totals = data.get("totals", {})
    if "percent_covered" in totals:
        return float(totals["percent_covered"]), []
    if "percent_covered_display" in totals:
        return float(str(totals["percent_covered_display"]).replace("%", "")), []
    covered = float(totals.get("covered_lines", 0))
    num = float(totals.get("num_statements", 0))
    pct = (covered * 100.0 / num) if num else 0.0
    return pct, []


def _parse_istanbul(json_path):
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    pcts = []
    for _, file_obj in data.items():
        statements = file_obj.get("s", {})
        if not statements:
            continue
        total = len(statements)
        covered = sum(1 for _, value in statements.items() if int(value) > 0)
        pcts.append((covered * 100.0 / total) if total else 0.0)
    return (sum(pcts) / len(pcts) if pcts else 0.0), []


def detect_and_parse(search_root, changed_files):
    root = Path(search_root)
    if not root.exists():
        return None

    candidates = [
        ("jacoco", list(root.rglob("jacoco.xml"))),
        ("pytest-cov", list(root.rglob("coverage.json"))),
        ("istanbul", list(root.rglob("coverage-final.json"))),
        ("coverlet", list(root.rglob("coverage.cobertura.xml"))),
    ]

    for fmt, files in candidates:
        if not files:
            continue
        file_path = files[0]
        if fmt == "jacoco":
            parsed = _parse_jacoco(file_path, changed_files)
        elif fmt == "pytest-cov":
            parsed = _parse_pytest_json(file_path)
        elif fmt == "istanbul":
            parsed = _parse_istanbul(file_path)
        else:
            parsed = _parse_cobertura(file_path)

        if parsed is not None:
            pct, uncovered = parsed
            return {
                "format": fmt,
                "coverage": round(float(pct), 2),
                "uncovered_methods": uncovered[:20],
                "source_file": str(file_path),
            }

    return None


def evaluate_coverage(config_path, head_path, base_path, changed_files_path):
    cfg = load_iris_config(config_path)
    changed_files = read_changed_files(changed_files_path)
    head = detect_and_parse(head_path, changed_files)
    base = detect_and_parse(base_path, changed_files)

    result = {
        "threshold": cfg["threshold"],
        "delta_threshold": cfg["delta_threshold"],
        "enforce": cfg["enforce"],
        "fail_open_on_missing_base": cfg["fail_open_on_missing_base"],
        "head": head,
        "base": base,
        "gate": "warn",
        "reason": "",
        "delta": None,
    }

    if not head:
        result["gate"] = "warn" if (not cfg["enforce"] or cfg["fail_open_on_missing_base"]) else "fail"
        result["reason"] = "No usable head coverage artifact was found."
        return result

    delta = None
    if base:
        delta = round(head["coverage"] - base["coverage"], 2)
        result["delta"] = delta

    below_threshold = head["coverage"] < cfg["threshold"]
    below_delta = delta is not None and delta < cfg["delta_threshold"]

    if below_threshold or below_delta:
        result["gate"] = "fail" if cfg["enforce"] else "warn"
        parts = []
        if below_threshold:
            parts.append(f"Coverage {head['coverage']}% is below threshold {cfg['threshold']}%")
        if below_delta:
            parts.append(f"Coverage delta {delta}% is below allowed {cfg['delta_threshold']}%")
        result["reason"] = "; ".join(parts)
    else:
        if base is None and not cfg["fail_open_on_missing_base"]:
            result["gate"] = "warn" if not cfg["enforce"] else "fail"
            result["reason"] = "Base coverage artifact is missing and fail-open is disabled."
        else:
            result["gate"] = "pass"
            result["reason"] = "Coverage gate passed."

    return result


def write_github_outputs(output_path, result):
    if not output_path:
        return
    coverage = ""
    fmt = ""
    delta = ""
    if result.get("head"):
        coverage = str(result["head"].get("coverage", ""))
        fmt = str(result["head"].get("format", ""))
    if result.get("delta") is not None:
        delta = str(result["delta"])

    with open(output_path, "a", encoding="utf-8") as fh:
        fh.write(f"gate={result.get('gate', '')}\n")
        fh.write(f"reason={result.get('reason', '')}\n")
        fh.write(f"coverage={coverage}\n")
        fh.write(f"delta={delta}\n")
        fh.write(f"format={fmt}\n")
