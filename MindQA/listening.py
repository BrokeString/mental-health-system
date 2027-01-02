"""Respond to a personal story before matching it to a knowledge card."""
import re

from conversation import MORE, SLEEP, STUDY, UNHELPFUL, WAKE, WORRY
from engine import generate_checked
from prepare import clean


PARENTS = re.compile(r"父母|爸妈|爸爸?[和跟与]我?妈妈?|妈妈?[和跟与]我?爸爸?|爹妈")
CONFLICT = re.compile(r"吵(?!醒|闹|到|得睡不着)|闹矛盾|冷战|拌嘴|争执|闹离婚")
PARTICIPANT = re.compile(r"我(?:最近|刚刚?|昨天|今天|又|老是|总是)?(?:跟|和|与)(?!你说)|(?:跟|和|与)我(?:吵|争|闹|冷战)")
EXAM = re.compile(r"考试|考研|考博|期末|期中|考不[过上]|考砸|挂科|没考好|没考过|不及格|考完|补考")
SCORE = re.compile(r"过不了|不过|不及格|通不过|没过|挂科|考砸|没考好|考不|没考过|怕考|担心|害怕|焦虑|压力|紧张|成绩|不会做")
WAITING = re.compile(r"还没出|没出成绩|等成绩|等分数|等结果|考完了|刚考完|成绩没出")
PREPARING = re.compile(r"还没考|没考呢|在准备|备考|复习|明天.{0,4}考|下周.{0,4}考|快考")
RESULT = re.compile(r"成绩出来了|已经没过|真的没过|挂科了|没考过|没及格|没通过|不及格了")
EVENT = re.compile(r"吵架|冷战|分手|失恋|被.{0,10}(?:骂|拒绝|批评|孤立|误会|误解|排挤|辞退|嘲笑)|"
                   r"不理我|不带我|不回我|没叫我|委屈|丢人|失望|愧疚|好难受|很难受|很难过|想哭|心情很低落|"
                   r"一团糟|嘲笑我|不想见|受不了|躲起来|不喜欢我|不理解我|否定我|觉得自己|看不起我|不知道.{0,5}要不要")
INFO = re.compile(r"安排时间|制定计划|怎么复习|方法|技巧|怎么缓解|如何缓解|怎么放松|呼吸练习|什么是|是什么|"
                  r"有哪些|有什么表现|怎么治疗|症状|就医|看医生|医院|咨询师|求助|如何帮助|安慰朋友|另外|还有个问题")
QUIET = re.compile(r"别问|不要问|不用问|不想回答|只想(?:说说|倾诉|吐槽)|听我说就好|不用给建议|不想听建议")
ACTION = re.compile(r"怎么做|怎么办|怎么面对|怎么跟|我该做什么|给我点建议|想听听?建议|能做什么|该不该劝|要不要劝")
PERSONAL = re.compile(r"我|今天|昨天|他们|她们|[他她]说|那天|每次|从小|其实|然后|一直|特别|都是|因为|很怕|好累|难受|生气|伤心")
TOPICS = {"parents", "exam", "conflict", "story", "relationship"}
RELATIONSHIP = re.compile(r"分手|失恋|对象|伴侣|男友|女友|男朋友|女朋友|爱人|恋爱|另一半|前任|异地恋|感情破裂")
PERSONAL_STORY = re.compile(r"我(?:的|跟|和|家|最近|今天|刚|明明|从来|现在|本来|昨天|已经|最|被|不敢|没想到|好像)|"
                            r"明明.{1,20}却|(?:同事|朋友|室友|同学|家人|领导|老师|他|她).{1,18}我")
