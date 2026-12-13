# 作品集条目：终端评测任务包

**项目名**  
Terminal Bench 任务包：CPU-only 推理管线

**一句话**  
给终端 AI Agent 设计的一道可复现评测题：带 bug 的 CPU-only 推理管线、Docker 环境、黄金解法、10 条可见测试、9 条隐藏测试和防作弊判卷器。

**背景**  
高阶 Coding Agent 的评测不能只靠“跑不跑得起来”，还要看它能不能读题、定位语义 bug、保持 CLI 契约、不修改测试、不硬编码样例。这个任务包把这几件事做成一个可自动判分的闭环。

**我做了什么**

- 设计 5 类语义 bug：tokenizer、坏行清洗、partial batch、accuracy 分母、throughput 统计口径。
- 写题面 `prompt.md`，明确 tokenizer 规则、输入校验、批处理、报告字段和 CLI 契约。
- 写黄金解法 `solution.patch`，应用后可见测试和隐藏测试全过。
- 写 10 条可见测试和 9 条隐藏测试，覆盖空输入、全坏输入、无标签、不同 batch size、Unicode 和 CLI。
- 写判卷器 `grader.py`：校验可见测试哈希、跑两套测试、输出结构化 JSON 分数。
- 用 `Dockerfile` 固定 Python 3.11、无网络、无 GPU、仅标准库，保证可复现。
- 做难度校准：baseline 8 条可见失败，golden 1.0，预计 20–40 步。

**指标**

- 5 类 bug
- 10 条可见测试 / 9 条隐藏测试
- baseline 8 条失败 → golden 全过
- 2 CPU / 1 GB / 无 GPU / 无网络
- 3 类防作弊：改测试、硬编码、联网

**技术标签**  
Python · Docker · unittest · CLI · benchmark · grader · anti-cheat · CPU-only · token accounting

**链接**  
- GitHub：https://github.com/1ouxilisi/terminal-bench-tinyinfer
- 任务包：`terminal-bench-tinyinfer/`
- 黄金解法：`solution.patch`
- 判卷器：`grader/grader.py`
