# Evidence Skills

**周报写着增长 40.5%，本周净额也算对了。多出来的增长是哪来的？**

[在线试一试 →](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh) · [English](README.md) · [本地运行](#运行三个样例)

![本周净销售额 281，周报把上期写成了 200。两行明细加起来是 250，增幅应为 12.4%。](docs/report-zh.svg)

三个可以分开使用的 Agent Skill。每个都带一份工作指引、一个本地 Python 脚本和一组虚构材料。脚本核对数字和原文，最后一句怎么写，由你判断。

## 选一个用

选一个 ZIP，解压到独立文件夹。可以单独运行脚本，也能[交给 Agent 使用](#交给-agent-使用)。

**[周报溯源](skills/trace-weekly-report/SKILL.md)** · [下载 ZIP](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/trace-weekly-report.zip)<br>
按两期明细重算。即使换过行号，只要同一期的原始流水编码重复，脚本就会列出可疑行，暂缓计算增幅。门店范围和统计周期仍需你确认。[这笔合计能填 92 吗？](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh#amount)

> 把这周的报告和两期明细对一下。哪几行数据会改变标题里的结论？

**[面试复盘](skills/interview-evidence/SKILL.md)** · [下载 ZIP](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/interview-evidence.zip)<br>
“我做了分诊表”和“团队更早发现了重复工单”是两件事。定位回答原句，分清个人行动、团队结果和下一步设想，标出缺证据的数字。

> 帮我练这段回答。把我做的事和团队成果分开，再问我一个最值得补充的问题。

**[改稿保真](skills/edit-with-voice/SKILL.md)** · [下载 ZIP](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/edit-with-voice.zip)<br>
从“大概省了 12.5%，样本还没跑完”改到“节省了 12.5%”，数字没动，语气却变了。按句选取修改，撤回时从原稿重新生成。这里的百分比是虚构的，语气是否合适由作者判断。

> 帮我把这段话写短一点。别把我没把握的事说死，改过的每一句都留下原话。

### “ship the patch” 能证明补丁发了吗？

[先看访谈原文](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh#quote)。解压面试复盘 ZIP，在含 `SKILL.md` 的目录用 Python 3.9+ 运行。

```sh
python3 scripts/locate.py examples/turns.json examples/quotes.json
```

六条引语里三条能唯一定位。退出码 1 提醒你还有三条没有定位到唯一出处。Q5 虽然在 T04 里，整句却是 “We did **not** ship the patch.”。Q6 说的是可能的计划。拿到位置后，请回读原话再引用。[输入格式与逐条判断](skills/interview-evidence/SKILL.md#check-the-transcript-separately)

### 同样是“五月上线”，哪句能算成果？

[对照两句访谈原话](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh#may)。一句说“我在五月上线了”，另一句说“我可能在五月上线”。解压面试复盘包后，在 Skill 目录里跑一遍中英文对照。

```sh
python3 scripts/review.py examples/may.json --lang zh
```

看 `zh-2` 和 `en-2`。引文位置找到了，归属仍是 `unknown`。下一步该追问实际进度。[脚本怎样识别提示词](skills/interview-evidence/SKILL.md#does-ship-in-may-describe-a-result)

### 订金和尾款，哪笔用欧元？

[对照两版付款说明](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh#currency)。原稿是**订金 40 美元，尾款 90 欧元**。建议稿写成了**订金 40 欧元，尾款 90 美元**。只看数字和币种清单，两版完全一样。

在解压后的 `edit-with-voice` 目录运行预检。

```sh
python3 scripts/review_edit.py examples/currency-swap.txt --review examples/currency-swap.json --preview 1,2
```

两句都会提示 `currency-changed`。脚本按顺序核对每个数字旁边的币种。单独的 `$` 不会被当作美元。请逐笔核对原始账单，再决定是否采纳。[查看支持范围](skills/edit-with-voice/SKILL.md#which-amount-is-in-euros)。

### 多了一个点，服务费少了九成

[对照两版费率](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh#decimal)。原稿是 `5%`，建议稿是 `.5%`。按虚构的 1,000 美元账单算，服务费从 50 美元变成了 5 美元。在解压后的 `edit-with-voice` 目录运行下面的命令。

```sh
python3 scripts/review_edit.py examples/one-dot.txt --review examples/one-dot.json --preview 1,2
```

两句都会提示 `numbers-changed`，退出码为 1。把 `.5%` 补写成 `0.5%` 则不会告警。是否采纳由你决定。旧审阅文件如果把小数拆成两句，请保留旧文件，从原稿重新生成审阅单并核对句子编号。

### 试一条可能改过头的建议

[先在线对照原句](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh#edit)。要在本地检查，解压上面的改稿 ZIP，在含 `SKILL.md` 的目录运行下面最后一行。也可以准备好 Node.js、Git 和 Python 3.9+，在新建的空项目中执行三行。

```sh
DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 npx skills@1.11.0 add shizhen-yi/evidence-skills --skill edit-with-voice --project --agent codex --copy
cd .agents/skills/edit-with-voice
python3 scripts/review_edit.py examples/fictional-bilingual-draft.txt --review examples/proposed.json --preview 2,4
```

第 2 句和第 4 句都显示 `qualifiers-changed`。退出码 1 提醒你看一眼，原稿保持不动。换成 `--accept 2` 只会将第 2 句的修改写进标准输出，警告不会阻止应用。这里两句都建议保留原文。没有警告也需要自己核实语义。[查看选择和撤回步骤](skills/edit-with-voice/SKILL.md#try-a-reversible-edit)

前两行使用指定版本的安装工具，下载的是仓库当前版本。安装会写入 `skills-lock.json`，并可能覆盖同名 Skill。审阅安装内容后再确认。真实审稿单含原文，请妥善保存。

局限也很具体。如果把“试点已到第 3 周”改成“试点在第 3 周结束”，预检可能漏掉。把数字拼出来（5 → five）也可能触发提醒。

## 运行三个样例

准备 Git 和 Python 3.9 或更高版本，在新目录执行。

```sh
git clone https://github.com/shizhen-yi/evidence-skills.git
cd evidence-skills
python3 tools/replay.py
python3 -m unittest discover -s tests
```

下载后，脚本只用 Python 标准库，可以断网运行，无需模型或密钥。回放命令会把三个 Skill 复制到临时目录，分别运行并核对结果。你会看到周报增幅从 40.5% 纠正到 12.4%，面试回答缺少量化证据，改稿只应用第 2 句并跳过第 4 句。

想看完整的周报差异，可以在仓库根目录执行下面两行。

```sh
cd skills/trace-weekly-report
python3 scripts/trace_report.py examples/wrong-base.json
```

[这份样例](skills/trace-weekly-report/examples/wrong-base.json)里，本周销售 300，退货 19，净额 281。上周两行净额分别是 130 和 120。脚本返回 `review`，同时列出上周的两个行号。如果只交给它一个上期总数，它只能按这个数验算，无法确认这个数本身。

### 这份周报能写 100 美元吗？

[在线试第二份周报](https://shizhen-yi.github.io/shizhen-yi/evidence-skills/?lang=zh#total)，或在上一步的 Skill 目录里运行[两行样例](skills/trace-weekly-report/examples/mixed-currency.json)。

```sh
python3 scripts/trace_report.py examples/mixed-currency.json
```

L1 是 80 美元，L2 是 20 欧元。原稿直接相加，写成 100 美元，增长 25%。脚本返回 `review` 和 `currency_mixed`，列出两个行号。币种核清前，合计、上期基数和增幅都留空。

脚本只比较标签，不做换汇。完全没提供币种标签时，仍只验算数字。详见[输入规则](skills/trace-weekly-report/SKILL.md#prepare-the-rows)。

### 这笔合计能填 92 吗？

第一笔是 `80`，第二笔是 `"1__2"`。删掉下划线，合计刚好和周报里的 92 对上了。可门店原始单据上到底写了多少？

在 `skills/trace-weekly-report` 目录运行[这份样例](skills/trace-weekly-report/examples/damaged-amount.json)。

```sh
python3 scripts/trace_report.py examples/damaged-amount.json
```

脚本会指出第二行 L2 的 `source_rows[1].sales`，以退出码 2 停止，不输出合计。查到原始金额后再重跑。

从 1.2.0 起，`reported` 里无法识别的字段也会触发 `review`。例如 `growthPercent` 和 `growth_pct` 的单位可能不同，先核对含义再改列名。备注等额外信息请放在 `reported` 外。

## 交给 Agent 使用

从 [skills](skills) 复制你需要的完整文件夹，或把一个 ZIP 解压到新的同名目录。确保 `SKILL.md` 就在这个目录第一层。以 Codex 为例，路径可以是 `~/.codex/skills/trace-weekly-report/SKILL.md`。保留已有安装，新开会话后用 `$trace-weekly-report` 先试虚构样例。

Agent 负责理解原文、追问和改写。使用私人材料前，请确认 Agent 的数据处理设置。脚本在本机运行，生成的复核记录可能包含原文，请妥善保存。

[MIT 许可](LICENSE) · [下载包校验值](docs/SHA256SUMS.txt) · 使用 [Skillpack](https://github.com/shizhen-yi/skillpack) 打包。