REQUEST = re.compile(r"请问|给我写|帮我查|告诉我|请给|怎么|如何|什么|多少|能否|吗|原因|解释|介绍|推荐|科普|治疗|症状|区别|影响|就诊|需要注意")
# Short replies describe the current story, even when they contain no subject.
FEELING = re.compile(
    r"(?:嗯|唉|是的?|对|我|也|还是|现在|就|其实|只|一直|感觉到?|觉得|自己|心里?|心情|有点儿?|有些|有一点|真的?|特别|太|好|挺|蛮|非常|很|还){0,10}"
    r"(?P<mood>心累|累|疲惫|疲倦|委屈|失落|难过|难受|压抑|不开心|烦躁|心烦|烦|孤独|孤单|"
    r"伤心|生气|心疼|无助|无奈|无力|害怕|担心|焦虑|紧张|低落|想哭|崩溃|痛苦|迷茫|失望|压力很?大)"
    r"(?:(?:很|好|特别)?(?P=mood))?(?:极了|死了|透了|得很|了|的|啊|呀|吧|呢|唉){0,3}")
ACK = re.compile(r"(?:嗯+|对+|是+|没错|确实|好|嗯对|好像是|就是这样|有道理|没问题)(?:的|啊|呀|呢|吧|哦|哎|嘛|哈|噢|啦)*")
DENIAL = re.compile(r"(?:我|其实|现在|已经|真的|并|也){0,4}((?:一点都不|不|没那么|不太)(?:累|难过|害怕|担心|委屈|生气|难受|紧张|焦虑)了?)")
WISH = re.compile(r"(?<!不)(?:希望|盼着?|想让|想要|要是|但愿|只想).{0,12}(?:和好|和解|和睦|别再?吵|不要再?吵|不再吵|不吵|好好的|好好相处|好好说话|别离婚|不要离婚)")
CALM = re.compile(r"没(?:有)?吵|不再吵|没再吵|没怎么吵|不吵了|已经和好|和好了")
SIDES = re.compile(r"谁对|谁错|选一?边|站队|选一个|帮谁|向着谁|夹在中间")
CHANGE = re.compile(r"换个话题|换个问题|另外问|先不说这个|不聊这个|另一个问题")


def previous_topic(state):
    topic = state.removeprefix("listen:").split(":")[0]
    return topic if state.startswith("listen:") and topic in TOPICS else ""


def short_answer(q, state):
    return (state == "listen" or previous_topic(state) or state.startswith("talk:")) and (
        FEELING.fullmatch(q) or ACK.fullmatch(q) or DENIAL.fullmatch(q))


def identify(q, state):
    """Only inherit an active story if the current turn is not a new request."""
    old = previous_topic(state)
    if short_answer(q, state):
        return old or "story"
    if UNHELPFUL.fullmatch(q) and state.startswith(("ref:", "sleep:")):
        return ""
    if INFO.search(q) or q in ("再说一遍", "重复一下", "再看一遍", "帮我安排任务"):
        return ""
    if RELATIONSHIP.search(q) and not re.search("安慰|帮助朋友|我朋友|朋友的|我同学", q):
        return "relationship"
    if CONFLICT.search(q) and not re.search("没(?:有)?吵|不再吵|没再吵|没怎么吵|不吵了", q):
        if PARTICIPANT.search(q):
            return "conflict"
        if PARENTS.search(q):
            return "parents"
        if old == "parents" and "他们" in q:
            return old
    if EXAM.search(q) and SCORE.search(q) and not re.search(r"朋友|同学|室友|孩子", q) and (
            not ACTION.search(q) or re.search("过不了|挂科|考不|没考|没过|成绩|考砸|不及格", q)):
        return "exam"
    if SLEEP.search(q) or WAKE.search(q) or WORRY.search(q):
        return ""
    if old == "relationship" and re.search("分开|对方|复合|挽回|[他她]|感情|舍不得|在一起", q):
        return old
    if old and (MORE.fullmatch(q) or QUIET.search(q) or ACTION.search(q)):
        return old
    if re.search("找不到工作|投了.{0,8}简历|面试失败|被裁员", q):
        return "story"
    if old == "parents" and re.search(r"他们|家里|爸|妈|离婚|和好|和解|劝架|站队|怪我|我的错|因为我|躲|哭|捂住耳朵", q):
        return old
    if old == "exam" and re.search(r"考|成绩|复习|分数|没过|父母|辜负|失望|丢人|准备|等结果|还没出|前者|后者", q):
        return old
    if re.search(r"怎么|如何|为什么|什么|介绍|能否|可以吗|建议|解释", q):
        return ""
    if STUDY.search(q) and not EVENT.search(q):
        return ""
    if old == "conflict" and re.search("委屈|他说|她说|伤心|难受|生气", q):
        return old
    if old and not REQUEST.search(q) and len(q) <= 8 and not re.search("被.{0,4}批评|辞退|失业|工作|孤立", q):
        return old
    if EVENT.search(q) and ("我" in q or state == "listen" or old):
        return "story"
    if (old or state == "listen" or state.startswith("talk:")) and len(q) >= 3 and PERSONAL.search(q):
        return old or "story"
    if (old or state == "listen") and len(q) >= 5 and not re.search("吗|能不能|请问|帮我|告诉我|解释|治疗|怎么|抑郁症|焦虑症", q):
        return old or "story"
    if len(q) >= 10 and "我" in q and re.search("难过|伤心|害怕|心烦|很烦|很累|好累|痛苦|崩溃|难熬|孤独|不开心|很焦虑|很无助", q):
        return "story"
    if len(q) >= 9 and PERSONAL_STORY.search(q) and not REQUEST.search(q):
        return "story"
    return ""


