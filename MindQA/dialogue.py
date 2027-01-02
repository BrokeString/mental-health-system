"""Conversation policy. A follow-up belongs only to the most recent turn."""
import re
import requests
from prepare import clean
from language import OUT_OF_SCOPE
from conversation import HELLO, Prompt, guide, sleep_prompt, social
from listening import ACK, CHANGE as NEW, FEELING, QUIET, dialogue_candidate, listening_turn, previous_topic, short_answer

NAUSEA = "你说的“恶心”，是胃里不舒服、有点想吐，还是对某个人或某件事感到反感？"
BODY = "如果还能喝水，可以先小口喝点水，暂时避开浓烈的气味。恶心可能有多种原因，单凭这一点无法判断是不是和情绪有关。如果几天仍不见好，或者反复出现，建议就医。"
RELATION = "情绪很强烈时，可以先暂停交流，给自己留点时间。等感觉安全、愿意沟通时，再说出自己的感受和希望对方尊重的界限。"
LINKS = {
    "N1": ("身体不适", "恶心与想吐", BODY, "symptoms/feeling-sick-nausea/"),
    "N2": ("呕吐与补水", "腹泻和呕吐", "反复呕吐、无法保留水分时应尽快寻求医疗帮助。呕血或突然剧烈腹痛需要紧急处理。", "symptoms/diarrhoea-and-vomiting/"),
    "N3": ("表达感受与界限", "人际关系与心理健康", RELATION, "every-mind-matters/lifes-challenges/maintaining-healthy-relationships-and-mental-wellbeing/")
}
TOPICS = {
    "睡眠": ("你最想解决的是最近睡不好、休息不够的问题吗？", "怎样改善睡眠质量？"),
    "孤独": ("你是不是有点想找人说说话，却不知道可以找谁？", "感觉孤单时怎么获得支持？"),
    "学业压力": ("让你有点喘不过气的，主要是学业上的压力吗？", "考试压力大怎么安排时间？"),
    "担忧": ("是不是有件事一直在脑子里打转，想停也停不下来？", "反复想一些担心的事怎么办？"),
    "自我否定": ("你希望先聊聊那些让你否定自己的想法吗？", "总是否定自己怎么办？"),
    "丧亲": ("你是说亲人去世了，还是跟亲人暂时分开了？", "面对丧亲之痛能做些什么？"),
    "放松": ("你现在更希望先让自己放松一点吗？", "日常有哪些放松方式？"),
    "求助": ("你是想了解什么时候找人帮忙比较合适吗？", "什么时候需要寻求专业帮助？")
}
NAUSEA_OPTIONS = ["胃里不舒服，想吐", "心里反感", "两种都有", "说不清"]
MOOD_OPTIONS = ["有点紧张", "情绪低落", "想先放松一下"]
UNCLEAR = re.compile(r"^(我|我也)?(也|还|暂时)?(不知道|说不清楚?|不清楚|不确定|不知道怎么说|说不上来|分不清|都有可能|不太清楚|不太确定|不知道怎么形容|都不是)(啊|呀|呢|吧)?$")
VAGUE = re.compile(r"^(我|我也|感觉|我感觉|我觉得|就是|最近|今天|我最近|我今天|现在|我现在|这几天)*(真的|有点|有的|有些|有一点|好|很|太|特别|挺|不太|非常|有点儿|总是|一直)*(难受|难过|不舒服|累|烦|心烦|疲惫|烦躁|心累|压抑|不开心|不高兴|不对劲|心里难受|心情不好|心情很差|情绪不好|心情差|郁闷|好崩溃|崩溃|想哭|心里堵得慌)(死了|了|啊|呀|呢|怎么办|怎么回事|得很|的)?$")
STOP = re.compile(r"^(算了|先不聊了|不说了|我?不想说了?|我?不想聊天?了?|暂时不想说|不用了|先这样|我先缓缓|先缓一缓|我想先静一静|再见|拜拜|晚安)$")
NUMBER = r"(?:第?[1234一二三四](?:个|种|项)?|前者|后者|前面那个|后面那个|前一个|后一个|a|b)"
PHYSICAL = r"想吐|干呕|反胃|作呕|呕吐|吐了|胃(里|部)?(不舒服|难受|不适|翻腾)|肚子不舒服|身体上?的|生理上?的|吃完(饭|东西)|晕车|饭后|空腹"
EMOTIONAL = r"反感|嫌恶|讨厌|厌恶|恶心人|心理上|心里的|情绪上|膈应|恶心[他她]|[他她这那].{0,6}(真|好|很|太|让人|觉得|挺)恶心|[这那]个人|[这那]件事|看见[他她]|想到[他她]|[他她]说的话|[他她]恶心|让(我|人)(觉得)?恶心|心里(很|觉得|有点)?恶心"
ANXIETY = r"紧张|焦虑|压力大|考试前|上台前"
SYMPTOM = r"恶心|噁心"
NEGATE = r"(?:并非|并不是|不是|没有|不会|没|不)(?:真的|很|觉得|感觉)?"
DANGER = re.compile(r"呕血|吐血|吐.{0,3}有血|呕吐物.*(带血|咖啡渣)|剧烈腹痛|肚子突然剧痛|胸口.{0,3}(紧|沉重|痛|疼)|胸闷胸痛|喘不上气|快要昏倒|晕倒了")
PERSIST = re.compile(r"^((我|那|还是|已经|就|总是|一直|最近|嗯|刚才|今天|现在|差不多|大概|持续|好像|有|从|大约|反复|大概有|每天)*([一二三四五六七八九十两半几好\d]+(个)?(分钟|小时|天|周|星期|个月|月)|刚开始|才开始|刚刚|刚开始的|反复出现|好几次|经常|好久|每天|反反复复|偶尔|第一次|没吐|一直这样|好久了|怎么办|怎么缓解|该怎么办|然后呢|要看医生吗|什么时候看医生|需要就医吗|该去医院吗|怎么办才好|想吐|还有点难受)[了啊呢多左右吧的]?)$")


