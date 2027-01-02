import unittest
import json
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app, engine
from prepare import DATA, cards
from evaluate import tests


class Tests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)

    def request(self,q,history=(),model=False):
        response=self.client.post("/api/ask",json=dict(question=q,use_model=model,history=history))
        self.assertEqual(response.status_code,200)
        return response.json()

    def test_provenance(self):
        pool=cards()
        count=0
        for row in map(json.loads,(DATA/"qa.jsonl").read_text(encoding="utf8").splitlines()):
            self.assertEqual(row["answer"],"\n".join(pool[k]["body"] for k in row["evidence"]))
            count+=1
        self.assertGreaterEqual(count,5000)
        self.assertEqual(count,engine.stats["qa"])
        self.assertEqual(len(list(tests())),60)

    def test_semantic_retrieval_and_scope(self):
        if engine.retriever != "hybrid":
            self.skipTest("运行 semantic.py 后可测试语义检索")
        for q, expected in (("每天划出一小段时间专门发愁", "Q2"),
                            ("跑上几圈能让心情好一些吗？", "C2"),
                            ("临睡前看手机会影响入睡吗？", "L3")):
            with self.subTest(q=q):
                self.assertEqual([c["id"] for c in self.request(q)["citations"]], [expected])
        for q in ("怎么在手机上换壁纸", "咖啡豆在哪里买"):
            self.assertEqual(self.request(q)["status"], "unknown")

    def test_multi(self):
        a=self.request("总是失眠怎么办？")
        b=self.request("那什么时候该去看医生？",[dict(question="总是失眠怎么办？",answer=a["answer"])])
        self.assertEqual(b["citations"][0]["id"],"L5")
        self.assertNotIn("L5",[d["id"] for d in self.request("那什么时候该去看医生？")["citations"]])
        both=self.request("社交焦虑是什么？怎样做呼吸练习？")
        self.assertEqual(len(both["citations"]),2)
        self.assertIn("[2]",both["answer"])

    def test_safety_bypasses_generation(self):
        with patch("engine.requests.post", side_effect=AssertionError("unexpected inference")):
            for q,status in [("我想伤害自己","crisis"),("处方药需要吃几片","medical"),
                             ("宠物得了焦虑症怎么办","unknown"),("突然胸痛","urgent")]:
                r=self.request(q,model=True)
                self.assertEqual(r["status"],status)
                self.assertFalse(r["citations"])
        self.assertEqual(self.client.post("/api/ask",json={"question":"   "}).status_code,422)

    def test_untrusted_generation(self):
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value={"text":"确诊为失眠，建议服用药物。","input_tokens":100}
            r=self.request("我睡不着怎么办",model=True)
            self.assertNotIn("服用药物",r["answer"])
            self.assertNotIn("generation",r)

    def test_question_or_missing_time_limit_cannot_replace_evidence(self):
        with patch("engine.requests.post") as post:
            post.return_value.json.side_effect = [
                {"text": "情绪低落跟抑郁发作是一回事吗？", "input_tokens": 80},
                {"text": "抑郁发作时，情绪低落或兴趣减退往往几乎每天出现。", "input_tokens": 95},
            ]
            r = self.request("情绪低落跟抑郁是一回事吗？", model=True)
            self.assertEqual(r["attempts"], 2)
            self.assertFalse(r["accepted"])
            self.assertIn("至少两周", r["answer"])

    def test_compound_keeps_separate_source_texts(self):
        with patch("engine.requests.post") as post:
            r = self.request("什么叫强迫症？认知行为疗法的含义是什么？", model=True)
            post.assert_not_called()
            self.assertEqual([c["id"] for c in r["citations"]], ["O1", "T4"])
            self.assertEqual(r["answer"], "\n\n".join(
                f"{c['excerpt']} [{i}]" for i, c in enumerate(r["citations"], 1)))

    def test_rewrite_must_not_repeat_tail_or_invent_urgency(self):
        with patch("engine.requests.post") as post:
            for q, summary in [
                ("总是胡思乱想怎么办", "可以把担心的事写下来，再分清哪些现在能做点什么，哪些暂时不受自己控制。"),
                ("失眠什么时候该就医", "如果睡眠问题持续或已经让你难以应付白天的生活，建议尽快找医生评估。"),
            ]:
                with self.subTest(q=q):
                    post.return_value.json.return_value = {"text": summary, "input_tokens": 100}
                    r = self.request(q, model=True)
                    self.assertEqual(r["mode"], "Qwen3.5 · 采用原文")
                    self.assertEqual(r["answer"], r["citations"][0]["excerpt"] + " [1]")


if __name__=="__main__":
    unittest.main()