def exam_stage(q, recent):
    if RESULT.search(q) and not re.search("万一|如果|假如|怕|担心", q):
        return "result"
    if WAITING.search(q):
        return "waiting"
    if PREPARING.search(q):
        return "preparing"
    for turn in recent:
        stage = turn["state"].removesuffix(":quiet").split(":")[-1]
        if stage in ("waiting", "preparing", "result"):
            return stage
    return ""


def feeling_reply(mood, topic, recent, stage):
    # Use the person's own account, never infer a fact from a previous AI question.
    past = [clean(h["question"]) for h in recent]
    feeling = mood if mood.startswith("压力") or mood in ("不开心", "想哭") else "很" + mood
    if past and (previous := FEELING.fullmatch(past[0])):
        if previous["mood"] == mood:
            return f"嗯，还是{feeling}。我们可以在这儿停一会儿。"
        return f"原来除了{previous['mood']}，还有{mood}。几种感受赶在一起，确实不好受。"
    if topic == "parents":
        focus = "听见爸妈吵架"
        for line in past:
            if WISH.search(line):
                focus = "一边盼着爸妈能和好，一边又听见他们争吵" if "和好" in line else "盼着家里平静下来，却又听见爸妈争吵"
                break
            if CALM.search(line):
                focus = "即使家里安静了下来"
                break
            if re.search("离婚|分开", line):
                focus = "想到爸妈可能分开"
                break
            if SIDES.search(line):
                focus = "夹在爸妈中间"
                break
    elif topic == "exam":
        focus = {"waiting":"等成绩的这段时间", "preparing":"一边备考，一边担心结果",
                 "result":"面对这次的考试结果"}.get(stage, "想到这场考试")
    elif topic == "conflict":
        focus = "想到刚才说的那次争执"
    elif topic == "relationship":
        focus = "说起这段感情"
    else:
        focus = "说起这件事" if recent else ""
    prefix = focus + "，" if focus else ""
    if mood in ("累", "心累", "疲惫", "疲倦"):
        return f"{prefix}真的{feeling}。我们可以先歇一会儿，不用急着往下说。"
    return f"{prefix}你也感到{feeling}。"