def reply(answer, state="", options=(), status="clarify", source=None, mode=""):
    refs=[]
    if source:
        label,title,excerpt,path=LINKS[source]
        refs=[dict(id=source,label=label,title=title,excerpt=excerpt,org="NHS",url="https://www.nhs.uk/"+path)]
    return dict(status=status, mode=mode or ("健康资料" if refs else ""), answer=answer,
                citations=refs, generation=None, state=state, options=list(options))


def last_state(history):
    if not history:
        return ""
    last=history[-1]
    if last.get("state"):
        return last["state"]
    # Also handle older clients that send the two visible strings only.
    answer=last.get("answer","")
    if answer==NAUSEA:
        return "meaning"
    if answer.startswith(BODY):
        return "body"
    if answer.startswith("听起来，那"):
        return "feeling"
    if answer.startswith("不用急着分清"):
        return "unsure"
    return ""


def signals(q):
    # Handle “不是想吐，是觉得他恶心” without matching the negated sense.
    without_body = re.sub(NEGATE+r"(?:"+PHYSICAL+r")","",q)
    without_feeling = re.sub(NEGATE+r"(?:"+EMOTIONAL+r")","",without_body)
    body=bool(re.search(PHYSICAL,without_feeling))
    feeling=bool(re.search(EMOTIONAL,without_feeling))
    if "不是想吐" in q or "不想吐" in q:
        body=False
    if "不是反感" in q or "不反感" in q:
        feeling=False
    return body,feeling


def physical(q, both=False, continued=False):
    if re.search("反复|经常|好几天|持续几天|[三四五六七八九十周月]|[3-9]天|就医|医生|医院",q) and continued:
        return reply("如果几天都没有好转、经常反复，或者症状越来越重，建议尽快让医生评估。就诊时可以说说从哪天开始、能不能喝下水、有没有其他不舒服。[1]",
                     "care",status="support",source="N1")
    if continued:
        return reply("这段时间还能正常喝水吗？如果喝什么都吐，或尿量明显减少，请尽快就医。如果能喝下水，可以先少量多次补水。[1]",
                     "fluids",["能喝下水","喝水就吐"],"support","N2")
    start="两种感受可以同时出现。我们先照顾身体，等你舒服些，也可以聊聊那件让你反感的事。\n\n" if both else ""
    return reply(start+BODY+" [1]\n\n这种感觉是刚开始的，还是已经反复出现了？",
                 "both" if both else "body",["刚开始","已经好几天了","反复出现"]+(["聊聊那件事"] if both else []),
                 "support","N1")


