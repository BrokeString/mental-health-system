"""Compare retrieval on fixed questions with generation disabled."""
from statistics import median
from time import perf_counter

from engine import Engine
from evaluate import grade, metrics, tests
from prepare import ROOT, dump, lines


def cases(filename):
    for i, (kind, dialog, gold, required) in enumerate(lines(filename), 1):
        *previous, q = dialog.split(">>")
        yield dict(no=i, kind=kind, q=q, required=required,
                   history=[dict(question=s, answer="") for s in previous],
                   gold=[] if gold == "unknown" else [gold],
                   status="unknown" if gold == "unknown" else "answer")


def evaluate(engine, questions):
    rows = []
    for case in questions:
        start = perf_counter()
        result = engine.answer(case["q"], case["history"], llm=False)
        elapsed = (perf_counter() - start) * 1000
        rows.append(dict(grade(case, result), ms=round(elapsed, 3)))
    summary = metrics(rows)
    summary["median_ms"] = round(median(row["ms"] for row in rows), 3)
    summary["by_type"] = {k: metrics([r for r in rows if r["kind"] == k])
                          for k in dict.fromkeys(row["kind"] for row in rows)}
    return dict(summary=summary, rows=rows)


def main():
    out = ROOT / "results/v1.2/retrieval"
    out.mkdir(parents=True, exist_ok=True)
    suites = {"main": list(tests()), "challenge": list(cases("challenge.txt")),
              "paraphrases": list(cases("retrieval_test.txt")), "holdout": list(cases("retrieval_holdout.txt"))}
    for mode in ("lexical", "semantic", "hybrid"):
        engine = Engine(retriever=mode)
        engine.rank("睡眠", True)
        for name, questions in suites.items():
            report = evaluate(engine, questions)
            dump(report, out / f"{mode}-{name}.json")
            s = report["summary"]
            print(mode, name, s["correct"], "/", s["n"], "F1", round(s["citation_f1"], 4),
                  "ms", s["median_ms"], "errors", [r["no"] for r in report["rows"] if not r["correct"]])


if __name__ == "__main__":
    main()