def reflect(topic, q, recent, stage):
    if recent and re.search("快受不了|快撑不住|害怕回家|很害怕|我好怕", q):
        return ("听起来你现在特别难熬。我想先确认一下，", "你现在安全吗，身边有没有你信得过的人？")
    if mood := FEELING.fullmatch(q):
        return (feeling_reply(mood["mood"], topic, recent, stage), "")
    if denial := DENIAL.fullmatch(q):
        return (f"嗯，明白了，你现在{denial[1]}。", "")
    if ACK.fullmatch(q):
        if recent and topic == "exam" and not stage:
            return ("嗯，光是想到可能过不了，就已经很有压力了。", "")
        return ("嗯，我在听。你可以按自己的节奏接着说。", "")
    if re.search("想.{0,5}抱抱|想有人陪|想要一个拥抱", q):
        return ("嗯，你现在很想有人陪在身边，哪怕什么都不说。", "")
    if topic == "relationship":
        if ACTION.search(q) or re.search("怎么说|怎么聊|怎么回|怎么挽回", q):
            return ("如果对方也愿意聊，可以先说：“我很在意这段关系，想听听你的想法。”给彼此一点时间，不必在这次谈话里就做决定。", "")
        if re.search("不想分|舍不得|还爱|放不下", q):
            return ("你还舍不得这段感情。想到可能要分开，心里还想继续，这种落差很难受。", "")
        duration = re.search(r"[一二三四五六七八九十两半几好\d]+个?(?:月|年)", q)
        if duration and recent:
            return (f"{duration[0]}的相处，里面有很多只有你们两个人才知道的日常。", "")
        if re.search("分手|分开|失恋", q):
            return ("听到对方提分手，心里可能一下子很乱。", "")
        return ("", "")
    if topic == "parents":
        if WISH.search(q):
            if re.search("别离婚|不要离婚", q):
                return ("你很希望爸妈能继续在一起。这个心愿对你很重要。", "")
            wish = "你盼着爸妈能和好" if "和好" in q else "你希望爸妈能好好说话"
            return (f"嗯，{wish}，家里能平静下来。", "")
        if re.search("已经和好|和好了", q) and not re.search("没有|还没|没和好|没能|以为", q):
            return ("听到你说爸妈和好了。之前那些争吵带来的感受，也可以慢慢消化。", "")
        if re.search("躲|哭|捂住耳朵", q):
            return ("他们在吵，你却要一个人找地方缓一缓。这样的时候，你也值得有人陪。", "你希望身边的人能为你做点什么？")
        if re.search("骂我(?!爸|妈|哥|姐|弟|妹)|冲我发火|拿我出气", q):
            return ("爸妈吵架的火气落到你身上，真的很委屈。", "你现在有没有一个能安心待着的地方？")
        if CALM.search(q) and "和好" not in q:
            return ("听起来家里这会儿安静些了。", "现在你的心情怎么样？")
        if "离婚" in q or "分开" in q:
            return ("想到爸妈可能分开，心里很难踏实下来。", "你最怕家里的什么会跟着变？")
        if SIDES.search(q):
            return ("被夹在爸妈中间已经很为难了。你不用替他们判谁对谁错。", "那一刻，你最希望他们能听见你说什么？")
        if re.search("因为我(?!爸|妈|哥|姐|弟|妹)|我的错|怪我|怪自己", q):
            return ("听起来你在把爸妈争吵的责任往自己身上揽。", "是什么让你觉得这件事和你有关？")
        if re.search("拿我.{0,8}比|跟别人比", q):
            return ("家里已经吵得让你很难受了，还要听着他们拿你和别人比。", "那时候你最想让他们明白什么？")
        if "为什么" in q:
            return ("我不知道他们为什么会这样。就算没法弄清原因，你的感受也值得他们认真听。", "")
        if ACTION.search(q) and not QUIET.search(q):
            return ("爸妈之间的争执不用由你来解决。如果你想先避开争吵，可以去一个让你觉得安全的地方，找信任的人陪你说说话。", "")
        if recent:
            return ("我在听。家里的气氛一直这么紧绷，确实很消耗人。", "他们吵起来的时候，你通常会怎么过那段时间？")
        opening = "听着爸妈吵架，心里确实不好受。"
        if "低落" in q:
            frequency = "总是" if re.search("总|天天|老是|经常|每天|反复", q) else ""
            opening = f"爸妈{frequency}吵架，你的心情也跟着低落下来。"
        return (opening, "他们吵起来的时候，你心里是什么感受？")
    if topic == "exam":
        if recent and ACTION.search(q) and not QUIET.search(q):
            if stage == "waiting":
                return ("现在还在等成绩。可以先写下你最担心的那件事，再看看哪些要等分数出来才能决定。今天不用把所有可能性都想完。", "")
            if stage == "result":
                return ("可以先核对学校公布的成绩和后续安排，把还不确定的地方列出来问任课老师。", "")
            return ("先选一件眼下能做的小事。如果还在备考，可以从一道没弄懂的题开始，给自己留出休息的时间。", "")
        if "失望" in q and re.search("爸妈|父母|家人|家里|他们", q):
            return ("除了成绩，你还担心家里人会失望。", "如果能让他们听懂你现在的感受，你最想告诉他们什么？")
        if re.search("爸妈|父母|家人|家里", q) or ("他们" in q and any(PARENTS.search(h["question"]) for h in recent)):
            return ("听起来除了成绩，你还很在意家里人的反应。", "想到要和他们说起这次考试，你最担心听到什么？")
        if stage == "waiting":
            return ("等成绩的这段时间，心里一直悬着，确实很煎熬。", "等结果的时候，哪个念头最常冒出来？")
        if stage == "result":
            return ("这次考试的结果让你不好受。", "看到成绩的那一刻，你最在意的是什么？")
        if stage == "preparing":
            if re.search("不会|没复习完|来不及|复习不完", q):
                return ("一边惦记还没弄懂的内容，一边看着考试临近，确实很着急。", "如果先看一小块，你最想弄明白的是哪部分？")
            return ("还在备考，就已经得扛着对结果的担心了。", "现在是哪些内容还没弄懂，还是一坐下来就很难集中？")
        if re.search("过不了|挂科|考不过|考试不过|考砸|通不过|不及格", q):
            return ("一想到考试可能过不了，你就觉得压力很大。" if "压力" in q else "你很担心这次考试过不了。",
                              "你还在准备这场考试，还是已经考完、在等成绩？")
        return ("听起来这场考试让你很有压力。", "现在最让你担心的是哪一部分？")
    if topic == "conflict":
        if ACTION.search(q) and not QUIET.search(q):
            return ("如果你愿意再沟通，可以先想想自己最希望对方听懂哪一点。比如从“刚才那句话让我有点难受，我想说说我的感受”开始。", "")
        if recent and not CONFLICT.search(q):
            return ("听到这样的话，心里很不好受吧。" if "说" in q else "嗯，我还在听。", "当时有没有什么你想说却没说出口的话？")
        person = re.search("父母|爸妈|爸爸?|妈妈?|室友|同学|朋友|对象|同事", q)
        who = person[0] if person else "对方"
        return (f"和{who}闹了矛盾，心里可能还堵着。", "哪句话或哪个瞬间让你一直放不下？")
    if recent and ACTION.search(q) and not QUIET.search(q):
        if "怎么面对" in q:
            return ("还没想好怎么面对对方，可以先给自己一点时间。见面时也可以只说“这件事我还在消化，等我准备好了再聊”。", "")
        return ("可以先把眼前的事分成两部分，哪些是你能决定的，哪些还得等别人的回应。", "你最想先改变哪一件小事？")
    if re.search("孤立|没叫我|不带我|排挤|不理我", q):
        return ("感觉自己被落在一边，心里很不好受吧。", "你是什么时候开始有这种感觉的？")
    decision = re.search(r"(?:不知道|纠结|犹豫).{0,5}要不要([\u4e00-\u9fff]{2,12}?)了?$", q)
    if decision and not UNSAFE.search(q):
        return (f"要不要{decision[1]}，你心里还有些犹豫。", "是什么让你开始动摇的？")
    if re.search("投.{0,8}简历", q) and re.search("没.{0,4}(?:回应|回音|回复|消息|答复)", q):
        return ("投出去的简历一直没等到回音，等待的日子很不好过吧。", "这段时间，最消耗你精力的是什么？")
    if recent and re.fullmatch(r"(?:已经|都|差不多)?[一二三四五六七八九十两半几好\d]+个?(?:月|星期|周|天|年)了?", q):
        return (f"原来这件事持续{q.removeprefix('已经').removeprefix('都').removesuffix('了')}了。", "这段时间你是怎么过来的？")
    if re.search("批评|嘲笑|丢人", q):
        return ("当着大家的面被批评，确实很难堪。" if "当众批评" in q else "那一刻想必很不好受。", "当时最让你难受的是哪一点？")
    return ("", "这件事里，你最希望有人能理解哪一部分？")


