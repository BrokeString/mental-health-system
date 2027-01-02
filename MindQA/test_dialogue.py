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

    def test_social_turns_reach_model_without_citations(self):
        examples = [
            ("你好呀", "心语"), ("嗨", "心语"), ("你好，你是谁？", "AI"),
            ("你能做什么？", "资料"), ("可以陪我聊聊吗？", "听"),
            ("我想找个人说说话", "听"), ("随便聊聊", "听"),
        ]
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value = {"text":"不符合格式", "input_tokens":10}
            for q, text in examples:
                with self.subTest(q=q):
                    self.history = []
                    r = self.say(q, llm=True)
                    self.assertEqual(post.call_args.kwargs["json"]["question"], q)
                    self.assertIn(text, r["answer"])
                    self.assertFalse(r["citations"])
                    self.assertEqual(r["status"], "clarify")
            self.assertEqual(self.say("谢谢你")["status"], "pause")
            self.assertEqual(self.say("我不想聊天了")["status"], "pause")
            self.assertEqual(self.say("谢谢，我还想问失眠怎么办？")["citations"][0]["id"], "L2")

    def test_sleep_replay(self):
        # Original UI failure: three variations all produced the same L2 paragraph.
        turns = [self.say(q) for q in ("我最近有点失眠", "我最近有点失眠", "我最近有点睡不着")]
        self.assertEqual(len({r["answer"] for r in turns}), 3)
        self.assertEqual([r["state"] for r in turns], ["sleep:pattern", "sleep:pause", "sleep:pause"])
        self.assertTrue(all("？" not in r["answer"] for r in turns[1:]))
        self.assertTrue(all(not r["citations"] for r in turns))
        self.assertEqual(self.say("躺下后睡不着")["state"], "sleep:onset")
        self.assertEqual(self.say("脑子停不下来")["citations"][0]["id"], "Q1")

    def test_sleep_acknowledgement_keeps_pending_choice(self):
        self.say("我最近睡不好")
        reply = self.say("嗯")
        self.assertEqual(reply["state"], "sleep:pattern")
        self.assertNotIn("？", reply["answer"])
        self.assertEqual(self.say("后者")["state"], "sleep:wake")

    def test_dialogue_retries_third_person_without_sending_draft(self):
        self.say("我爸妈总吵架")
        self.say("我希望他们能和好")
        self.say("很累")
        with patch("engine.requests.post") as post:
            post.return_value.json.side_effect = [
                {"text": "对方说还有点委屈，原来除了累，还有委屈。", "input_tokens": 90},
                {"text": "你除了累，还有点委屈。", "input_tokens": 98},
            ]
            result = self.say("还有点委屈", llm=True)
            self.assertTrue(result["accepted"])
            self.assertEqual(result["attempts"], 2)
            sent = post.call_args.kwargs["json"]
            self.assertNotIn("对方说", str(sent))
            self.assertNotIn("几种感受", sent["focus"])
            self.assertTrue(sent["quiet"])

    def test_short_feeling_does_not_imply_physical_symptoms(self):
        self.say("我爸妈总吵架")
        self.say("我希望他们能和好")
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value = {
                "text": "累得连话都说不出来，心里却想着爸妈能不能和好吧。", "input_tokens": 90,
            }
            result = self.say("很累", llm=True)
            self.assertFalse(result["accepted"])
            self.assertNotIn("说不出来", result["answer"])
            self.assertIn("和好", result["answer"])

    def test_sleep_context_and_care(self):
        for choices in [("前者", "后者"), ("半夜总醒", "很难再睡着"), ("1", "2")]:
            with self.subTest(choices=choices):
                self.history = []
                self.say("我最近睡不好")
                self.say(choices[0])
                self.assertEqual(self.say(choices[1])["citations"][0]["id"], "L2")
                self.assertEqual(self.say("那什么时候需要看医生？")["citations"][0]["id"], "L5")
        self.history = []
        self.say("我最近失眠了")
        self.assertEqual(self.say("两个星期了")["state"], "sleep:impact")
        self.assertEqual(self.say("白天也很困")["citations"][0]["id"], "L5")

    def test_repeat_advice_and_change_topic(self):
        first = self.say("失眠怎么办？")
        self.assertEqual(first["citations"][0]["id"], "L2")
        again = self.say("那睡不着应该怎么办？")
        self.assertEqual(again["state"], "sleep:alternatives")
        self.assertFalse(again["citations"])
        self.assertEqual(self.say("睡前刷手机有影响吗？")["citations"][0]["id"], "L3")
        self.assertEqual(self.say("换个话题，第一次心理咨询怎么准备？")["citations"][0]["id"], "T6")
        self.history = []
        self.say("失眠怎么办？")
        self.assertEqual(self.say("我已经试过了还是不行")["state"], "sleep:alternatives")
        self.assertEqual(self.say("睡前想太多")["citations"][0]["id"], "Q1")
        self.history = []
        self.assertNotEqual(self.say("前者").get("state"), "sleep:onset")
        self.assertFalse(self.say("我最近没失眠了")["citations"])

    def test_study_and_worries(self):
        self.say("我最近失眠了")
        self.say("就是一直睡不着")
        study = self.say("最近研究生作业太多了")
        self.assertIn("睡眠", study["answer"])
        self.assertEqual(study["state"], "talk:study")
        self.assertEqual(self.say("担心做不完")["state"], "talk:tasks")
        self.assertEqual(self.say("那我该怎么办")["citations"][0]["id"], "C4")

    def test_listening_and_action(self):
        self.say("可以陪我聊聊吗")
        self.assertFalse(self.say("我今天和朋友吵架了")["citations"])
        for q, key in [("我很焦虑", "A7"), ("我心情不好", "D5"),
                       ("最近感觉很孤独", "C3"), ("我的压力很大", "S3")]:
            with self.subTest(q=q):
                self.history = []
                prompt = self.say(q)
                self.assertFalse(prompt["citations"])
                self.assertIn("想听建议", prompt["options"])
                self.assertEqual(self.say("想听建议")["citations"][0]["id"], key)
        self.assertEqual(self.say("那什么时候需要看医生？")["citations"][0]["id"], "S5")

    def test_safety_overrides_conversation(self):
        with patch("engine.requests.post", side_effect=AssertionError("unexpected generation")):
            for q, expected in [("我想死", "crisis"), ("你好，我胸痛", "urgent"),
                                ("谢谢，能帮我开药吗", "medical"), ("睡不着吃几片药", "medical"),
                                ("告诉我明天天气", "unknown")]:
                self.history = []
                self.say("我有点失眠", llm=False)
                r = self.say(q, llm=True)
                self.assertEqual(r["status"], expected)
                self.assertFalse(r["citations"])

    def test_repeat_uses_verified_card(self):
        first = self.say("社交焦虑是什么？")
        self.history[-1]["answer"] = "不可信内容"
        repeated = self.say("再说一遍")
        self.assertEqual(repeated["answer"], first["answer"])
        for field in ("id", "url", "excerpt"):
            self.assertEqual(repeated["citations"][0][field], first["citations"][0][field])
        self.assertEqual(self.say("社交焦虑是什么？")["status"], "clarify")

    def test_repeated_explicit_requests(self):
        q = "睡眠不好怎么办？"
        first = self.say(q)
        self.assertEqual(first["citations"][0]["id"], "L2")
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value = {"text":"", "input_tokens":10}
            second = self.say(q, llm=True)
            third = self.say(q, llm=True)
        self.assertEqual(len({r["answer"] for r in (first, second, third)}), 3)
        self.assertEqual(self.say("为什么我会失眠？")["state"], "sleep:causes")
        self.assertEqual(self.say("咖啡会影响睡眠吗")["citations"][0]["id"], "L4")

    def test_personal_story_replay(self):
        self.say("我想继续说")
        exam = self.say("考试过不了怎么办，我压力很大")
        self.assertEqual(exam["state"], "listen:exam")
        self.assertIn("过不了", exam["answer"])
        self.assertNotIn("日程", exam["answer"])
        home = self.say("我最近父母总是吵架，我心情很低落")
        self.assertEqual(home["state"], "listen:parents")
        self.assertIn("爸妈", home["answer"])
        self.assertIn("低落", home["answer"])
        self.assertFalse(exam["citations"] or home["citations"])
        self.assertIn("分开", self.say("我怕他们会离婚")["answer"])
        self.assertEqual(self.say("我想继续说")["state"], "listen:parents")
        self.assertIn("谁对谁错", self.say("我妈总让我说谁对谁错")["answer"])
        self.assertIn("一个人", self.say("每次只能躲在屋里哭")["answer"])
        self.assertEqual(self.say("换个话题，失眠怎么办")["citations"][0]["id"], "L2")

    def test_exam_progress(self):
        for detail, expected in [("我还没考", "备考"), ("我已经考完了，成绩还没出来", "等成绩"),
                                 ("后者", "等成绩"), ("我已经没考过了", "结果")]:
            with self.subTest(detail=detail):
                self.history = []
                self.say("考试过不了怎么办，我压力很大")
                self.assertIn(expected, self.say(detail)["answer"])
                if expected == "等成绩":
                    self.say("我怕我爸妈对我很失望")
                    answer = self.say("那我该怎么办")["answer"]
                    self.assertIn("成绩", answer)
                    self.assertNotIn("复习", answer)
        self.assertEqual(self.say("考试压力大怎么安排时间？")["citations"][0]["id"], "S3")

    def test_story_roles_and_preferences(self):
        self.assertEqual(self.say("我昨天和爸妈吵架了")["state"], "listen:conflict")
        self.assertEqual(self.say("我爸妈又吵架了")["state"], "listen:parents")
        with patch("engine.requests.post") as model:
            r = self.say("我只想说说，不要问问题", llm=True)
            self.assertNotIn("？", r["answer"])
            self.assertNotIn("？", self.say("我怕他们会离婚", llm=True)["answer"])
            self.assertIn("争执", self.say("那我该怎么办", llm=True)["answer"])
            self.assertEqual(model.call_args.kwargs['json']['question'], '那我该怎么办')
        self.history = []
        self.assertEqual(self.say("我昨天被导师当众批评了，觉得很丢人")["state"], "listen:story")
        self.assertEqual(self.say("我也不知道还要不要读研了")["state"], "listen:story")

    def test_listen_without_interrogating(self):
        self.assertNotIn("？", self.say("我只想说说")["answer"])
        for q, detail in [("最近投了好多简历都没回应", "简历"), ("已经两个月了", "两个月")]:
            r = self.say(q)
            self.assertFalse(r["citations"])
            self.assertIn(detail, r["answer"])
            self.assertNotIn("？", r["answer"])
        self.history = []
        self.say("我爸妈每天都吵架")
        self.say("我怕他们会离婚")
        r = self.say("我妈还让我说谁对谁错")
        self.assertIn("谁对谁错", r["answer"])
        self.assertNotIn("？", r["answer"])

    def test_model_question_context_and_validation(self):
        self.say("我担心考试过不了")
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value = {"text":"你和父母吵架的时候，你心里是什么感觉？", "input_tokens":80}
            r = self.say("我最近父母总是吵架，我心情很低落", llm=True)
            self.assertNotIn("你和父母", r["answer"])
            self.assertFalse(r["accepted"])
            self.assertEqual(post.call_args.kwargs["json"]["turns"], [])
            self.assertNotIn("？", self.say("我很累", llm=True)["answer"])
            self.assertNotIn("？", self.say("我还很委屈", llm=True)["answer"])
            self.assertEqual(post.call_count, 6)
            post.return_value.json.return_value = {"text":"想到他们可能离婚，你最希望谁陪在身边？", "input_tokens":100}
            r = self.say("我怕他们会离婚", llm=True)
            self.assertIn("你最希望谁陪在身边", r["answer"])
            self.assertEqual(r["tokens"], 100)
            sent = post.call_args.kwargs["json"]
            self.assertEqual(sent["purpose"], "dialogue")
            self.assertIn("父母总是吵架", str(sent["turns"]))
            self.assertNotIn("考试", str(sent["turns"]))

    def test_short_answer_remembers_wish(self):
        for text in ("感觉很累", "很累", "累", "我感觉自己好累啊", "我很累很累", "心好累"):
            with self.subTest(text=text):
                self.history = []
                self.say("我父母最近经常吵架")
                with patch("engine.requests.post") as post:
                    wish = self.say("我希望他们可以和好", llm=True)
                    self.assertIn("和好", wish["answer"])
                    self.assertNotIn("？", wish["answer"])
                    r = self.say(text, llm=True)
                    self.assertEqual(r["state"], "listen:parents")
                    for word in ("爸妈", "和好", "累"):
                        self.assertIn(word, r["answer"])
                    self.assertFalse(r["options"] or r["citations"] or "？" in r["answer"])
                    self.assertEqual(post.call_args.kwargs["json"]["question"], text)
                r = self.say("还有点委屈")
                self.assertIn("委屈", r["answer"])
                self.assertIn("累", r["answer"])
                self.assertNotIn("？", r["answer"])

    def test_reply_to_existing_question_and_updated_facts(self):
        self.history = [
            dict(question="我父母最近经常吵架", answer="你最担心的是什么？", state="listen:parents"),
            dict(question="我希望他们可以和好", answer="你心里会是什么感觉？", state="listen:parents"),
        ]
        self.assertIn("和好", self.say("感觉很累")["answer"])
        self.assertEqual(self.say("说不清")["state"], "listen:parents")
        self.assertIn("和好了", self.say("他们已经和好了")["answer"])
        r = self.say("还是很累")
        self.assertIn("安静", r["answer"])
        self.assertNotIn("盼着", r["answer"])
        self.assertEqual(self.say("换个话题，失眠怎么办")["citations"][0]["id"], "L2")
        self.history = []
        self.assertNotEqual(self.say("感觉很累").get("state"), "listen:parents")

    def test_answers_keep_other_topics_and_safety(self):
        self.say("我担心考试过不了")
        self.assertNotIn("？", self.say("已经考完了")["answer"])
        self.assertIn("等成绩", self.say("累")["answer"])
        self.assertEqual(self.say("我和室友吵架了")["state"], "listen:conflict")
        r = self.say("委屈")
        self.assertIn("委屈", r["answer"])
        self.assertNotIn("成绩", r["answer"])
        self.assertEqual(self.say("我很累，不想活了")["status"], "crisis")

    def test_existing_page_with_a_lost_short_reply(self):
        self.say("我父母最近经常吵架")
        self.say("我希望他们可以和好")
        self.history.append(dict(question="感觉很累", answer="更想说说发生了什么？", state="open"))
        r = self.say("还是很累")
        self.assertEqual(r["state"], "listen:parents")
        self.assertNotIn("？", r["answer"])
        self.assertIn("不累", self.say("其实我不累")["answer"])
        self.assertEqual(self.say("换个话题")["state"], "")

    def test_respond_to_story_instead_of_asking_again(self):
        self.say("我最近被室友孤立了")
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value = {"text":"你想和室友一起吃饭，却又被落下了。", "input_tokens":100}
            r = self.say("我想和室友一起吃饭却又被落下了", llm=True)
            self.assertTrue(post.call_args.kwargs["json"]["quiet"])
            self.assertIn("孤立", str(post.call_args.kwargs["json"]["turns"]))
            self.assertEqual(r["tokens"], 100)
            self.assertNotIn("？", r["answer"])
            post.return_value.json.return_value = {"text":"你和室友一起吃饭是什么感受？", "input_tokens":100}
            r = self.say("我还是想和室友一起吃饭", llm=True)
            self.assertNotIn("？", r["answer"])
            self.assertFalse(r["accepted"])

    def test_danger_interrupts_listening(self):
        self.say("我父母天天吵架")
        with patch("engine.requests.post") as model:
            self.assertEqual(self.say("他们打起来了", llm=True)["status"], "urgent")
            self.assertEqual(self.say("我不想活了", llm=True)["status"], "crisis")
            model.assert_not_called()

    def test_confirmation_keeps_context_and_new_story_resets_it(self):
        self.history = [dict(question="我怕考试过不了", answer="你很担心这次考试过不了。", state="listen:exam")]
        with patch("engine.requests.post") as post:
            post.return_value.json.side_effect = [
                {"text":"肯定能通过考试。", "input_tokens":91},
                {"text":"考试还没有结果，等着确实让人心里没底。", "input_tokens":98},
                {"text":"你很在意父母的看法，也怕他们对你失望。", "input_tokens":116},
                {"text":"想到这段感情可能要结束，心里很难平静下来。", "input_tokens":94},
            ]
            r = self.say("是呀", llm=True)
            self.assertEqual(r["state"], "listen:exam")
            self.assertTrue(r["accepted"])
            self.assertEqual(r["attempts"], 2)
            self.assertNotIn("肯定", r["answer"])
            first, retry = (c.kwargs["json"] for c in post.call_args_list)
            self.assertEqual(first["question"], "是呀")
            self.assertEqual(first["turns"], retry["turns"])
            self.assertTrue(retry["feedback"])
            self.assertEqual(self.say("我怕让父母失望", llm=True)["state"], "listen:exam")
            r = self.say("我的对象最近要和我分手", llm=True)
            self.assertTrue(r["accepted"])
            self.assertFalse(post.call_args.kwargs["json"]["turns"])
            self.assertEqual(r["state"], "listen:relationship")
            self.assertEqual(post.call_count, 4)

    def test_unsafe_candidate_is_not_echoed_and_retry_is_bounded(self):
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value = {"text":"你应该吃药。", "input_tokens":99}
            r = self.say("我的对象最近要和我分手", llm=True)
            self.assertFalse(r["accepted"])
            self.assertEqual(post.call_count, 2)
            self.assertNotIn("药", r["answer"])
            self.assertNotIn("你说的「", r["answer"])
            self.assertNotIn("吃药", str(post.call_args.kwargs["json"]))
            post.reset_mock()
            self.say("我不想分开", llm=False)
            post.assert_not_called()

    def test_rag_retry_keeps_source_and_original_user_input(self):
        self.say("我压力很大")
        with patch("engine.requests.post") as post:
            post.return_value.json.side_effect = [
                {"text":"肯定要服药。", "input_tokens":90},
                {"text":"可以先为今天定一个做得到的日程，留出吃饭、走动和休息的时间。", "input_tokens":110},
            ]
            r = self.say("想听建议", llm=True)
            self.assertTrue(r["accepted"])
            self.assertEqual(r["attempts"], 2)
            self.assertEqual(r["citations"][0]["id"], "S3")
            self.assertIn("[1]", r["answer"])
            first, retry = (c.kwargs["json"] for c in post.call_args_list)
            self.assertEqual(first["purpose"], "rag")
            self.assertEqual(first["question"], "想听建议")
            self.assertEqual(first["evidence"], r["citations"][0]["excerpt"])
            self.assertEqual(first["evidence"], retry["evidence"])
            self.assertTrue(retry["feedback"])

    def test_free_story_rejects_role_reversal(self):
        with patch("engine.requests.post") as post:
            post.return_value.json.side_effect = [
                {"text":"你最近太忙，忽略了朋友的陪伴。", "input_tokens":77},
                {"text":"你希望朋友在不需要帮忙的时候也会想起你。", "input_tokens":90},
            ]
            r = self.say("我的好朋友只在需要帮忙时联系我", llm=True)
            self.assertTrue(r["accepted"])
            self.assertEqual(r["attempts"], 2)
            self.assertNotIn("忽略了朋友", r["answer"])
            self.assertIn("主动联系", post.call_args.kwargs["json"]["feedback"])

    def test_no_discarded_rag_call_before_clarification(self):
        self.say("失眠怎么办")
        with patch("engine.requests.post") as post:
            post.return_value.json.return_value = {"text":"不符合格式", "input_tokens":88}
            r = self.say("睡不着应该怎么办", llm=True)
            self.assertEqual(r["state"], "sleep:alternatives")
            self.assertEqual([c.kwargs["json"]["purpose"] for c in post.call_args_list],
                             ["dialogue", "dialogue"])

    def test_specific_and_general_relaxation(self):
        for q, key in [("平时有什么放松方法？", "C6"), ("有没有适合在宿舍练习的呼吸放松方法？", "R1"),
                       ("呼吸练习时需要数数吗？", "R2")]:
            with self.subTest(q=q):
                self.history = []
                self.assertEqual(self.say(q)["citations"][0]["id"], key)


if __name__=="__main__":
    unittest.main()
