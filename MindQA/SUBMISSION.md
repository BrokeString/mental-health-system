# 心语 MindQA · 2026 年 01-NLP 提交手册

适用环境为 Windows、PowerShell 和 GitHub 网页。先把源码推到自己的 MindQA，再从自己的课程副本发起合并请求。**看到老师仓库里的 PR 编号和你的报告，才算完成这次 PR 提交。**

[课程总要求](https://github.com/CAI-testbooks/LLM-Course/blob/main/LLM-Course-Assignments-2026/README.md) · [NLP 细则](https://github.com/CAI-testbooks/LLM-Course/blob/main/LLM-Course-Assignments-2026/01-NLP/README.md) · [选题登记](https://github.com/CAI-testbooks/LLM-Course/issues) · [查看课程 PR](https://github.com/CAI-testbooks/LLM-Course/pulls)

## 先看提交路线

```mermaid
flowchart TD
    A["电脑上的 MindQA"] -->|"add 选文件 → commit 保存版本 → push 上传"| B["你的账号 / MindQA · 完整源码"]
    B -->|"记录本次版本号，转换报告链接"| C["学号-姓名-01-NLP.md"]
    D["CAI-testbooks / LLM-Course"] -->|"Fork 一次"| E["你的账号 / LLM-Course"]
    E -->|"从 main 新建作业分支"| F["你的作业分支"]
    C -->|"放入 01-NLP/submissions/"| F
    F -->|"Pull Request · 请老师查看并合并"| D
    B -.-> G["检查：仓库公开，未上传模型和密钥"]
    F -.-> H["检查：目标是老师的 main，差异中只有自己的文件"]
```

| 操作 | 白话解释 | 对你有什么用 |
|---|---|---|
| Fork | 在自己 GitHub 账号下创建老师仓库的关联副本 | 你可以在副本里改文件，再向老师提 PR |
| Clone | 把远端仓库下载成带版本记录的本地目录 | 本手册用网页操作课程副本，可以省略这一步 |
| Branch | 从某个版本分出一条修改路线 | 用作业分支交报告，让课程副本的 main 方便同步 |
| Add → Commit → Push | 选文件 → 保存本地版本 → 上传到远端 | 只有 push 成功后，别人才能从远端看到这个本地版本 |
| Pull | 把远端更新取回并整合进当前本地分支 | 多台电脑开发时同步代码 |
| Pull Request，简称 PR | 请目标仓库审核并合并某个分支的修改 | 在老师仓库留下可审阅的进度记录 |
| Merge | 将通过审核的修改合入目标分支 | 课程仓库由维护者处理，提交后保留 PR 链接即可 |

### 哪些只做一次，哪些每次做

| 阶段 | 你的 MindQA | 课程仓库 |
|---|---|---|
| 首次 | 建公开仓库，传完整源码、数据、依赖清单、测试、结果和说明 | 按课程要求在对应 Issue 登记选题，Fork，建议交一份可阅读的初稿 |
| 迭代 | 提交改过的文件和新增测试，依赖或运行方法变动时更新对应清单和 README | 记录本次改动、验证结果和代码版本，按已有 PR 状态更新 |
| 最终 | 确保能从干净目录复现，保留基线和最终结果 | 提交完整报告、最终代码链接及演示材料，检查 PR 和课堂截止时间 |

课程鼓励每周或每两周更新，过程性迭代占 30 分。初稿和分支命名属于本手册建议。课程没有规定每次都另写一份完整报告。最终版按总说明在结课前一周提交，具体以课堂通知为准。遵守独立完成和组队报备要求，工具辅助情况按课程规定如实说明。

> **两份说明的差异**　总说明推荐独立公开代码仓库，并要求报告放入课程目录、附仓库链接。NLP 细则要求所有代码放在“该 GitHub 仓库”，没有明确是否还要复制进课程仓库。本手册按独立仓库公开完整代码、课程 PR 关联具体版本的方式操作。若老师要求课程库也含源码，按其指定目录补交源码，避免覆盖同学文件。标题优先用 NLP 专项格式，最终提交前再看课堂是否统一要求总说明的 `[最终作业]` 格式。

## 1　创建个人代码仓库

先到[课程 Issues](https://github.com/CAI-testbooks/LLM-Course/issues) 查找 NLP 报名帖，按“学号 + 姓名 + 选题”登记，已登记可跳过。再打开 [GitHub 新建仓库](https://github.com/new)。

| 网页字段 | 建议选择 |
|---|---|
| Owner | 你的 GitHub 账号 |
| Repository name | `MindQA`，已建同名项目先检查内容，避免重复创建 |
| Description | 心语 · 基于 Qwen 和检索增强生成的中文心理健康知识问答系统 |
| Visibility | 课程推荐 Public。先确认允许公开学号、姓名及截图，去除真实咨询记录和私人信息 |
| Add README / .gitignore / License | 本地已有项目，建空仓库时都不选，避免产生两套初始历史。开源许可另按授权决定 |

点 **Create repository**，保留页面上的 HTTPS 地址。已经有提交的远程仓库请先对照历史，勿强制推送。参见 [GitHub 导入已有项目指南](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)。

## 2　把本地 MindQA 上传到个人仓库

以下命令按块运行，出现红色报错先停下来。示例中的用户名、学号、姓名请换成自己的。重新打开 PowerShell 后，请先运行下面的变量块。

```powershell
Set-Location -LiteralPath 'E:\研究生作业\大模型\MindQA'
$UserName = '你的GitHub用户名'
$Student = '你的学号'
$RealName = '你的姓名'
$Repo = "https://github.com/$UserName/MindQA"
$Report = "$Student-$RealName-01-NLP.md"
git --version
Get-ChildItem -Force -Name
```

**先处理报告。** 在文件管理器中显示扩展名，把 `学号-姓名-01-NLP.md` 改成实际文件名，如 `20231234-张三-01-NLP.md`。填写报告顶部的学号、姓名和日期，加入个人代码仓库链接，同步修改 README 的报告链接。若不希望在个人项目重复展示身份，可保留原模板名，只在课程副本填写身份，并在下方导出步骤把源文件名改成实际名称。课程报告本身也可能公开。

**先测试。** 已安装好环境的这台电脑可以运行以下命令。其他电脑先按 [项目说明](README.md) 安装依赖。

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest -v test_system test_dialogue
.\start.cmd
```

看到网页后试问“晚上总是睡不着，怎么改善？”和“那什么时候需要看医生？”，检查引用是否从 L2 切到 L5。用 Ctrl+C 结束本次启动，或在另一个终端继续。测试有失败就先记录和排查。

**首次初始化。** 先运行 `git status`。当它提示当前目录还没有 Git 仓库，且你已确认当前目录是 MindQA，才执行以下初始化命令。已有仓库用 `git remote -v` 检查绑定地址，跳过重复操作。

```powershell
git init -b main
git remote add origin "$Repo.git"
git remote -v
git config user.name
git config user.email
```

如果后两项为空，用 `git config user.name "你的显示名"` 和 `git config user.email "你的Git提交邮箱"` 设置本仓库身份。邮箱会出现在提交记录中，可使用 GitHub 邮箱设置里提供的 noreply 地址。

**选文件并检查。** 下列命令仅选择当前项目需要的路径。保留本手册，因为 README 链接到了它。

```powershell
git add -- .gitignore README.md SUBMISSION.md requirements.txt start.cmd $Report
git add -- '*.py' data results web llm/package.json llm/package-lock.json llm/server.mjs
git diff --cached --stat
git status --short
git ls-files | Select-String '(^|/)(\.venv|node_modules|runtime|cache|__pycache__)(/|$)|\.gguf$|(^|/)\.env($|\.)'
```

最后一条正常应无输出。另检查暂存文件里有无账号令牌、真实问答、带隐私的截图和多余日志。首次上传前若误选了文件，用 `git rm --cached -- "文件路径"` 取消跟踪并保留本地文件，目录加 `-r`。已公开的密钥要立即撤销并更换。

| 交到 MindQA | 留在电脑 |
|---|---|
| Python 源码、网页、推理服务、测试、启动脚本、报告与文档 | `.venv/`、`llm/node_modules/`、`__pycache__/` |
| `requirements.txt`、`package.json`、`package-lock.json` | `runtime/`、`*.gguf`、`cache/`、`.env` |
| `data/`、可公开的评测结果、截图及图表 | 真实用户聊天、密钥、下载缓存、私人日志 |

**确认后上传。** 第一次可能弹出浏览器登录授权。不要把令牌写进代码或仓库地址。

```powershell
git commit -m "提交心语初版：知识检索、多轮问答、网页与基线评测"
git push -u origin main
git status -sb
git rev-parse HEAD
```

打开个人 MindQA 仓库，确认能看到 README 和源码。复制最后一条输出的版本号（commit SHA），它可以让老师查看提交当时的代码，即使以后 main 又发生变化。

## 3　Fork 老师的仓库

1. 打开 [CAI-testbooks/LLM-Course](https://github.com/CAI-testbooks/LLM-Course)，确认是作业仓库。另一个教材仓库用于查课程资料。
2. 点右上角 **Fork → Create a new fork**。Owner 选自己，名称保留 `LLM-Course`，只复制 main 即可。已有 Fork 就直接打开它。
3. 进入 `你的账号/LLM-Course`，检查仓库名下方有 **forked from CAI-testbooks/LLM-Course**。若 main 落后，在 main 上点 **Sync fork → Update branch**。有冲突时先保留自己改动，避免点丢弃提交。
4. 在左上角分支菜单中，从 main 创建 `nlp-学号-v1`，将学号替换为真实数字。确认分支下拉框显示新分支。后面课程文件只改在这个分支上。

[GitHub 同步 Fork 指南](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/working-with-forks/syncing-a-fork)

## 4　生成课程报告副本，保留图片与源码链接

当前报告引用了 `results/metrics.png`、`results/demo.png`、`results/clarify.png` 和多处本地源码。单独复制 Markdown 会让它们指错目录。下面的可选命令适用于当前报告格式，把图片和源码指向本次上传的 GitHub 版本，保留项目里的原文件。若手动处理，也可以直接复制 GitHub 的永久链接。

在 **MindQA 根目录**、第 2 节同一个 PowerShell 窗口中运行。先确认 `git status -sb` 没有未提交改动或待推送提交。若个人仓库保留模板名，把第二行换成 `$Source = '学号-姓名-01-NLP.md'`。命令会覆盖系统临时目录中同名的导出副本。

```powershell
$Revision = git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw '请先完成本地提交' }
$Source = $Report
$Body = Get-Content -LiteralPath $Source -Raw -Encoding utf8 -ErrorAction Stop
$Body = $Body -replace '!\[([^\]]*)\]\((results/[^)]+\.png)\)', ('![$1](' + $Repo + '/blob/' + $Revision + '/$2?raw=true)')
$Body = $Body -replace '\]\((?!https?://|#)([^)]+)\)', ('](' + $Repo + '/blob/' + $Revision + '/$1)')
$Out = Join-Path $env:TEMP $Report
$Body = "[代码仓库]($Repo) · [本次源码]($Repo/tree/$Revision)" + [Environment]::NewLine + [Environment]::NewLine + $Body
Set-Content -LiteralPath $Out -Value $Body -Encoding utf8
Write-Output $Out
```

在文本编辑器中打开输出路径，核对姓名、学号、版本链接、图表和本次进展。报告中的 `127.0.0.1` 只能在运行项目的电脑上访问，标成“本地启动后可用”。没有公网 Demo 就提供截图和启动方法。若个人项目已添加相同的仓库链接，课程副本中保留一份即可。

**放进课程分支。** 进入自己 Fork 的作业分支，打开 `LLM-Course-Assignments-2026/01-NLP/`，点 **Add file → Create new file**。在文件名框输入下面的相对路径，输入斜杠即可创建下一级目录。

```text
submissions/20231234-张三-01-NLP.md
```

替换示例身份，粘贴导出副本的全文，点 **Preview** 检查图片，再点 **Commit changes**，提交到当前作业分支。若已进入 submissions，只填文件名。后续已有本人的报告就点铅笔编辑原文件，避免创建重复版本。课程也允许同名 PDF。

## 5　从 Fork 向老师发起 PR

打开[课程仓库的 PR 页面](https://github.com/CAI-testbooks/LLM-Course/pulls)，点 **New pull request → compare across forks**，核对四个位置。

| GitHub 字段 | 选择 |
|---|---|
| base repository（接收方） | `CAI-testbooks/LLM-Course` |
| base（目标分支） | `main` |
| head repository（提交方） | `你的账号/LLM-Course` |
| compare（你的改动） | `nlp-学号-v1` |

向下看差异，确认只出现自己的报告或老师指定的附件。若看到同学文件、大量删除或整个环境，先退回检查。点 **Create pull request**，按 [NLP 细则](https://github.com/CAI-testbooks/LLM-Course/blob/main/LLM-Course-Assignments-2026/01-NLP/README.md) 填标题。

```text
[作业01-NLP] 学号 姓名 - 领域特定RAG问答系统
```

核对时课程根目录未找到 `.github/pull_request_template.md`，NLP 目录也还没有 submissions。若网页自动出现模板，保留并填全各项。没有模板时可复制下面的初版描述，替换尖括号内容并按实际情况删改。

```markdown
## 心语 · 中文心理健康知识问答系统（初版）

- 代码仓库 https://github.com/<用户名>/MindQA
- 本次代码 https://github.com/<用户名>/MindQA/tree/<完整提交号>
- 报告 LLM-Course-Assignments-2026/01-NLP/submissions/<学号>-<姓名>-01-NLP.md
- 演示 本机启动 start.cmd，界面与引用回看见报告截图。<有在线演示时附链接>

### 本次成果与改进
从 76 条知识卡片构造 7,964 条合成问答，采用字符 TF-IDF 检索和本地 Qwen 生成。
针对复合问题和多轮追问加入问题拆分与主题继承，生成检查失败时返回资料摘编。

### 验证与自评依据
- 复现与部署：提供数据处理、索引拟合、推理、评测、测试和 FastAPI 启动脚本。
- 技术与评测：自建 60 题上基线 43/60，增强版 59/60，引用 F1 从 0.7573 提升到 0.9821。
- 长上下文：一条合成测试输入 34,414 tokens，详见 results/long.json。
- 过程、报告与展示：<本轮解决的问题、测试结果、图表或截图位置>

### 已知问题和下一步
日常寒暄覆盖有限，连续表达失眠可能重复同一段资料。下一轮计划增加对话回归测试。
上述分数只适用于自建题，不能代表开放咨询的实际效果。
```

再次点 **Create pull request** 完成提交。确认地址形如 `github.com/CAI-testbooks/LLM-Course/pull/数字`，保存链接，检查 **Files changed** 与 **Conversation**。若误建为草稿，准备好后点 **Ready for review**。不要自行关闭等待老师审核的 PR。[GitHub 从 Fork 创建 PR 指南](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request-from-a-fork)

## 6　第二次开始，按上次 PR 状态操作

先在本地 MindQA 做实际改进。下例假设本次确实修改了对话处理和测试，路径按实际改动替换。

```powershell
git status --short
.\.venv\Scripts\python.exe -X utf8 -m unittest -v test_system test_dialogue
git add -- dialogue.py test_dialogue.py
git diff --cached
git commit -m "改善日常问候识别并增加对话回归测试"
git push
git rev-parse HEAD
```

结果与文档变化时一起提交，新增依赖时同步更新依赖清单。保留旧评测作为基线，避免把旧成绩标为新版本实测。重新执行第 4 节更新版本链接，并在课程报告中补一行“日期、改动、验证、已知问题、代码版本”。把需要长期保留的进展同步写回项目报告，避免下一次导出漏掉。

| 上一次课程 PR | 这一次怎么做 |
|---|---|
| Open，继续同一轮修改 | 在原 Fork 的同一作业分支编辑报告并提交，已有 PR 自动更新。在 PR 下说明新增内容，检查最新提交 |
| Merged，上一轮已合并 | 回 Fork 的 main 同步老师仓库，从更新后的 main 新建 `nlp-学号-v2`，编辑原报告，再开新 PR |
| Closed，未合并 | 先读关闭原因。按反馈修正并在允许时重新打开，或从最新 main 建新分支并带上尚未合入的内容 |

**只推送个人 MindQA 不会自动更新课程 PR。** 两个仓库各有独立的提交记录。老师要求分轮开 PR 时按课堂安排执行。

## 7　交前验收与排错

- [ ] 报告包含项目概述、来源与清洗分块、方法、结果表格与曲线、问题分析与创新、演示、未来方向。
- [ ] 说明 5k 以上数据如何生成，区分合成样本与独立卡片。说明拟合了检索索引，Qwen 使用预训练权重，LoRA/SFT 为可选项。
- [ ] 验证多轮、超过 32k tokens 的实测、引用与不确定问题拒答。准确率、引用 F1、幻觉率分别交代样本、分母和复核方式，勿把误引率直接当幻觉率。
- [ ] 用未登录窗口检查代码仓库、固定版本和截图能打开。用单独目录下载该版本试跑，验证依赖及模型下载说明。
- [ ] 搜索报告和 PR 中的示例姓名、下划线、尖括号、旧版本号。确认文件名无双重后缀，保存课程 PR 链接。

| 现象 | 优先检查 |
|---|---|
| `not a git repository` | 先用 `Get-Location` 查路径。首次只在 MindQA 根目录初始化 |
| `remote origin already exists` | `git remote -v` 核对 URL，地址正确就跳过添加 |
| `non-fast-forward` 或推送被拒 | 用 `git fetch origin` 和 `git log --oneline --graph --all -12` 看远端历史。保留双方改动，避免强推 |
| 网页出现 `There isn’t anything to compare` | 检查报告是否提交到 Fork 作业分支，且 compare 选了该分支 |
| 报告图片不显示 | 检查仓库可见性、版本是否已推送、文件名大小写、图片链接及网络 |
| PR 提示冲突 | 对照老师最新 main，保留同学文件，仅处理自己报告的变化。不确定时先备份自己的报告 |

