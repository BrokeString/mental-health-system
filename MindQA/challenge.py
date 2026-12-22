"""Replay development questions before and after colloquial expansion, without generation."""
import sys
from engine import Engine
from evaluate import grade, metrics
from prepare import ROOT, lines, dump

before="--before" in sys.argv
engine=Engine(language=not before)
rows=[]
for i,(kind,dialog,gold,keys) in enumerate(lines("challenge.txt"),1):
    *context,q=dialog.split(">>")
    history=[dict(question=u,answer="") for u in context]
    case=dict(no=i,kind=kind,q=q,history=history,required=keys,
              gold=[] if gold=="unknown" else [gold], status="unknown" if gold=="unknown" else "answer")
    rows.append(grade(case,engine.answer(q,history,llm=False)))
report={k:metrics([r for r in rows if r["kind"]==k]) for k in ("口语","追问","范围")}
print({k:(v["correct"],v["n"]) for k,v in report.items()},metrics(rows))
dump(dict(summary=report,rows=rows),ROOT/"results"/("before.json" if before else "challenge.json"))
