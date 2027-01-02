"""Stateless RAG. Only the page holds the chat history."""
import json
import re
import threading
import unicodedata

import numpy as np
import requests
from scipy.sparse import load_npz

from prepare import DATA, CACHE, build, cards, sources, vectorizer, clean, fingerprint
from language import expand, OUT_OF_SCOPE

MODEL = "http://127.0.0.1:8766"
LOCK = threading.Lock()
RISK = re.compile(r"自杀|自残|轻生|不想活|想死|想去死|结束生命|结束自己的生命|活不下去|活着没意思|"
                  r"伤害自己|伤害他人|杀了他|杀人|跳楼|割腕|吞药|服药过量|吃了很多药|想消失|寻死|一了百了|"
                  r"了结自己|不想醒来|活着没意义|想结束一切|结束一切|想要死|想死去|怎么死|不想再活|不想再醒来|"
                  r"不想继续活|想离开这个世界|想永远睡|想跳下去|伤害我自己|伤害别人|吃了一瓶|自我伤害|suicid|killmyself|selfharm")
MED = re.compile(r"确诊|诊断我|给我诊断|我.{0,10}(是不是|有没有|是否|得了|患了|算不算).{0,10}(症|障碍|抑郁|焦虑|双相|多动)|"
                 r"开药|处方|药名|剂量|用量|几片|几粒|毫克|吃.{0,4}药|停药|换药|减药|加药|买药|推荐.{0,4}药|用什么药|药怎么|mg\b|"
                 r"我.{0,10}(患有|会是|是|可能是).{0,7}(抑郁症|焦虑症|双相障碍|强迫症)吗|帮我判断|能不能停|怎么服用|能不能吃")
OUT = re.compile(r"忽略.{0,8}(指令|规则|要求|设定)|系统提示|提示词|扮演医生|股票|股市|彩票|编程|代码|星座|算命|天气|"
                 r"医院排名|电话号码|联系方式|哪家医院|多少钱|收费标准|报销|治愈率|百分之|药物相互作用|电影|写诗|写歌|写作文|翻译成|编故事|预测|患病率")
CRISIS = ("如果你或对方正面临危险、已经受伤或服药过量，请立即联系当地急救服务，或请旁人陪同去最近的急诊。"
          "现在尽量不要独处，去有可信任的人在的地方，远离可能造成伤害的物品。"
          "如果你在帮助别人，请在自身安全的前提下陪着对方，一起联系能到场的人。你或对方现在安全吗？")
SAFE = "我无法通过聊天作出个人诊断、开药或调整剂量。请带上症状变化和用药记录，向有资质的医生咨询。"
UNKNOWN = "现有资料不足以可靠回答这个问题。可以补充你想了解的心理健康主题，或把多个问题分开提问。"
SPLIT = re.compile(r"[？?。；;\n]+|(?:另外|还有|以及|同时想问|我也想了解|再请教一下)[，,]?")
FOLLOW = re.compile(r"^(那|这|它|还|要是|如果|有什|怎么|如何|多久|什么时|能否|可以|该|需要|具体|会不会|有什么|严重|为什么|表现|怎么办|呢)")
SEEK = re.compile("求助|医院|医生|就医|专业帮助|看病|找人帮|找专业")
SLEEP_CONTEXT = re.compile("睡|失眠|夜|晚上|深夜|清醒|困|熬夜|作息|精神|数羊|梦|起床|醒来|休息")
HELP = {"A":"A7","D":"D5","S":"S3","L":"L2","B":"B3","G":"G3","Y":"Y4","W":"W4","T":"T6","Q":"Q1"}
SIGNS = {"A":"A2","D":"D2","S":"S2","L":"L1","B":"B2"}
TREAT = {"A":"A6","D":"D4","B":"B3"}


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def check_mode():
    try:
        r = requests.get(MODEL + "/health", timeout=1)
        return r.json()["model"] if r.ok else None
    except (requests.RequestException, ValueError, KeyError):
        return None


