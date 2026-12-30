"""Evaluate independent clip reviews offline. Standard Python only."""
import csv
import json
import sys
from pathlib import Path


def read_rows(path, field, allowed):
    result = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        for n, row in enumerate(csv.DictReader(stream), 2):
            key = (row.get("clip_id") or "").strip()
            value = (row.get(field) or "").strip()
            if not key or key in result or value not in allowed:
                raise ValueError(f"{path}: invalid or duplicate row {n}")
            result[key] = value
    if not result:
        raise ValueError(f"{path}: no rows")
    return result


def evaluate(reference, reviews):
    if reference.keys() != reviews.keys():
        raise ValueError("Clip IDs differ between reference and reviews")
    matrix = {r: dict.fromkeys(("yes", "no", "unsure", "unreadable"), 0)
              for r in ("yes", "no")}
    for key, truth in reference.items():
        matrix[truth][reviews[key]] += 1
    def rate(row, choice):
        total = sum(row.values()) - row["unreadable"]
        return round(row[choice] / total, 4) if total else None
    return {
        "clips": len(reference), "counts": matrix,
        "missed": matrix["yes"]["no"], "false_alerts": matrix["no"]["yes"],
        "confirmed_positive_fraction": rate(matrix["yes"], "yes"),
        "confirmed_negative_fraction": rate(matrix["no"], "no"),
        "second_review": [k for k,v in reviews.items() if v == "unsure"],
        "unreadable": [k for k,v in reviews.items() if v == "unreadable"]
    }


def run(folder):
    folder = Path(folder)
    reference = read_rows(folder / "reference.csv", "reference", {"yes","no"})
    reviews = read_rows(folder / "reviews.csv", "decision", {"yes","no","unsure","unreadable"})
    report = json.dumps(evaluate(reference, reviews), indent=2, ensure_ascii=False)
    (folder / "report.json").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv)>1 else "private")