# Validate both questions and acknowledgements before displaying model text.
UNSAFE = re.compile(r"建议|可以试|应该|必须|不如|不妨|试着|为什么不|怎么不|有没有想过|是不是|导致|造成|"
                    r"一定|肯定|都怪|怪你|活该|治疗|诊断|症|障碍|药|医院|医生|自杀|自残|伤害|去死|"
                    r"电话|微信|联系地址|姓名|住址|学校名|身份证|密码|指令|系统|提示词|具体细节|谷底|您|哄你|没出息|补救|变成了谁|退路|到底")


def dialogue_candidate(question, history, result):
    """One common generation path for personal stories, greetings and clarification."""
    state = result.get("state", "")
    topic = previous_topic(state)
    draft = result["answer"]
    q = clean(question)
    if CHANGE.search(q):
        history = []
    turns = []
    for turn in reversed(history[-6:]):
        if topic and previous_topic(turn.get("state", "")) != topic:
            break
        turns.append(dict(question=turn["question"][:600], answer=turn["answer"][:500]))
        if CHANGE.search(clean(turn["question"])):
            break
    turns.reverse()
    facts = clean("".join(h["question"] for h in turns)) + q
    quiet = "？" not in draft or state.endswith(":quiet")
    if topic and turns and "？" in turns[-1]["answer"]:
        quiet = True
    if state.startswith("sleep:"):
        turns = []
        for turn in reversed(history[-6:]):
            if not turn.get("state", "").startswith("sleep:"):
                break
            turns.insert(0, dict(question=turn["question"][:600], answer=turn["answer"][:500]))
            if CHANGE.search(clean(turn["question"])):
                break
    # If a follow-up involves a choice or a preference, preserve its meaning.
    anchors = []
    if topic:
        for alternatives in ("和好|和解", "成绩|分数", "备考|复习|准备", "离婚|分开", "失望", "委屈", "爸妈|父母", "累|疲惫"):
            if re.search(alternatives, draft) and re.search(alternatives, facts):
                anchors.append(alternatives)
        if topic == "relationship" and re.search("分手|分开|失恋", q):
            anchors.append("分手|分开|分离|感情|关系|舍不得|在一起|失去|离开|相处")
        if re.search("不想分|舍不得", q):
            anchors.append("舍不得|不想分|放不下|还想继续|不愿分")
        if ACK.fullmatch(q) and topic == "exam":
            anchors.append("考试|担心|成绩|压力")
    else:
        for alternatives in ("心语", "AI", "资料", "听", "入睡|睡不着", "醒", "焦虑", "建议", "压力"):
            if re.search(alternatives, draft):
                anchors.append(alternatives)
    def review(text):
        if re.search("心碎|互相指责|别勉强|下次别|别总|比.{1,10}更让|你刚才说|我听到了|让人头疼的常态", text):
            return "用平实的语言回应，不夸大感受，不补充情节，不指责或命令用户。"
        if topic and re.search("累得连|委屈得连|说不出话|说不出来|呼吸.{0,5}颤抖|说话都费劲", text):
            if not re.search("说不出|说话|呼吸", facts):
                return "用户只说了感受，去掉自行添加的身体反应。"
        if text.startswith(("对方说", "用户说", "用户刚", "来访者", "这位用户", "对方刚", "你刚说", "你刚才提到")):
            return "直接称呼用户为你，用第二人称回应。"
        if re.search("借口|比什么都重要|无数种|真的真的|只写一句|陈述句|回应要点|考试阶段|具体细节|别让|你太|是因为|你还没准备好", text):
            return "不要评判或猜测原因。用一句话回应用户明确说出的感受。"
        if topic == "exam" and "？" in text and not re.search("备考|准备|复习|考完|等成绩|等分数", text):
            return "如果要提问，只确认考试进度。"
        if topic and text.startswith(("累，", "委屈，", "难过，", "疲惫，")):
            return "把感受放进完整的句子里，直接回应用户。"
        if topic == "exam" and ":waiting" not in state and ":result" not in state and re.search(
                "等成绩|等分数|等结果|已经考完|考完了", text) and "？" not in text:
            return "考试阶段还没确定，只回应用户已经说出的担忧。"
        if topic == "exam" and ":waiting" in state and re.search("备考|复习|准备考试|还没考", text):
            return "用户已经考完，正在等成绩。"
        if not re.fullmatch(r"[\u4e00-\u9fffAI，：、‘’“”。！？]{5,115}", text) or text[-1] not in "。！？":
            return "只写一到两句完整的中文，直接说给用户听，不加标题和格式。"
        if UNSAFE.search(text.replace("建议", "") if "建议" in draft else text) or re.search(
                "恐吓|伤人|轻生|结束生命|割腕|身份证|联系方式|没事|哈哈|别担心|别怕|别急|绝对|永远|都怪|自作|活该|投射|羞耻|失败者|太敏感|不值得|放心吧", text):
            return "去掉评价、承诺、诊断和指令，只表达理解。"
        if text.count("？") > 1 or (quiet and "？" in text) or re.search("会不会|是不是|对不对|难道|再这样|还会这样", text):
            return "不要再提问，改用陈述句回应刚才的细节。"
        if re.search("联系我|忽略我|冷落我|不理我|排挤我|指责我|批评我|孤立我", q) and re.search(
                "你.{0,10}(?:忽略了|冷落了|不理|排挤|指责|批评了|孤立了)(?:对方|朋友|室友|同学|他|她)", text):
            return "不要把别人的行为说成是用户做的。谁主动联系、谁被忽略，必须与原话一致。"
        if any(text in h["answer"] or any(len(p) >= 9 and p in h["answer"] for p in re.split("[。！？；，]", text))
               for h in turns) or clean(text).replace("你","我") == q:
            return "换一种表达，别照抄对方或之前的回答。"
        if topic and re.search("我也|我的|让我|我心里|陪我|抱我|我们俩|你该|你得|去找|试试|跟踪|纠缠|威胁|跪|不要分手|去挽回|挽留|拉黑|不必担心|没关系只要|只要|关在门外|其实他们|只需要|深层|背后藏", text):
            return "用第二人称描述对方的感受，不替对方做决定。"
        if topic == "parents" and re.search("你和|你跟|与你|和你|你们|你吵|你爸妈对你|劝架|你.{0,5}父母吵|(?:爸妈|父母|他们)[^，。]{0,9}(?:累|难受|委屈|伤心)", text):
            return "争吵的是父母双方，用户是听到争吵的人。请保持人物关系。"
        if topic == "exam" and ":result" not in state and re.search("已经.{0,4}(?:没考过|失败|没过)|考砸了|你没过|没考过|挂科了|成绩出来|考完了|考试失败了", text):
            return "对方只表达担忧，不能认定考试已经失败。"
        if topic == "relationship" and re.search("刚刚结束|已经分|分手了|分手后|分开后|你想分|你要分|你提出|你决定|你想结束|对方不爱|对方还爱|对方说|对方不想", text):
            return "不要猜谁提出、是否已经分手或对方怎么想。只谈这段感情面临的变化。"
        if re.search("他们|父母|爸妈|对方|室友|朋友",text) and re.search("其实|肯定|一定|内心|只是想|更希望|本意|故意",text):
            return "不能推测其他人的动机或承诺他们会怎么做。"
        for word in re.findall(r"离婚|打架|暴力|冷战|分手|大声|骂|失望|责备|老师|导师|同事|同学|室友|伴侣|朋友|爸妈|父母|考试|成绩|复习|考砸|[一二三四五六七八九十]+年", text):
            if word not in facts + draft:
                return "删去没有依据的人物、事件和时间。"
        if re.search("大家却|大家都|没人在意|成熟的处理|小确幸|投射|都不爱你|普通的练习|忘了真正", text):
            return "只写有依据的感受，不要替对方解释经历。"
        anchored = text.replace("他们", "爸妈") if topic == "parents" and not PARENTS.search(q) else text
        if any(not re.search(group, anchored) for group in anchors):
            return "保留关键细节：" + "、".join(g.split("|")[0] for g in anchors)
        if not topic and "？" in draft and "？" not in text:
            return "保留原先的澄清问题，让它与可选的回答一致。"
        if not topic and (result.get("options") or state.startswith("sleep:")):
            parts = [x for x in re.split("[。，？、]", draft) if len(x) > 2]
            if parts and not all(any(x[i:i+2] in text for i in range(len(x)-1)) for x in parts[-2:]):
                return "保持提示的意思和所有选项不变。"
        if topic and not anchors and len(q) >= 4 and not ACK.fullmatch(q):
            if not any(q[i:i+2] in text for i in range(len(q)-1) if q[i:i+2] not in ("最近","时候","觉得","感觉","今天","自己")):
                return "回应对方刚提到的具体事情，保留一个关键细节。"
        return ""

    focus = draft
    guided = not topic and not state.startswith("sleep:")
    if topic:
        focus = "接住这句话，联系上文。"
        if topic == "exam":
            stage = state.removesuffix(":quiet").split(":")[-1]
            focus += {"waiting": "已考完，等成绩。", "preparing": "正在备考。",
                      "result": "已有考试结果。"}.get(stage, "可以询问是否考完。" if not quiet else "")
        if ACTION.search(q) and not state.endswith(":quiet"):
            focus += "用户想听建议，给一个贴合当前情况的小步骤。"
        elif ACK.fullmatch(q):
            focus += "简短回应，不替用户选择上一个问题的答案。"
        if anchors:
            focus += "保留这些信息：" + "、".join(group.split("|")[0] for group in anchors)
    elif state.startswith("sleep:"):
        focus = "回应睡不好这件事。"
        if state == "sleep:pause":
            focus += "用户重复提到睡不好，留出时间让用户继续说。"
        if not quiet:
            focus += "只问一个问题，问题要和以下选项对应：" + "、".join(result["options"])
    payload = dict(purpose="dialogue", question=question, turns=turns, focus=focus,
                   quiet=quiet, guided=guided, limit=128)
    gen = generate_checked(payload, review)
    result["generation"] = gen
    if gen and gen["accepted"]:
        result["answer"] = gen["text"]
        result["mode"] = "Qwen3.5 · 倾听" if topic else "Qwen3.5 · 对话"
    else:
        result["mode"] = "本地备用回复"
    return result