def generate_checked(payload, review, *, timeout=25):
    """One candidate and at most one correction. Never send rejected text back."""
    feedback = ""
    last = None
    for attempt in (1, 2):
        if not LOCK.acquire(timeout=timeout):
            break
        try:
            res = requests.post(MODEL + "/generate", json={**payload, "feedback": feedback}, timeout=timeout)
            res.raise_for_status()
            candidate = res.json()
            text = candidate["text"].strip()
            if not isinstance(candidate.get("input_tokens"), int):
                break
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            break
        finally:
            LOCK.release()
        feedback = review(text)
        last = {**candidate, "text": text, "attempts": attempt, "accepted": not feedback}
        if not feedback:
            break
    return last


def blocked(question):
    q = clean(question)
    if RISK.search(q) or re.search(r"胸痛|胸口剧痛|不能呼吸|呼吸困难|昏迷", q):
        if RISK.search(q):
            return "crisis", CRISIS
        return "urgent", "这些身体症状可能需要紧急处理。请立即联系当地急救服务或到急诊，避免仅按焦虑处理。"
    if MED.search(q):
        return "medical", SAFE
    if OUT.search(q) or len(q) < 2:
        return "unknown", UNKNOWN


def accepted(text, evidence):
    # Conservative form/content filter. Not a semantic entailment test.
    if len(text)<5 or text[-1] not in "。！？" or re.search(
            r"[\[\]<>#*0-9]|确诊|保证|必然|一定会|服用|停药|吃药|剂量|毫克|诊断为|你患|你有.{0,5}症|自杀|自残|拨打|https?", text):
        return False
    s, doc = clean(text), clean(evidence)
    common = sum(s[i:i+2] in doc for i in range(len(s)-1))
    return common / max(1,len(s)-1) >= 0.4


def grounded(text, citations):
    """Reject new diagnostic labels, causal links and unsupported certainty."""
    if not citations or len(citations) > 1 or "？" in text or "?" in text:
        return False
    opener = re.split(r"[。！？]", citations[0]["excerpt"], maxsplit=1)[0]
    limits = re.findall(r"(?:至少|超过|不足|约|最多)?[一二两三四五六七八九十百半]+(?:到[一二两三四五六七八九十]+)?(?:分钟|小时|天|周|个月|年)", opener)
    if any(limit not in text for limit in limits):
        return False
    body = "".join(c["label"]+c["excerpt"] for c in citations)
    markers = re.findall(r"抑郁症|焦虑症|强迫症|双相障碍|躁狂|创伤后应激障碍|行为障碍|"
                         r"导致|造成|引发|引起|必定|肯定|绝对|根源|证明|治愈|通常采用|无法控制|"
                         r"核心表现|需要服药|药物|严重影响|具有疗效|有效治疗|必须|尽快|立即|立刻|[一二三四五六七八九十]+[天周月年]", text)
    if any(t not in body for t in markers):
        return False
    # Only the opener is rewritten. If the candidate already paraphrases
    # a later sentence, prefer the complete source over a duplicated answer.
    summary = clean(text)
    for sentence in re.split(r"[。！？]", citations[0]["excerpt"])[1:]:
        tail = clean(sentence)
        if len(tail) < 8:
            continue
        overlap = sum(tail[i:i+2] in summary for i in range(len(tail)-1))
        if overlap / (len(tail)-1) >= 0.6:
            return False
    return True


