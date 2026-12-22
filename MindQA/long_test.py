"""A single retrieval probe of the actual Qwen context, not a quality benchmark."""
import time
from pathlib import Path
import requests
from prepare import dump, ROOT

question = "请根据资料回答，聊天中最先提到的散步地点叫什么？"
start = time.monotonic()
body = dict(question=question, evidence="请从上下文中读取最早提到的地点。",
            history="我喜欢去青石湖公园散步。" + "今天心情平静，按时吃饭。" * 4900, limit=40)
response = requests.post("http://127.0.0.1:8766/generate", json=body, timeout=1200)
response.raise_for_status()
result = response.json()
result.update(seconds=round(time.monotonic()-start, 2), question=question,
              found="青石湖公园" in result["text"], expected="青石湖公园")
print(result)
(ROOT / "results").mkdir(exist_ok=True)
dump(result, ROOT / "results/long.json")
assert result["input_tokens"] > 32768 and result["found"]
