"""Check published question references without loading paper contents into context."""

import argparse
import json
import re
from pathlib import Path


SUBJECTS = {
    "CHEM": "0620",
    "PHYS": "4PH1",
    "BUS": "0450",
    "ISL": "0493",
    "MATH": "0580",
}
REFERENCE = re.compile(
    r"^(?P<code>\d{4}|4PH1)/(?P<paper>\d{1,2}|[12]PR?)/"
    r"(?P<session>F/M|M/J|O/N|JAN|JUN|NOV)/(?P<year>\d{2}|20\d{2})"
    r"\s+Q(?P<question>\d+)(?P<parts>(?:\([a-z0-9]+\))*(?:[-–](?:Q?\d+)?(?:\([a-z0-9]+\))+)?|[-–]Q?\d+)$", re.I
)


def audit(root: Path, subject: str) -> dict:
    base = root / f"papers_{subject}_text"
    files = sorted(base.glob("paper*/CLASSIFIED/chapter*.txt"))
    errors = []
    identities = set()
    entries = 0
    cross_topic = 0
    for path in files:
        seen = set()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            if re.fullmatch(r'Chapter \d+: .+', line):
                continue
            entries += 1
            location = f"{path.relative_to(root)}:{number}"
            match = REFERENCE.fullmatch(line)
            if not match:
                errors.append({"location": location, "error": "invalid reference", "value": line})
                continue
            fields = match.groupdict()
            if fields["code"].upper() != SUBJECTS[subject]:
                errors.append({"location": location, "error": "wrong qualification", "value": line})
            if subject != "PHYS" and fields["session"].upper() not in {"F/M", "M/J", "O/N"}:
                errors.append({"location": location, "error": "invalid Cambridge session", "value": line})
            if int(fields["question"]) < 1:
                errors.append({"location": location, "error": "invalid question number", "value": line})
            year = int(fields["year"])
            year = year + 2000 if year < 100 else year
            component = fields["paper"].upper()
            paper = int(component[0]) if len(component) > 1 and component[0] != "0" else int(component)
            eligible = True
            if subject == "CHEM":
                eligible = paper in ({1, 3, 5, 6} if year <= 2015 else {2, 4, 5, 6})
            elif subject == "MATH":
                eligible = paper in {2, 4}
            elif subject in {"BUS", "ISL"}:
                eligible = paper in {1, 2}
            elif subject == "PHYS":
                eligible = component in {"1P", "1PR", "2P", "2PR"} and (
                    year > 2019 or year == 2019 and fields["session"].upper() in {"M/J", "JUN", "O/N", "NOV"}
                )
            if not eligible:
                errors.append({"location": location, "error": "ineligible tier/component/year", "value": line})
            expected_group = paper
            if subject == "CHEM" and year <= 2015:
                expected_group = {1: 2, 3: 4}.get(paper, paper)
            if path.parent.parent.name != f"paper{expected_group}":
                errors.append({"location": location, "error": "incorrect component group", "value": line})
            identity = (fields["code"].upper(), component, fields["session"].upper(), year,
                        fields["question"], fields["parts"].lower())
            if identity in seen:
                errors.append({"location": location, "error": "duplicate within chapter", "value": line})
            elif identity in identities:
                cross_topic += 1
            seen.add(identity)
            identities.add(identity)
    return {
        "subject": subject, "qualification": SUBJECTS[subject], "chapter_files": len(files),
        "entries": entries, "unique_question_references": len(identities),
        "cross_topic_references": cross_topic, "errors": errors,
        "status": "invalid" if errors else "checked" if files else "no_published_classifications",
        "scope": "Reference identity/tier checks only; content correctness and coverage require subject audits.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--subject", choices=SUBJECTS, action="append")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = [audit(args.root, subject) for subject in args.subject or SUBJECTS]
    output = json.dumps(results, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")
    return int(any(result["errors"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