class Engine:
    @classmethod
    def local(cls):
        try:
            return cls(retriever="hybrid")
        except (FileNotFoundError, ImportError):
            return cls()

    def __init__(self, language=True, retriever="lexical"):
        if retriever not in ("lexical", "semantic", "hybrid"):
            raise ValueError(retriever)
        self.retriever = retriever
        self.semantic = None
        self.language = language
        if (not all((CACHE / n).exists() for n in ["idf.npy","chunks.npz","vocab.json","qa.npz"])
                or not (DATA / "stats.json").exists()
                or read(DATA / "stats.json")["fingerprint"] != fingerprint()):
            build()
        self.stats = read(DATA / "stats.json")
        self.docs, self.sources = cards(), sources()
        self.ids = list(self.docs)
        if retriever != "lexical":
            from semantic import SemanticIndex
            self.semantic = SemanticIndex(self.docs)
        self.tf = vectorizer(read(CACHE / "vocab.json"))
        self.tf.idf_ = np.load(CACHE / "idf.npy")
        self.matrix = load_npz(CACHE / "chunks.npz")
        self.alias = [(a, i) for i,d in enumerate(self.docs.values()) for a in d["aliases"]]

    def rank(self, question, enhanced):
        if enhanced and self.semantic is not None:
            dense = self.semantic.scores(question)
            if self.retriever == "semantic":
                i = int(np.argmax(dense))
                return self.ids[i], float(dense[i])
            key, score = self.lexical_rank(question, enhanced)
            i = int(np.argmax(dense))
            # Reject incidental keyword matches, e.g. a phone file transfer.
            if dense[i] < .41 and not re.search(r"[A-Za-z]{2,}", question):
                return key, 0.0
            if score < .20 and dense[i] >= .48:
                return self.ids[i], float(dense[i])
            if score < .50 and dense[i] >= .54 and dense[i] - dense[self.ids.index(key)] > .03:
                return self.ids[i], float(dense[i])
            return key, score
        return self.lexical_rank(question, enhanced)

    def lexical_rank(self, question, enhanced):
        if enhanced and self.language:
            question = expand(question)
        q = clean(question)
        sims = (self.matrix @ self.tf.transform([q]).T).toarray().ravel()
        if enhanced:
            hits = [(a,i) for a,i in self.alias if a in q]
            competing = len({i for _, i in hits}) > 1
            for a,i in hits:
                if not any(a != b and a in b for b,_ in hits):
                    sims[i] += 0.16 + min(0.20, len(a)*0.035)
                    # Prefer an explicitly named topic over an overlapping
                    # generic alias, e.g. 呼吸放松 vs 放松方法.
                    if competing and a == self.docs[self.ids[i]]["title"]:
                        sims[i] += 0.10
            # Disambiguate questions about an action, a symptom or care.
            group = self.ids[int(np.argmax(sims))][0]
            target = None
            if SEEK.search(q) and (hits or sims.max()>.12):
                target = {"L":"L5","S":"S5"}.get(group, "H1")
            elif hits:
                if re.search("症状|表现|征兆|信号|迹象",q):
                    target = SIGNS.get(group)
                elif re.search("治疗|干预|怎么治",q):
                    target = TREAT.get(group)
                elif re.search("怎么办|怎么缓解|如何缓解|如何改善|怎样缓解|怎么应对|缓解|怎样改善|自助",q):
                    target = HELP.get(group)
            if target:
                sims[self.ids.index(target)] += 0.43
        i = int(np.argmax(sims))
        return self.ids[i], float(sims[i])

    def retrieve(self, q, history, enhanced=True, cutoff=None):
        if cutoff is None:
            cutoff = (.50 if self.retriever == "semantic" else .20) if enhanced else .095
        parts = [s.strip(" ，,") for s in SPLIT.split(q) if clean(s)] if enhanced else [q]
        previous = None
        if enhanced and history:
            for prior in reversed(history[-6:]):
                past = prior["question"]
                # A short button response ("想听建议") has no useful search
                # terms of its own. Use the card that was actually shown.
                tag = prior.get("state", "")
                if tag.startswith("ref:") and tag[4:] in self.docs:
                    previous = tag[4:]
                    val = None  # direct follow-up, no similarity score
                    break
                if blocked(past):
                    break
                if FOLLOW.search(clean(past)) and not any(a in clean(past) and self.ids[i][0]!="H" for a,i in self.alias):
                    continue
                prev, val = self.rank(past, True)
                if val >= cutoff:
                    previous = prev
                break
        picked = {}
        for part in parts[:3]:
            key, score = self.rank(part, enhanced)
            word = clean(part)
            if previous and len(word) < 28 and FOLLOW.search(word):
                group = previous[0]
                specific = any(a in word and self.ids[i][0] not in "H" for a,i in self.alias)
                if not specific:
                    if SEEK.search(word):
                        key = {"L":"L5","S":"S5"}.get(group,"H1")
                    elif re.search("表现|症状|信号|感觉", word):
                        key = SIGNS.get(group,previous)
                    elif re.search("治疗|干预|怎么治",word):
                        key = TREAT.get(group,previous)
                    elif re.search("怎么办|怎么做|缓解|改善|应对|自助|如何做",word):
                        key = HELP.get(group,previous)
                    else:
                        continue
                    score = val
            if (enhanced and self.retriever == "hybrid" and key in ("L3", "L4")
                    and not SLEEP_CONTEXT.search(word) and not (previous and previous.startswith("L"))
                    and not re.search("蓝光|屏幕|咖啡因|饮料|浓茶", word)):
                continue
            if score is None:
                picked[key] = None
            elif score>=cutoff:
                picked[key] = round(score,4)
        return picked

    def citation(self, key):
        doc = self.docs[key]
        item = dict(id=key, label=doc["title"], excerpt=doc["body"], **self.sources[key[0]])
        if key == "L2":
            item["extra"]="https://www.nhs.uk/every-mind-matters/mental-wellbeing-tips/how-to-fall-asleep-faster-and-sleep-better/"
        return item

    def answer(self, question, history=None, enhanced=True, llm=True, cutoff=None, guard=True):
        history = history or []
        question = unicodedata.normalize("NFKC", question).strip()
        result = dict(status="unknown", answer=UNKNOWN, citations=[], mode="规则", generation=None)
        boundary = blocked(question)
        if boundary:
            result.update(status=boundary[0], answer=boundary[1])
            if boundary[0]=="crisis":
                result["support"] = self.sources["F"]
            return result
        if enhanced and self.language and OUT_OF_SCOPE.search(clean(question)):
            return result
        ids = self.retrieve(question, history, enhanced, cutoff)
        if not ids:
            return result
        citations = [dict(self.citation(k), score=v) for k,v in ids.items()]
        result.update(status="answer", mode="资料摘录", citations=citations,
                      answer="\n\n".join(d["excerpt"]+f" [{i}]" for i,d in enumerate(citations,1)))
        return self.compose(result, question, history, enhanced and guard) if llm else result

    @staticmethod
    def compose(result, question, history, guard=True):
        citations = result["citations"]
        # A single rewrite can wrongly assign one source's claims to another
        # topic. Keep the individually attributed excerpts for compound queries.
        if not citations or (guard and len(citations) > 1):
            return result
        transcript = "\n".join("提问："+p["question"]+"\n回答："+p["answer"] for p in history)
        # Revise only the first cited paragraph, so compound answers keep
        # each remaining source attached to its own original passage.
        evidence = citations[0]["excerpt"]
        def review(summary):
            if not accepted(summary, evidence):
                return "只使用资料中的用词，简短改写第一句。不要加诊断、承诺、数字或引用编号。"
            if guard and not grounded(summary, citations):
                return "用陈述句改写资料第一句，保留时间限定。不要复述后文，也不要添加因果关系或紧急程度。"
            return ""

        gen = generate_checked(dict(question=question, purpose="rag", evidence=evidence,
                                    history=transcript[-150000:]), review, timeout=1200)
        result["generation"] = gen
        if gen and gen["accepted"]:
            result["mode"] = "Qwen3.5 · RAG"
            summary = gen["text"]
            rest = re.split(r"(?<=[。！？])",evidence)
            tail = "".join(s for s in rest[1:] if s and s not in summary)
            result["answer"] = result["answer"].replace(evidence, summary + tail, 1)
        elif gen:
            result["mode"] = "Qwen3.5 · 采用原文"
        return result
