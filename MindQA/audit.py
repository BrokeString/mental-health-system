"""Recalculate the evidence-consistency audit for the bundled predictions.

The labels describe these texts only. A changed prediction requires a fresh
review, never silently reuse a row number for different generated content.
"""
import hashlib
import json
from prepare import ROOT, dump, cards
from engine import read

out=ROOT/"results"
docs=cards()
labels=read(out/"reviews.json")
audit={}
for model in ("baseline","enhanced"):
    reviewed=[]
    for row in map(json.loads,(out/"qwen"/f"{model}.jsonl").read_text(encoding="utf8").splitlines()):
        if row["observed"]!="answer":
            continue
        text=row["answer"]
        if row["generation"]["accepted"]:
            key=f"{model}-{row['no']}"
            item=labels[key]
            assert hashlib.sha256(text.encode()).hexdigest()==item["sha256"], "输出发生变化，请重新审阅 "+key
            verdict,reason=item["unsupported"],item["note"]
        else:
            expected="\n\n".join(docs[k]["body"]+f" [{i}]" for i,k in enumerate(row["pred"],1))
            assert expected==text
            verdict,reason=False,"与所引条目逐字一致"
        reviewed.append(dict(no=row["no"],unsupported=verdict,reason=reason))
    errors=sum(r["unsupported"] for r in reviewed)
    audit[model]=dict(n=len(reviewed),unsupported=errors,rate=errors/len(reviewed),details=reviewed)
    print(model,errors,len(reviewed))
dump(audit,out/"audit.json")