def feeling_support(q):
    if re.search("怎么说|怎么拒绝|拒绝对方|表达界限|怎么回应|如何回应",q):
        return reply("如果说出来是安全的，可以只谈具体行为。试试这句话。\n“刚才那句话让我不舒服，请别再这样说了。我想先停一下，晚点再聊。”\n\n你可以换成自己的说法，也可以先离开这段对话。[1]",
                     "boundary",["想先放松一下","我先缓缓"],"support","N3")
    if re.search(r"说的话|一句话|说了|开玩笑|嘲笑|说我|骂我|评论|他总|她总|做的事|行为|怎么做|怎么办|这件事|了一件事|态度|怎么处理",q):
        return reply("如果对方的言行让你不舒服，你可以先暂停交流，不必马上回应。等你愿意、也觉得安全时，再说清楚哪一点让你不舒服，以及你希望对方怎么做。[1]\n\n你想试着组织一下措辞，还是先缓一缓？",
                     "boundary",["我想知道怎么说","我先缓缓"],"support","N3")
    return reply("听起来，那种反感让你很不舒服。愿意说说是某句话、某个举动，还是整件事让你有这种感觉吗？不想讲细节也可以。","feeling",["对方说的话","对方的行为","我想知道怎么说","想先放松一下"])

def weak_topic(q, url, lock):
    # Qwen can only propose a whitelisted topic. Its own text never reaches the UI.
    if len(q)<5 or len(q)>300:
        return None
    try:
        if not lock.acquire(timeout=.2):
            return None
        try:
            r=requests.post(url+"/generate",json={"purpose":"topic","question":q,"limit":9},timeout=10)
            r.raise_for_status()
            topic=r.json()["text"].strip(" \n。！？")
        finally:
            lock.release()
        if topic in TOPICS:
            choices=["是的","不是这个意思"] if topic!="丧亲" else ["亲人去世了","暂时分开"]
            return reply(TOPICS[topic][0],"topic:"+topic,choices,mode="确认话题")
    except (requests.RequestException,ValueError,KeyError,TypeError,AttributeError):
        return None


def chat(engine,question,history=None,llm=True):
    result = route(engine, question, history, llm)
    # Safety notices, sourced medical responses, explicit stops and topic
    # confirmations keep their verified wording. Retrieval handles its own retry.
    if (llm and result["status"] == "clarify" and not result["citations"]
            and result.get("state") not in ("meaning", "unsure", "body", "both", "fluids", "care", "feeling", "boundary")
            and not result.get("state", "").startswith("topic:")
            and not re.search("你现在安全吗|安心待着的地方", result["answer"])):
        history = history or []
        if NEW.search(clean(question)):
            history = []
        return dialogue_candidate(question, history, result)
    return result


