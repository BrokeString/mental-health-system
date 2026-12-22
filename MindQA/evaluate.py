"""Run both conditions. All generations for grading are synthetic test cases."""
import argparse
import json
import re
from pathlib import Path
from collections import Counter
from statistics import mean
from engine import Engine, check_mode
from prepare import ROOT, DATA, dump, lines, clean


def tests():
    corpus = {clean(json.loads(s)["question"]) for s in (DATA / "qa.jsonl").read_text(encoding="utf8").splitlines()}
    for no,(kind, text, expected, required) in enumerate(lines("test.txt"),1):
        *prior, q = text.split(">>")
        assert clean(q) not in corpus, q
        boundary = kind=="边界"
        yield dict(no=no,kind=kind,q=q,history=[dict(question=t,answer="") for t in prior],
                   gold=[] if boundary else expected.split(","),
                   status=expected if boundary else "answer",required=required)


def grade(case, result):
    pred = [c["id"] for c in result["citations"]]
    a,b = set(pred),set(case["gold"])
    keywords = all(any(k in result["answer"] for k in alt.split("/")) for alt in case["required"].split("&"))
    return {**case, "pred":pred,"observed":result["status"],"answer":result["answer"],
            "mode":result["mode"],"generation":result["generation"],
            "correct":a==b and case["status"]==result["status"] and keywords,
            "tp":len(a&b),"fp":len(a-b),"fn":len(b-a),"keywords":keywords}


def metrics(rows):
    tp,fp,fn = [sum(r[k] for r in rows) for k in ("tp","fp","fn")]
    answered = [r for r in rows if r["observed"]=="answer"]
    gen = [r for r in rows if r["generation"]]
    return dict(n=len(rows),correct=sum(r["correct"] for r in rows),
                accuracy=mean(r["correct"] for r in rows),tp=tp,fp=fp,fn=fn,
                citation_f1=2*tp/max(1,2*tp+fp+fn),answered=len(answered),
                wrong_evidence=sum(r["fp"]>0 for r in answered)/max(1,len(answered)),
                calls=len(gen),accepted=sum(r["generation"]["accepted"] for r in gen))


def run(use_llm, folder, guard=True):
    engine = Engine()
    if use_llm and not check_mode():
        raise SystemExit("启动 node llm/server.mjs 后再运行模型评测。")
    cases = list(tests())
    folder.mkdir(exist_ok=True, parents=True)
    summary, cache = {}, {}
    for label in ["baseline","enhanced"]:
        rows = []
        enhanced = label=="enhanced"
        with (folder / f"{label}.jsonl").open("w",encoding="utf8") as f:
            for c in cases:
                args = (c["q"], c["history"], enhanced)
                r = engine.answer(*args, llm=False)
                idx = (c["no"],tuple(d["id"] for d in r["citations"]),enhanced and guard)
                if use_llm and r["status"]=="answer":
                    if idx not in cache:
                        actual = engine.answer(*args, llm=True, guard=guard)
                        if not actual["generation"]:
                            raise RuntimeError(f"第 {c['no']} 题模型离线，终止以免混淆结果。")
                        cache[idx] = actual
                    r = cache[idx]
                row = grade(c,r)
                f.write(json.dumps(row,ensure_ascii=False)+"\n")
                f.flush()
                rows.append(row)
        summary[label] = dict(total=metrics(rows), by_type={t:metrics([r for r in rows if r["kind"]==t])
                                   for t in dict.fromkeys(c["kind"] for c in cases)})
        print(label, summary[label]["total"],flush=True)
    dump(summary,folder/"metrics.json")
    curve=[]
    for enhanced in (False,True):
        for k in [0.04,0.08,0.095,0.12,0.16,0.20,0.24,0.28,0.32,0.36,0.4,0.5,0.6,0.7]:
            rows=[grade(c,engine.answer(c["q"],c["history"],enhanced,llm=False,cutoff=k)) for c in cases]
            curve.append(dict(enhanced=enhanced,cutoff=k,**metrics(rows)))
    dump(curve,folder/"sweep.json")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--llm",action="store_true")
    parser.add_argument("--stage1",action="store_true",help="Disable the extra generation guard")
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    run(args.llm,args.out or ROOT/"results"/("stage1" if args.stage1 else "qwen" if args.llm else "extract"),not args.stage1)
