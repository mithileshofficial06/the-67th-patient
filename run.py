"""The 67th Patient. One command runs everything:

    python run.py path/to/folder              clean, hide, test and answer
    python run.py path/to/folder --break age  plant one bug and watch it get caught
    python run.py path/to/folder --break all  plant every bug, one at a time
    python run.py path/to/folder --show-small show a number under 10 too, for a small test folder
    python run.py path/to/folder --serve      run, then open the page and the query API
    python run.py --serve                     open them again without a new run
"""
import argparse
import json
import sys
from pathlib import Path

from core import pipeline, private
from core.load import FolderError
from core.question import QuestionError, read_question

HERE = Path(__file__).parent


def show(report):
    twins = report["twins"]
    print(f"\n{report['question']}\n")
    for file in report.get("files", []):
        print(f"  {file['file']:<18}{file['rows']:>11,} rows {file['kept']:>11,} kept {sum(file['set_aside'].values()):>8,} set aside")
        for reason, rows in file["set_aside"].items():
            print(f"{'':<54}{rows:>8,} {reason}")
    rules = {rule: rows for rule, rows in (report.get("changed", {}) | report.get("noted", {})).items() if rows}
    if rules:
        print("\n  What the rules did, in rows")
        for rule, rows in rules.items():
            print(f"  {rows:>11,}  {rule}")
    print(f"\n  Hidden twins right   {sum(t['right'] for t in twins)} of {len(twins)}")
    if "leaks" in report:
        print(f"  Personal details     {report['leaks']} found in the output")
    print(f"  Time                 {report['seconds']} seconds\n")
    if report["status"] == "released":
        print(f"  ANSWER: {report['answer']} patients\n")
    elif report["status"] == "refused" and report["answer"] is None:
        print("  REFUSED: fewer than 10 patients match, so the number is not shown.")
        print("  Is this a small test folder? Add --show-small to see the number on this screen.\n")
    elif report["status"] == "refused":
        print(f"  ANSWER: {report['answer']} patients. A number under 10 is only shown here and is not in any file.\n")
    else:
        print("  ANSWER WITHHELD. The pipeline failed its own test:")
        for problem in report["problems"]:
            print(f"    - {problem}")
        print()


def show_bugs(folder, q, key, wanted, out):
    print("\nPlanting bugs, one at a time. An ordinary pipeline would print its number either way.\n")
    results = []
    for bug in pipeline.try_bugs(folder, q, key, wanted):
        results.append(bug)
        number = f"still {bug['number_in_public']}" if bug["same_number"] else "changed"
        print(f"  {'BLOCKED' if bug['caught'] else 'MISSED ':<9}{bug['key']:<16}{number:<10}  {bug['what']}")
        if bug["caught"]:
            print(f"{'':<11}caught by {bug['problems'][0]}")
    if not results:
        sys.exit(f"There is no bug called {wanted!r}. Use --break all to see them.")
    silent = [bug for bug in results if bug["same_number"]]
    print(f"\n  {len(silent)} of {len(results)} broken versions print the same number as the correct one.")
    print(f"  {sum(b['caught'] for b in results)} of {len(results)} were blocked.\n")
    if wanted == "all":
        out.mkdir(parents=True, exist_ok=True)
        (out / "bugs.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


def open_page(out, key):
    from core.api import serve      # only needed here, and slow to load
    serve(out, key)


def main():
    parser = argparse.ArgumentParser(description="A clinical data pipeline that tests itself on every run.")
    parser.add_argument("folder", type=Path, nargs="?", help="folder with patients.csv, conditions.csv, medications.csv and observations.csv")
    parser.add_argument("--question", type=Path, default=HERE / "question.json", help="the research question (default: question.json)")
    parser.add_argument("--out", type=Path, default=HERE / "out", help="where to write the results (default: out)")
    parser.add_argument("--break", dest="bug", metavar="BUG", help="plant one bug, or 'all'")
    parser.add_argument("--show-small", action="store_true", help="show a number under 10 on this screen, for a small test folder")
    parser.add_argument("--serve", action="store_true", help="open the query page after the run")
    args = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")      # some Windows consoles cannot print every letter
    key = private.secret_key(HERE / "secret.key")
    if args.folder is None:
        if not args.serve:
            parser.error("which folder? For example: python run.py path/to/folder")
        return open_page(args.out, key)
    try:
        q = read_question(args.question)
        if args.bug:
            return show_bugs(args.folder, q, key, args.bug, args.out)
        report = pipeline.run(args.folder, args.out, q, key, args.show_small)
    except (FolderError, QuestionError) as error:
        sys.exit(f"Cannot run: {error}")
    show(report)
    if args.serve:
        open_page(args.out, key)
    sys.exit(1 if report["status"] == "withheld" else 0)


if __name__ == "__main__":
    main()
