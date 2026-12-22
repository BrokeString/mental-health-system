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


if __name__=="__main__":
    unittest.main()