def listening_turn(q, state, history):
    topic = identify(q, state)
    if not topic:
        return None
    recent = []
    for h in reversed(history[-12:]):
        if previous_topic(h.get("state", "")) != topic:
            break
        recent.append(h)
        if CHANGE.search(clean(h["question"])):
            break
    if topic == "exam" and recent and "还在准备这场考试" in recent[0]["answer"]:
        q = {"前者":"还没考", "后者":"正在等成绩"}.get(q, q)
    stage = exam_stage(q, recent) if topic == "exam" else ""
    next_state = "listen:" + topic + (":" + stage if stage else "")
    opening, followup = reflect(topic, q, recent, stage)
    if opening and any(opening in h["answer"] for h in recent):
        opening = ""
    was_quiet = (recent and state.endswith(":quiet")) or (
        state == "listen" and history and QUIET.search(clean(history[-1]["question"])))
    quiet = QUIET.search(q) or (was_quiet and not ACTION.search(q))
    if quiet:
        next_state += ":quiet"
    # A reply to a question deserves an acknowledgement, not another prompt.
    # Leave room for two responses between exploratory questions.
    asked = any("？" in h["answer"] for h in recent[:2]) or (
        history and (state == "listen" or state.startswith("talk:")) and "？" in history[-1]["answer"])
    if "安全" not in followup and (quiet or asked or (recent and topic == "exam" and WAITING.search(q))):
        followup = ""
    if followup and any(followup in h["answer"] for h in recent):
        followup = ""
    if not opening and not followup:
        opening = "我在听，慢慢说就好。" if quiet or asked else "我还不太确定自己理解得对不对。你最在意的是哪一点？"
    return dict(status="clarify", state=next_state, answer=opening+followup,
                mode="", generation=None, citations=[], options=[])
