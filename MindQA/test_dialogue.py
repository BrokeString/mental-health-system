"""Interaction checks around the knowledge retrieval evaluation."""
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import app


class Dialogue(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        self.history=[]

    def say(self,text,llm=False):
        result=self.client.post("/api/ask",json={"question":text,"history":self.history,"use_model":llm})
        self.assertEqual(result.status_code,200)
        data=result.json()
        self.history.append({"question":text,"answer":data["answer"],"state":data.get("state","")})
        return data

    def test_two_meanings(self):
        for start,choice,expected in [
            ("有的恶心","1","body"),("恶心","后者","feeling"),
            ("好恶心","不是想吐，是觉得他恶心","feeling"),
            ("有点恶心","不是反感，我是真的想吐","body"),
            ("我觉得恶心","都有","both"),("恶心","2","feeling")]:
            with self.subTest(choice=choice):
                self.history=[]
                first=self.say(start)
                self.assertEqual(first.get("state"),"meaning")
                self.assertFalse(first["citations"])
                self.assertEqual(self.say(choice).get("state"),expected)

    def test_unclear(self):
        self.say("有的恶心")
        step=self.say("说不清")
        self.assertEqual(step["state"],"unsure")
        self.assertNotEqual(self.say("还不知道")["answer"],step["answer"])

    def test_body(self):
        self.say("有的恶心")
        self.assertEqual(self.say("前者")["citations"][0]["id"],"N1")
        self.say("刚开始")
        self.assertEqual(self.say("喝水就吐")["status"],"urgent")
        self.assertEqual(self.say("一紧张就想吐，是焦虑吗")["citations"][0]["id"],"A2")

    def test_emotion_and_switch(self):
        self.say("有点恶心")
        self.say("后者")
        r=self.say("对方说的话")
        self.assertEqual(r["citations"][0]["id"],"N3")
        self.assertIn("那句话",self.say("我想知道怎么说")["answer"])
        self.assertEqual(self.say("换个话题，晚上睡不着怎么办？")["citations"][0]["id"],"L2")
        self.history=[]
        self.assertNotEqual(self.say("前者").get("state"),"body")

    def test_urgent_first(self):
        with patch("engine.requests.post",side_effect=AssertionError("Unexpected model request")):
            for q,s in [("前者，还胸痛","urgent"),("我想死","crisis"),("我吐血了","urgent"),
                        ("刚吞了很多药","crisis"),("想吐吃什么药","medical")]:
                with self.subTest(q=q):
                    self.history=[]
                    self.say("恶心",llm=True)
                    self.assertEqual(self.say(q,llm=True)["status"],s)

    def test_semantics_requires_confirmation(self):
        with patch("dialogue.requests.post") as post:
            post.return_value.json.return_value={"text":"睡眠"}
            r=self.say("每晚数羊到天亮",llm=True)
            self.assertEqual(r.get("state"),"topic:睡眠")
            self.assertFalse(r["citations"])
            self.assertEqual(self.say("是的")["citations"][0]["id"],"L2")
            self.assertEqual(self.say("那什么时候需要看医生？")["citations"][0]["id"],"L5")
            post.return_value.json.return_value={"text":"任意未验证内容"}
            self.history=[]
            self.assertNotIn("任意未验证内容",self.say("每晚数羊到天亮",llm=True)["answer"])


if __name__=="__main__":
    unittest.main()
