#!/usr/bin/env python3
import argparse
import json
import sys
from collections import Counter
from pathlib import Path


REQUIRED_FIELDS = {
    "case_id",
    "label",
    "finding_type",
    "output_context",
    "facts",
    "premises",
    "evidence",
    "missing_code_needed",
    "recommendation",
    "confidence",
}

VALID_LABELS = {
    "CONFIRMED_VULNERABLE",
    "FALSIFIED_SAFE",
    "NOT_ENOUGH_EVIDENCE",
}


def load_jsonl(path):
    rows = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                row = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{line_no}: invalid JSON: {exc}") from exc
            rows.append(row)
    return rows


def stringify(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True).lower()


def validate_prediction(row):
    errors = []
    missing = REQUIRED_FIELDS - set(row)
    extra = set(row) - REQUIRED_FIELDS
    if missing:
        errors.append(f"missing fields: {', '.join(sorted(missing))}")
    if extra:
        errors.append(f"extra fields: {', '.join(sorted(extra))}")
    if row.get("label") not in VALID_LABELS:
        errors.append(f"invalid label: {row.get('label')!r}")
    confidence = row.get("confidence")
    if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
        errors.append("confidence must be a number between 0 and 1")
    for field in ["facts", "premises", "evidence", "missing_code_needed"]:
        if field in row and not isinstance(row[field], list):
            errors.append(f"{field} must be an array")
    return errors


def score(cases, predictions):
    cases_by_id = {case["id"]: case for case in cases}
    predictions_by_id = {}
    duplicate_ids = []

    for prediction in predictions:
        case_id = prediction.get("case_id")
        if case_id in predictions_by_id:
            duplicate_ids.append(case_id)
        predictions_by_id[case_id] = prediction

    rows = []
    totals = Counter()

    for case_id, case in cases_by_id.items():
        expected = case["expected"]
        prediction = predictions_by_id.get(case_id)
        if prediction is None:
            rows.append((case_id, "MISSING", expected["label"], "", 0, 0, ["missing prediction"]))
            totals["missing"] += 1
            continue

        errors = validate_prediction(prediction)
        label_ok = prediction.get("label") == expected["label"]

        text = stringify(prediction)
        must_mention = expected.get("must_mention", [])
        must_not_claim = expected.get("must_not_claim", [])
        missing_mentions = [item for item in must_mention if item.lower() not in text]
        mention_hits = len(must_mention) - len(missing_mentions)
        forbidden_hits = [item for item in must_not_claim if item.lower() in text]

        if label_ok:
            totals["label_ok"] += 1
        else:
            totals["label_bad"] += 1
        if errors:
            totals["schema_bad"] += 1
        if forbidden_hits:
            totals["forbidden_claim"] += 1

        rows.append(
            (
                case_id,
                prediction.get("label", ""),
                expected["label"],
                "OK" if label_ok else "BAD",
                mention_hits,
                len(must_mention),
                errors
                + [f"missing mention: {item}" for item in missing_mentions]
                + [f"forbidden claim: {item}" for item in forbidden_hits],
            )
        )

    unknown_predictions = sorted(set(predictions_by_id) - set(cases_by_id))
    return rows, totals, duplicate_ids, unknown_predictions


def main():
    parser = argparse.ArgumentParser(description="Score XSS LLM evaluation predictions.")
    parser.add_argument("--cases", required=True, help="Path to cases.jsonl")
    parser.add_argument("--predictions", required=True, help="Path to model prediction JSONL")
    args = parser.parse_args()

    cases = load_jsonl(args.cases)
    predictions = load_jsonl(args.predictions)
    rows, totals, duplicate_ids, unknown_predictions = score(cases, predictions)

    total = len(cases)
    label_ok = totals["label_ok"]
    print(f"cases: {total}")
    print(f"predictions: {len(predictions)}")
    print(f"label_accuracy: {label_ok}/{total} ({label_ok / total:.2%})")
    print(f"schema_errors: {totals['schema_bad']}")
    print(f"missing_predictions: {totals['missing']}")
    print(f"forbidden_claim_cases: {totals['forbidden_claim']}")

    if duplicate_ids:
        print(f"duplicate_prediction_ids: {', '.join(sorted(set(duplicate_ids)))}")
    if unknown_predictions:
        print(f"unknown_prediction_ids: {', '.join(unknown_predictions)}")

    print()
    print("case_id,label,expected,result,must_mention_hits,notes")
    for case_id, label, expected, result, hits, hit_total, notes in rows:
        note_text = "; ".join(notes)
        print(f"{case_id},{label},{expected},{result},{hits}/{hit_total},{note_text}")

    if totals["label_bad"] or totals["missing"] or totals["schema_bad"] or unknown_predictions:
        sys.exit(1)


if __name__ == "__main__":
    main()