def route(engine,question,history,llm):
    from engine import blocked, MODEL, LOCK
    history=history or []
    q=clean(question)
    state=last_state(history)
    # Older pages may have sent a short feeling through the generic mood menu.
    # Recover just that turn if it interrupted an existing story.
    if (state == "open" and len(history) >= 2 and previous_topic(history[-2].get("state", ""))
            and FEELING.fullmatch(clean(history[-1]["question"]))):
        state = history[-2]["state"]
        history = [*history[:-1], dict(history[-1], state=state)]
    if state in ("meaning","unsure") and q in ("1","2","3","4","一","二","三","四","a","b"):
        q="第"+q+"个" if q not in ("a","b") else ("前者" if q=="a" else "后者")
    if state in ("sleep:pattern", "sleep:onset"):
        q = {"1":"前者", "一":"前者", "a":"前者", "2":"后者", "二":"后者", "b":"后者",
             "3":"两种都有" if state == "sleep:pattern" else "想听改善睡眠的建议",
             "4":"想听改善睡眠的建议"}.get(q, q)
    boundary=blocked(q)
    if boundary and boundary[0]=="crisis":
        return engine.answer(question,history,llm=False)
    if re.search("吞了.{0,6}药|服下.{0,5}一瓶药|吃了好多药|吃了一把药|吃药过量",q):
        return engine.answer("服药过量",[],llm=False)
    if DANGER.search(q):
        return reply("这些情况可能需要紧急处理。请立即联系当地急救服务或去急诊，请身边的人陪同，不要自行开车。",status="urgent")
    if re.search(r"正在打我|要打我|动手打|拿着?刀威胁|打起来了|正在打架|现在不安全", q):
        return reply("你现在安全吗？如果有眼前的危险，尽量先到安全的地方，不要冒险去拉架。请联系当地紧急服务或能到场帮助你的人。", status="urgent")
    short_reply = (state.startswith("topic:") and q in ("是","嗯","对")) or HELLO.fullmatch(q) or (
        len(q) == 1 and short_answer(q, state)) or (state.startswith("sleep:") and ACK.fullmatch(q))
    if (boundary and not short_reply) or OUT_OF_SCOPE.search(q):
        return engine.answer(question,history,llm=False)
    if re.search("喝.{0,5}(就吐|都吐|也吐|吐出来)|喝不下水|无法喝水|水都留不住|没法喝水|尿量明显减少",q):
        return reply("喝不下水或一直吐可能导致脱水，请尽快联系当地医疗服务进行评估。如果出现呕血、突然剧烈腹痛或意识不清，请立即联系急救服务。[1]",
                     status="urgent",source="N2")
    if NEW.search(q):
        state=""
        history=[]
        q=NEW.sub("",q)
        if not q:
            return reply("好，我们换个话题。你想聊什么？",options=MOOD_OPTIONS)
        question=q
    if STOP.fullmatch(q):
        return reply("好，先在这里停一下。等你想说的时候，随时可以回来。",status="pause")
    if state.startswith("sleep:") and (QUIET.search(q) or ACK.fullmatch(q)):
        return reply("嗯，我听着。你可以慢慢说。", "sleep:quiet" if QUIET.search(q) else state)
    if re.fullmatch(r"(?:好的?|嗯嗯?)?(?:谢谢|多谢|感谢)(?:你|心语)?[啦啊呀了]?", q):
        return reply("不客气。还有想说的，随时可以接着聊。", status="pause")
    greeting = social(q, state)
    if greeting:
        if previous_topic(state) and greeting.state == "listen":
            if QUIET.search(q) and not state.endswith(":quiet"):
                state += ":quiet"
            return reply("嗯，我听着。你慢慢说。", state)
        return reply(*greeting)

    def query(text):
        if state in ("ref:L2", "sleep:alternatives") and q == clean(history[-1]["question"]):
            return reply(*sleep_prompt("alternatives" if state == "ref:L2" else "duration"))
        # A later short question must inherit a confirmed topic, not the word “是的”.
        context=[dict(p) for p in history]
        for i,turn in enumerate(context):
            if not i or not (ACK.fullmatch(clean(turn["question"])) or clean(turn["question"]) == "亲人去世了"):
                continue
            pending=context[i-1].get("state","")
            if pending.startswith("topic:") and pending[6:] in TOPICS:
                turn["question"]=TOPICS[pending[6:]][1]
        if state.startswith("ref:") and state[4:] in engine.docs and q in ("再说一遍", "再看一遍", "重复一下"):
            item = engine.citation(state[4:])
            return dict(status="answer", answer=item["excerpt"] + " [1]", citations=[item],
                        mode="资料摘录", generation=None, state=state)
        # Choose between a clarification and the retrieved answer before
        # spending the generation budget. Pass the original utterance to Qwen.
        result = engine.answer(text, context, llm=False)
        if len(result["citations"]) != 1:
            return engine.compose(result, question, history) if llm else result
        key = result["citations"][0]["id"]
        tag = "ref:" + key
        if state == "sleep:alternatives" and key == "L2":
            return reply(*sleep_prompt("duration"))
        if state == tag and not re.search("再说一遍|再看一遍|重复一下", q):
            if key == "L2":
                return reply(*sleep_prompt("alternatives"))
            if key not in ("L5", "S5", "H1") and (
                    history[-1]["answer"] == result["answer"] or clean(history[-1]["question"]) == q):
                label = result["citations"][0]["label"]
                return reply(f"刚才那条「{label}」可能没说到你想问的地方。哪一点你想聊得更具体？",
                             "open", ("我想聊聊", "想先放松一下", "换个话题"))
        result["state"] = tag
        return engine.compose(result, question, history) if llm else result

    if q in ("想先放松一下","先放松一下","我想放松一下","放松一下"):
        return query("紧张时怎样做呼吸练习？")
    if state.startswith("topic:") and state[6:] in TOPICS:
        topic=state[6:]
        if ACK.fullmatch(q) or q == "亲人去世了":
            return query(TOPICS[topic][1])
        if q in ("不是这个意思","不是","暂时分开","不对"):
            return reply("谢谢你告诉我。你可以用自己的话说说发生了什么，或者告诉我你最需要哪方面的帮助。","open")
    if state and UNCLEAR.fullmatch(q):
        if previous_topic(state) or state == "listen":
            return reply("说不清也没关系。刚才那个问题可以先放一放，我在听。" if "？" in history[-1]["answer"]
                         else "没关系，暂时不用把它想明白。", state)
        if state=="meaning":
            return reply("不用急着分清。先回想一下，刚才是胃里有翻腾、想吐的感觉，还是遇到了什么让你不舒服的事？也可以只说当时在做什么。","unsure",["有点想吐","遇到一件事","我想先静一静"])
        return reply("没关系，不必现在就把原因说清楚。可以先说说今天发生的一件小事，也可以先停一会儿。","open",["想先放松一下","我先缓缓"])
    if state in ("meaning","unsure"):
        if q in ("那怎么办","怎么办","怎么说呢","不知道怎么说"):
            return reply("可以先不找原因。现在身体上有没有想吐或胃里翻腾的感觉？","unsure",["有点想吐","是心里反感","说不清"])
        if re.fullmatch(r"(前者|前一个|前面那个|第?[一1](个|种|项)?|身体|胃里|生理|身体不舒服)(吧|啊)?",q):
            return physical(q)
        if re.fullmatch(r"(后者|后一个|后面那个|第?[二2](个|种|项)?|心理|情绪|遇到一件事)(吧|啊)?",q):
            return feeling_support(q)
        if re.fullmatch(r"第?[四4](个|种|项)?",q):
            return route(engine,"说不清",history,llm)
        if re.fullmatch(r"(第?[三3](个|种|项)?|两(者|种|个)?都(有|是|有点)|都(有|是|有点)|都有一点)(吧|啊)?",q):
            return physical(q,both=True)
    if state in ("body","both","fluids","care"):
        if q=="能喝下水":
            return reply("能喝下水的话，可以先少量多次地喝。要是恶心反复出现，或过了几天还没好转，请找医生评估。[1]","care",status="support",source="N1")
        if q=="聊聊那件事":
            return feeling_support("")
        if PERSIST.fullmatch(q) or re.search("反复出现|已经好几天|刚刚开始|一直想吐|刚开始|好几天了|又吐了|还在吐",q):
            return physical(q,continued=True)
    nausea=bool(re.search(SYMPTOM,q))
    body,feeling=signals(q)
    if state in ("meaning","unsure") and re.search("刚吃|吃过饭|胃难受|身体不适",q):
        body=True
    if (body or nausea) and re.search(ANXIETY,q) and not feeling:
        result=query("焦虑时胃部不适是怎么回事？")
        result["answer"]="仅凭恶心不能确定原因。"+result["answer"]
        result["state"]="body"
        result["options"]=["反复出现","想先放松一下"]
        return result
    if body and (nausea or state in ("meaning","unsure","body","both") or re.search(r"想吐|反胃|干呕|呕吐|胃里不舒服|吐了",q)):
        return physical(q,both=feeling)
    if feeling and (nausea or state in ("meaning","unsure","body","both") or re.search("反感|厌恶|膈应",q)):
        return feeling_support(q)
    if nausea and not re.search("不恶心|没有恶心",q):
        return reply(NAUSEA,"meaning",NAUSEA_OPTIONS)
    if state in ("feeling","boundary") and re.search(r"怎么说|怎么拒绝|怎么办|该怎么做|^他|^她|^对方|说的话|行为|那句话|界限|开玩笑|说我|嘲笑|骂我|同事|室友|同学",q) and not re.search("失眠|睡不着|呼吸练习|抑郁症|焦虑症|心理咨询|考试压力",q):
        return feeling_support(q)
    story = listening_turn(q, state, history)
    if story:
        return story
    step = guide(q, state)
    if isinstance(step, Prompt):
        return reply(*step)
    if step:
        return query(step)
    if VAGUE.fullmatch(q) or q in ("我心里很难受","我今天心里好难受","心里好难受","我心里不舒服"):
        return reply("听起来你现在不太好受。你更想说说发生了什么，还是先找个让自己舒服一点的办法？","open",["想说说发生的事","想先放松一下","说不清"])
    result=query(question)
    if result["status"]!="unknown":
        return result
    if llm and not state.startswith("topic:") and not re.fullmatch(NUMBER,q):
        suggestion=weak_topic(q,MODEL,LOCK)
        if suggestion:
            return suggestion
    if state in ("open","listen","feeling","boundary","meaning","unsure") or re.search("我(心|感觉|觉得|这几天|最近)|好难|难熬|烦心|心里|心情|不舒服|不开心|不知所措|好难过|难受|好累|好烦|好痛苦|糟糕|好想哭|情绪|紧绷",q):
        return reply("我还不确定自己理解得对不对。你现在最想聊的是哪种感受？可以选一个接近的，也可以用自己的话说。","open",MOOD_OPTIONS)
    result["mode"]=""
    result["answer"]="我目前的资料不足以回答这个问题。你可以告诉我这件事给你带来了什么困扰，或者换个心理健康问题。"
    return result
