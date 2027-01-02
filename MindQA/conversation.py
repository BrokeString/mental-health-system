"""Short conversational turns. Keep medical content in the cited retrieval path."""
import re
from typing import NamedTuple


class Prompt(NamedTuple):
    answer: str
    state: str
    options: tuple[str, ...] = ()


START = ("我想聊聊", "我最近睡不好", "我有点焦虑")
TALK = ("我想继续说", "想听建议", "想先放松一下")
HELLO = re.compile(r"(?:心语)?(?:你好|您好|嗨|哈喽|哈啰|在吗|你在吗|在不在|早安?|早上好|下午好|晚上好|hello|hi|hey)[呀啊呢嘛吗]?")
COMPANY = re.compile(
    r"(?:我|你|我想|我只是想|我想找人|我想找个人)?(?:能不能|可以|能|想|能否)?"
    r"(?:陪我|跟我|和我|和你|跟你|听我)?(?:随便)?(?:聊聊天?|聊会儿?天?|聊天|聊一下|说说话?|说会儿?话|倾诉一下|倾诉|谈谈心)"
    r"(?:可以吗|好吗|行吗|吗|嘛|吧|呀|呢)?")


def social(q, state):
    q = q.removeprefix("心语")
    if q in ("你好吗", "你最近怎么样", "你今天怎么样"):
        return Prompt("谢谢你问我。我在这儿，愿意听你聊聊。你今天过得怎么样？", "listen")
    if HELLO.fullmatch(q):
        if state == "open":
            return Prompt("我在。想随便聊聊，还是有个具体的问题？", "open", START)
        return Prompt("你好，我是心语。今天想聊点什么？", "open", START)
    q = re.sub(r"^(?:你好|您好|嗨|哈喽)[呀啊]?", "", q)
    if re.fullmatch(r"(?:请问)?(?:你是谁|你叫什么(?:名字)?|你是(?:谁|什么|机器人|ai|真人|医生|心理咨询师)|介绍一下你自己)[呀啊吗]?", q):
        return Prompt("我是心语，一个心理健康科普助手。你可以跟我聊聊近况，也可以让我帮你查资料。我是 AI，不能替你做诊断。", "open", START)
    if re.fullmatch(r"(?:请问)?你(?:都|还)?(?:能|可以|会)(?:做|干|聊|回答|帮我做|帮我|帮我解决|提供)?什么(?:问题|帮助)?[呢呀啊]?", q):
        return Prompt("我可以听你说说最近的烦心事，也能帮你查睡眠、压力和心理咨询方面的资料。查到的内容可以点开看来源。", "open", START)
    if q in ("我只想倾诉", "我只想说说", "我不想听建议", "不要问问题", "听我说就好"):
        return Prompt("好，我先听。你想说多少都可以。", "listen")
    if COMPANY.fullmatch(q) or q in ("我想继续说", "想说说发生的事"):
        if state == "listen" or q == "我想继续说":
            return Prompt("嗯，你接着说。我先听，不急着给建议。", "listen")
        return Prompt("可以，我在听。最近有什么事让你特别想找个人说说？从你愿意讲的地方开始就好。", "listen")


# Values are search questions, never model-generated advice. Every shortcut
# goes through the same evidence, rejection and generation checks as typed input.
SLEEP_HELP = "晚上睡不着怎么办"
SLEEP_CARE = "失眠什么时候该就医"
WORRY_HELP = "总是胡思乱想怎么办"
STUDY_HELP = "考试压力大怎么安排时间"
TASK_HELP = "任务太多做不完怎么办"
HELP = {
    "study": STUDY_HELP, "tasks": TASK_HELP, "worry": WORRY_HELP,
    "anxious": "焦虑了如何缓解", "low": "情绪低落怎么办",
    "lonely": "感觉孤单时怎么获得支持", "stress": "压力大怎么缓解",
}
MORE = re.compile(r"(?:那|所以|那我|我)?(?:现在|具体|应该|该|可以)?(?:怎么办|怎么做|怎么缓解|怎么改善|怎么处理|如何缓解|能做什么|有什么办法|给我点建议|想听建议|想听听建议)[呀啊呢吗]?")
ASK = re.compile(r"怎么|怎样|如何|什么|为何|原因|为什么|办法|建议|求助|医生|就医|医院|症状|表现|治疗|影响|能否|是不是|有没有|区别|吗|请问|另外|还有|以及")
SLEEP = re.compile(r"失眠|睡不着|睡不好|睡眠不好|睡眠很差|入睡困难|难以入睡|睡不踏实|睡不进去|睡不安稳|翻来覆去|辗转反侧")
WAKE = re.compile(r"早醒|半夜醒|夜醒|醒得太早|醒了睡不着|(?:半夜|夜里|凌晨|睡着后|睡到一半).{0,6}醒")
ONSET = re.compile(r"睡不着|难以入睡|入睡困难|睡不进去|翻来覆去|辗转反侧|入睡难")
STUDY = re.compile(r"作业|论文|答辩|考试|学业|备考|期末|课题|导师")
STRESS = re.compile(r"压力|太多|好多|好累|紧张|焦虑|担心|害怕|做不完|写不完|来不及|忙不过来|赶不完|崩溃|烦|没考好|考砸")
WORRY = re.compile(r"胡思乱想|想太多|想个不停|脑子.{0,5}停不下|一直在想|反复想|想东想西")
UNHELPFUL = re.compile(r"(?:我|这些|都|已经|试过了?|试了|还是|了|那){0,6}(?:试过了?|试了|没用|没效果|没什么用|不行|没改善|没有用|没好转|说过了|你说过了|我?还有(?:别的|其他|什么)办法吗|换个方法)[啊呢]?")
DURATION = re.compile(r"(?:我|已经|大概|差不多|持续|有){0,3}(?:[一二三四五六七八九十半两几好0-9]+个?(?:天|晚|周|星期|月)|很久|好久|刚开始|这几天)了?")


