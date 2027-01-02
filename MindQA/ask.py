import argparse
from engine import Engine
from dialogue import chat
parser=argparse.ArgumentParser(description="对每个位置参数依次提问，保留本次运行内的上下文。")
parser.add_argument("questions",nargs="+")
parser.add_argument("--extract",action="store_true")
parser.add_argument("--baseline",action="store_true")
args=parser.parse_args()
engine=Engine() if args.baseline else Engine.local()
history=[]
for q in args.questions:
    r=(engine.answer(q,history,enhanced=False,llm=not args.extract) if args.baseline
       else chat(engine,q,history,llm=not args.extract))
    print(q, r["mode"], r["answer"], sep="\n")
    for i,d in enumerate(r["citations"],1):
        print(f'[{i}]',d["org"],d["id"],d["title"],d["url"])
    history.append({"question":q,"answer":r["answer"],"state":r.get("state","")})
