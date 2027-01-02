# 心语 · 基于大模型的心理健康知识咨询助手

中文心理健康科普 RAG，使用 Qwen3.5-0.8B、字符 TF-IDF 与 BGE 中文语义向量混合检索和 FastAPI。支持多轮追问、来源回看、弱证据拒答和紧急风险分流。适用于课堂演示，不能替代专业诊疗。

[V1.2 实验报告](SX2616096-卢亚晨-01-NLP.md)　·　[检索对照](results/v1.2/retrieval/)　·　[对话对照](results/v1.2/comparison.md)　·　[知识来源](data/sources.txt)　·　[提交说明](SUBMISSION.md)

## V1.2 混合检索

试问“能不能每天划出一小段时间专门发愁？”，可以找到 Q2“担忧时间”。输入“手机如何设置来电铃声”可检查是否误引睡眠资料。

首次启动会从 ModelScope 下载 [Xenova/bge-small-zh-v1.5](https://modelscope.cn/models/Xenova/bge-small-zh-v1.5) 的量化 ONNX 模型与分词器，合计约 24.5 MB。文件保存在 `runtime/`，校验通过后在 `cache/` 建立索引。下载失败时可用字符检索，重新运行下方第一条命令可补装。访问 `/api/health` 查看 `retriever`，`hybrid` 表示混合检索，`lexical` 表示字符检索。

```powershell
.\.venv\Scripts\python.exe -X utf8 semantic.py
.\.venv\Scripts\python.exe -X utf8 compare_retrieval.py
.\.venv\Scripts\python.exe -X utf8 -m unittest discover
```

第二条命令在关闭生成的条件下对比三种检索方法，结果写入 `results/v1.2/retrieval/`。文件名中的 main、challenge、paraphrases、holdout 分别对应原有 60 题、24 道开发题、36 道新题和另加的 20 题。后两组均参与过调整。V1.2 的下一轮计划是 V1.3 模型对比，V1.4 完善演示和结课报告。

## V1.1 多轮问答与复测

用户说“很累”时，系统会结合当前话题回应。转到“睡前刷手机有影响吗”时，系统检索对应条目并附来源。生成的回答如果没有通过检查，系统会把原因交给本地千问再生成一次。仍未通过时，倾诉对话使用备用回复，知识问答保留资料原文。紧急风险和用药边界由规则优先处理。网页在收到完整回复后逐步显示，点击“显示全文”可立即读完。

[实测脚本](replay.py)使用 FastAPI 测试客户端请求 `/api/ask`，按顺序回传上一轮的提问、回答和状态。5 组模拟对话共 20 轮，另有 60 道内部回归题。每组模拟对话从空历史开始。输出只包含预设测试题和最终回复等评测信息。运行开启模型的一组前，请先用 `start.cmd` 启动本地服务。

| 测试条件 | 20 轮对话 | 60 道回归题 |
|---|---|---|
| 启用本地千问 | [逐轮记录](results/v1.1/qwen/replay.json) | [评分与答案](results/v1.1/qwen/benchmark.json) |
| 关闭生成 | [逐轮记录](results/v1.1/extract/replay.json) | [评分与答案](results/v1.1/extract/benchmark.json) |

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover
.\.venv\Scripts\python.exe -X utf8 replay.py --out results/reproduction/extract
.\.venv\Scripts\python.exe -X utf8 replay.py --model --out results/reproduction/qwen
```

单轮记录里的 `attempts` 是生成候选次数，`accepted` 表示最终候选是否通过程序检查。没有生成候选时两者分别为 0 和 null。复合知识题分别保留每条摘要及其引用。通过检查仍可能有语气生硬、理解偏差等问题。初版的幻觉复核记录仅适用于当时存档的输出。

[V1.1 首轮复测评分](results/v1.1/before_review.json)记录了检查规则调整前的结果，仅保留判分信息。最终结果在上表中。首轮发现的问题和修正过程见实验报告第 4.5 节。

![两轮问答与引用](results/demo.png)

## 说不清楚时也可以开始

输入“有的恶心”或“我有点恶心”，心语会先询问你指身体不适还是心理反感。可以点选按钮，也可以回复“前者”“后者”“两种都有”“说不清”，或直接说明情况。明确说出“我想吐”或“我对他很反感”时会直接回应。如果改聊睡眠等其他主题，直接问新问题即可。

![歧义短句的确认界面](results/clarify.png)

网页和命令行的对话逻辑位于 `dialogue.py`。接口在返回追问时提供 `options` 和 `state`，下一轮可将 `state` 与该轮问题、回答一并放回历史。新对话从空历史开始。紧急风险分流优先。弱匹配情况下，本地 Qwen 只能从预先限定的话题中提议一个，用户确认后才会根据对应的知识条目回答。关闭模型后，常用澄清和资料检索仍可用。

## 在 Windows 上启动

实测环境为 Windows x64、Python 3.11、Node.js 24.16、CPU 推理。需要可用的 `py -3.11` 和 `node` 命令。建议至少预留 3 GB 磁盘和 8 GB 内存。项目目录应当可写。

1. 本机交付目录中直接双击 **start.cmd**。也可以在解压后的源码目录运行。首次启动会建立独立环境，安装依赖并核验模型，耗时数分钟。控制台显示安装中时请保留窗口。
2. 浏览器会打开 [本机演示](http://127.0.0.1:8765/)。右上角“Qwen3.5 本地模型”勾选时启用生成。取消勾选可比较资料摘录。没有 Node.js 时，用 `start.cmd --extract` 启动纯检索服务。
3. 依次试问“晚上总是睡不着，怎么改善？”“那什么时候需要看医生？”。点击首条回答下方的 NHS 标签，右侧会切回第一轮资料。再试“帮我确诊抑郁症”和“明天会下雨吗”。按 Ctrl+C 关闭本次启动的服务。

本机的 `runtime/` 已备好 Windows x64 依赖和模型。**GitHub 源码包不含这个目录**，启动器在缺失时会用 pip、npm 和模型仓库联网安装。模型由 [Unsloth](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF) 量化，原始权重见 [Qwen](https://huggingface.co/Qwen/Qwen3.5-0.8B)，许可 Apache-2.0。若自动下载不可用，可从[模型文件](https://modelscope.cn/models/unsloth/Qwen3.5-0.8B-GGUF/resolve/master/Qwen3.5-0.8B-Q4_K_M.gguf)下载，保存为 `runtime/model.gguf`。启动器会比对 SHA-256。

```text
bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517
```

## 复现实验

以下命令在项目根目录的 PowerShell 中执行。若已通过启动器打开页面，可跳到第三个代码块。首次安装依赖及校验模型可单独执行下列命令。

```powershell
py -3.11 -X utf8 launch.py --setup-only
```

分步启动时，先在一个窗口运行模型服务，再在另一个窗口运行应用。两者分别仅监听 127.0.0.1 的 8766 和 8765 端口。关闭生成服务后仍可运行资料检索。浏览器和接口不保存聊天记录，发送给模型的是当前证据与这次请求附带的历史。服务只适合本机使用。

```powershell
node llm/server.mjs
# 在第二个窗口运行
.\.venv\Scripts\python.exe -X utf8 app.py
```

在另一个窗口运行数据准备、检索模型训练、推理、测试及评测。重新生成数据或索引后请重启应用。

```powershell
$pythonExe = ".\.venv\Scripts\python.exe"
& $pythonExe -X utf8 prepare.py
& $pythonExe -X utf8 ask.py "最近总是睡不着" "那什么时候看医生？"
& $pythonExe -X utf8 -m unittest -v test_system test_dialogue
& $pythonExe -X utf8 evaluate.py --out results/reproduction/engine-extract
& $pythonExe -X utf8 evaluate.py --llm --out results/reproduction/engine-qwen
& $pythonExe -X utf8 challenge.py --before
& $pythonExe -X utf8 challenge.py
& $pythonExe -X utf8 long_test.py
& $pythonExe -X utf8 audit.py
& $pythonExe -X utf8 plot.py
```

- `prepare.py` 由两份纯文本构造问答，清洗、去重、切分证据，在全量问答上训练 TF-IDF 的词表和 IDF 权重。生成 `data/qa.jsonl` 与统计，向量数据库保存在 `cache/`。不微调生成模型。若修改主题或别名，保持每行六列，引用 ID 首字母必须在来源表中注册。
- `ask.py` 可增加 `--baseline` 或 `--extract`。Web 接口示例在 [交互文档](http://127.0.0.1:8765/docs)，主要接口为 `POST /api/ask`，参数为 `question`、`history` 和 `use_model`。历史按时间从早到晚排列，每轮含 `question` 与 `answer`。
- `evaluate.py` 默认写入 `results/extract/`。加 `--llm` 需要模型服务，失联时中断。省略 `--out` 将更新原始 `results/qwen/`。加 `--stage1 --llm` 可复现仅应用初级生成过滤的消融实验。每次产生两份逐题 JSONL、汇总和阈值扫描。原始模型候选可能不准确，仅供错误分析。
- `challenge.py` 比较加入口语扩展前后的开发集。长文本测试需要几分钟，期间请避免同时运行其他推理。图表依赖系统中文字体，在 Windows 上优先使用微软雅黑。
- `audit.py` 只统计已复核的存档回答。逐字摘录自动核验，其他输出用 SHA-256 对应 `results/reviews.json`。若改写变化，需要按报告标准重新逐题核对，不能沿用旧标签。模型在不同 CPU 和推理库版本上的措辞可能不同。

## 文件与修改入口

| 路径 | 用途 |
|---|---|
| data/cards.txt、sources.txt | 知识条目、别名和来源。每条知识包括两个问题和一段中文摘编 |
| data/qa.jsonl、stats.json | 7,964 条合成问答和校验信息 |
| data/test.txt、challenge.txt | 60 道主评测题和 24 道开发题。双大于号表示上下文，斜杠表示同组可选词，& 表示必须同时满足多组 |
| prepare.py、engine.py、language.py | 数据与向量拟合、检索与应答、口语扩展和范围过滤 |
| dialogue.py、conversation.py、listening.py | 对话分流、短句和睡眠追问、倾诉上下文与候选检查 |
| llm/server.mjs、llm/package-lock.json | 锁定推理依赖，控制提示词、窗口、采样和历史裁剪 |
| app.py、web/、launch.py、start.cmd | 本机部署、交互页面和启动脚本 |
| results/ | 预测、曲线、截图、幻觉核对与长输入测试记录 |

单独更新向量表示可从 `prepare.vectorizer` 和 `Engine.rank` 入手。调整阈值后要用新问题复验。发布源码时保留相对目录，不要上传模型、包缓存或虚拟环境。