def sleep_prompt(stage):
    if stage == "onset":
        return Prompt("躺着等睡意来，确实挺难熬的。那会儿脑子里有事反复在想，还是人很累却没睡意？",
                      "sleep:onset", ("脑子停不下来", "很累却没睡意", "想听改善睡眠的建议"))
    if stage == "wake":
        return Prompt("睡到一半就醒，确实让人困扰。醒来后你还能睡回去吗？",
                      "sleep:wake", ("很难再睡着", "还能睡回去", "白天也很困"))
    if stage == "duration":
        return Prompt("我们可以从时间说起。你大概从什么时候开始睡不好的？",
                      "sleep:duration", ("刚开始", "有几周了", "想听改善睡眠的建议"))
    if stage == "alternatives":
        return Prompt("我们换个角度看看。你想聊聊睡前在想什么、平时的习惯，还是已经试过的办法？",
                      "sleep:alternatives", ("睡前想太多", "睡前刷手机有影响吗", "咖啡会影响睡眠吗", "什么时候该就医"))
    return Prompt("最近没睡好，辛苦了。你是躺下后很久睡不着，还是睡着以后容易醒？",
                  "sleep:pattern", ("躺下后睡不着", "半夜总醒", "两种都有", "想听改善睡眠的建议"))


def sleep_followup(q, state):
    if q in ("想听改善睡眠的建议", "很累却没睡意", "很难再睡着", "醒了睡不着", "没有睡意") or MORE.fullmatch(q):
        return SLEEP_HELP
    if q in ("白天也很困", "影响白天了", "影响白天生活", "影响工作了") or re.fullmatch(
            r"(?:那|我|那我)?(?:什么时[候间]|多久|要不要|什么时候需要|什么时候应该|什么时候该|需要|要|该|应该)?(?:去)?(?:看医生|医院|就医|求助)[呢吗]?", q):
        return SLEEP_CARE
    if state in ("sleep:impact", "sleep:wake") and q in ("还能睡回去", "没什么影响", "还好"):
        return "夜里经常醒也算睡眠问题吗"
    if state == "sleep:pattern" and q in ("前者", "第一种", "第一个", "第1个"):
        return sleep_prompt("onset")
    if state == "sleep:pattern" and q in ("后者", "第二种", "第二个", "第2个"):
        return sleep_prompt("wake")
    if state == "sleep:onset" and q in ("前者", "第一种", "第一个", "第1个"):
        return WORRY_HELP
    if state == "sleep:onset" and q in ("后者", "第二种", "第二个", "第2个"):
        return SLEEP_HELP
    if q in ("两种都有", "都有") and state in ("sleep:onset", "sleep:pattern"):
        return sleep_prompt("duration")
    if DURATION.fullmatch(q) and state != "sleep:impact":
        return Prompt("明白了。白天上课、工作或做日常的事时，你感觉受影响了吗？",
                      "sleep:impact", ("白天也很困", "没什么影响", "想听改善睡眠的建议"))
    if not ASK.search(q) and WORRY.search(q) and not STUDY.search(q):
        return WORRY_HELP


def guide(q, state):
    """Return a conversational prompt, a focused search question or None."""
    sleeping = state.startswith(("sleep:", "ref:L"))
    if UNHELPFUL.fullmatch(q):
        if state == "sleep:alternatives":
            return sleep_prompt("duration")
        if sleeping:
            return sleep_prompt("alternatives")
        if state.startswith("ref:"):
            return Prompt("看来刚才的方法不太适合你。试的时候，最难的是哪一步？",
                          "listen", ("我想继续说", "换个话题"))
    if sleeping:
        step = sleep_followup(q, state)
        if step:
            return step
    if state.startswith("talk:") and MORE.fullmatch(q):
        return HELP.get(state[5:])
    if q == "帮我安排任务" and state in ("talk:study", "talk:tasks"):
        return TASK_HELP
    if SLEEP.search(q) and re.search("为什么|什么原因|怎么回事", q) and not re.search(
            "咖啡|手机|屏幕|另外|以及|还有|医生|就医|怎么办", q):
        return Prompt("单凭这一点，我还不能判断是什么让你睡不好。最近是躺下时思绪停不下来，还是作息或睡前习惯有变化？",
                      "sleep:causes", ("睡前想太多", "睡前刷手机有影响吗", "咖啡会影响睡眠吗", "什么时候该就医"))
    # Definition, advice and compound requests should still reach retrieval.
    if ASK.search(q) or len(q) > 90:
        return None
    if re.search(r"朋友|同学|室友|家人|孩子|他|她|别人", q):
        return None
    if state in ("talk:study", "talk:tasks", "listen") and re.search("做不完|写不完|时间不够|来不及|赶不完", q):
        return Prompt("一件还没做完，心里可能已经惦记着下一件了。愿意说说哪件事最赶吗？",
                      "talk:tasks", ("帮我安排任务", "我想继续说"))
    if state == "talk:study" and q == "担心结果":
        return Prompt("你最怕出现什么样的结果？可以只讲最担心的那一部分。", "talk:worry", ("想听建议", "我想继续说"))
    if STUDY.search(q) and (STRESS.search(q) or sleeping or state in ("listen", "talk:anxious", "talk:stress")):
        intro = "你刚才聊到睡眠，现在又说到学业。" if sleeping else "听起来学业上的事让你有些吃不消。"
        return Prompt(intro + "眼下最让你挂心的是时间不够，还是担心结果？",
                      "talk:study", ("担心做不完", "担心结果", "帮我安排任务", "我想继续说"))
    if re.search("不再失眠|没(?:有)?失眠|不失眠|不再睡不着|睡得好多了|睡眠好多了", q):
        return Prompt("听起来睡眠有了些变化。你想聊聊最近的变化，还是换个话题？", "open")
    if WORRY.search(q) and SLEEP.search(q):
        return WORRY_HELP
    if (SLEEP.search(q) or WAKE.search(q)) and not re.search("手机|咖啡|浓茶|屏幕", q):
        if state == "sleep:quiet":
            return Prompt("睡不好的这段时间，你想说多少都可以。", state)
        if state in ("sleep:pattern", "sleep:duration", "sleep:pause") and re.fullmatch(
                r"(?:我|最近|这几天|晚上|总是|有点|一直|还是|都|很|又|也|经常)*(?:失眠|睡不好|睡不着|睡眠不好)[了啊呀呢]?", q):
            if state == "sleep:pause":
                return Prompt("你可以接着说，我会听着。", state, ("想听改善睡眠的建议",))
            return Prompt("睡不好确实挺难熬的。暂时说不清也没关系。", "sleep:pause",
                          ("躺下后睡不着", "半夜总醒", "想听改善睡眠的建议"))
        if state == "ref:L2":
            return sleep_prompt("alternatives")
        if state == "sleep:alternatives":
            return sleep_prompt("duration")
        if state in ("sleep:wake", "sleep:onset", "sleep:impact"):
            return SLEEP_HELP
        if WAKE.search(q):
            return sleep_prompt("wake")
        if ONSET.search(q):
            return sleep_prompt("onset")
        if state == "sleep:pattern":
            return sleep_prompt("duration")
        return SLEEP_HELP if sleeping else sleep_prompt("pattern")
    for topic, pattern, response in FEELINGS:
        if re.fullmatch(pattern, q):
            if state == "talk:" + topic:
                return Prompt("这份感受还在。你希望我先听你说，还是一起找个现在能试的办法？", state, TALK[:2])
            return Prompt(response, "talk:" + topic, TALK)


FEELINGS = [
    ("anxious", r"(?:我|最近|这几天|今天|现在|感觉|有点|很|好|特别|总是){0,6}(?:紧张|焦虑|不安|慌)[了啊呀]?",
     "心里绷着的时候很难放松。你现在最担心的是什么？"),
    ("low", r"(?:我|最近|这几天|今天|现在|感觉|有点|很|好|特别|总是){0,6}(?:情绪低落|心情低落|低落|心情不好|不开心|难过)[了啊呀]?",
     "听起来心情挺低落的。最近发生了什么，还是这种感受没有明显的起因？"),
    ("lonely", r"(?:我|最近|这几天|今天|现在|感觉|觉得|有点|很|好|特别|总是){0,6}(?:孤单|孤独|寂寞|没人陪|没人说话)[了啊呀]?",
     "一个人扛着这些感受不容易。你最希望有人陪你做什么，或者听你说些什么？"),
    ("stress", r"(?:我的?|最近|这几天|今天|现在|感觉){0,4}压力(?:好|有点|很|特别|太|真)?大[了啊呀]?",
     "听起来你最近背着不少压力。哪件事占了你最多的心思？"),
]
