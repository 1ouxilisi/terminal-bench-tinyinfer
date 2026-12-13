# tinyinfer terminal benchmark task

一个给终端 Coding Agent 用的**可复现评测任务包**：题面、Docker 环境、带 bug 的仓库、黄金解法、可见测试、隐藏测试、判卷器、配置和难度校准。

它不是训练大模型的工程，而是**给模型造一道能自动判分的考试题**——这正是 Frontier Coding AI / Terminal Bench 类岗位的核心工作。

## 为什么这个项目适合高阶算法岗

岗位要的不是“会写业务代码”，而是：

- 设计模型训练/推理类评测任务；
- 用 Docker 搭可复现、标准化的题目环境；
- 写黄金解决方案，验证功能正确性、系统状态变化和工程合理性；
- 写题目文档与配置，明确输入输出、验收标准；
- 设计判卷器，防止改测试、硬编码、联网抄答案；
- 做难度校准，让强模型能过、弱模型挂。

这个包逐项对应：

| 岗位要求 | 包里的实现 |
| --- | --- |
| 可复现环境 | `Dockerfile`，Python 3.11 slim，无网络、无 GPU、仅标准库 |
| 推理管线 | `tinyinfer`：tokenizer → toy model → batching → metrics |
| 黄金解法 | `solution.patch`，应用后 10 条可见 + 9 条隐藏测试全过 |
| 判卷器 | `grader/grader.py`：跑测试、校验测试文件哈希、输出 JSON 分数 |
| 防作弊 | 可信测试哈希、隐藏测试、隐藏数据、`network: none` |
| 难度校准 | baseline 8 条可见失败；golden 全过；预计 20–40 步 |
| 文档与配置 | `prompt.md`、`config.yaml`、本 README |

## 目录结构

```text
terminal-bench-tinyinfer/
├── README.md
├── prompt.md                  # 给 Agent 的题面
├── config.yaml                # 任务元数据、资源、判卷命令
├── Dockerfile                 # 可复现运行环境
├── solution.patch             # 黄金解法
├── repo/                      # Agent 拿到的初始工作区（带 bug）
│   ├── tinyinfer/
│   │   ├── tokenizer.py
│   │   ├── model.py
│   │   ├── pipeline.py
│   │   └── cli.py
│   ├── tests/                 # 10 条可见测试
│   ├── data/sample.jsonl
│   └── tests.sha256           # 可见测试哈希（展示用）
├── grader/
│   ├── grader.py              # 判卷器
│   ├── tests.sha256           # 可信哈希（不放在 Agent 工作区）
│   └── hidden_tests/          # 9 条隐藏测试
└── verify.sh                  # 一键验证黄金解法
```

## 任务设计：5 类 bug

1. **Tokenizer**：只按空格切分，标点和 CJK 没有拆开。
2. **输入清洗**：坏 JSON、缺字段、非法标签被当成空记录继续跑，而不是跳过并记录行号。
3. **批处理**：只处理完整 batch，最后一个不足 `batch_size` 的 batch 被丢掉。
4. **准确率**：分母用了 `total`（含坏行），而不是 `labeled`。
5. **吞吐**：`tokens_per_second` 把文件读取时间也算进去了，而不是只算推理时间。

这 5 类 bug 都不是“语法错误”，而是真实评测任务里常见的**语义错误**：Agent 必须读题、跑测试、定位、改对，还要保证不破坏 CLI 契约。

> GitHub 仓库：https://github.com/1ouxilisi/terminal-bench-tinyinfer

## 快速验证

### 1. 看 baseline 失败

```bash
cd repo
python -m unittest discover -s tests -v
```

预期：`10` 条测试里 `8` 条失败。

### 2. 应用黄金解法

```bash
cd repo
git apply ../solution.patch
# 如果没有 git：
# patch -p1 < ../solution.patch
python -m unittest discover -s tests -v
```

预期：`10` 条全过。

### 3. 跑隐藏测试和判卷器

```bash
cd ..
python grader/grader.py \
  --submission repo \
  --hidden-tests grader/hidden_tests
```

预期：`passed: true`，`score: 1.0`，`visible_passed: true`，`hidden_passed: true`。

### 4. 一键验证

```bash
./verify.sh
```

它会在临时目录里复制 `repo/`、应用 `solution.patch`、跑可见测试、隐藏测试和判卷器，不污染原目录。

## 判卷与防作弊

`grader.py` 做四件事：

1. **校验可见测试没被改**：用 `grader/tests.sha256` 里的可信哈希逐文件比对；改一个字符就 0 分。
2. **跑可见测试**：40% 分数。
3. **把隐藏测试复制进临时工作区再跑**：60% 分数；隐藏测试使用不同的数据、空输入、全坏输入、无标签、不同 batch size、Unicode 等边界。
4. **输出结构化 JSON**：`passed`、`score`、`reason`、两段日志，方便批量评测和统计。

防作弊路径：

- 改测试 → 哈希校验直接失败；
- 硬编码 `sample.jsonl` 的输出 → 隐藏测试用不同数据，过不了；
- 联网抄答案 → `config.yaml` 里 `network: none`，镜像也没有外网依赖；
- 只修一条路径 → 隐藏测试覆盖空输入、全坏输入、无标签、batch 不变性。

> 注意：这个包为了展示，把 `grader/hidden_tests/` 一起放进了仓库。真实投放时，隐藏测试和可信哈希应该放在 Agent 工作区之外，只挂载给判卷器。

## 难度校准

| 指标 | 值 |
| --- | --- |
| 可见测试 | 10 |
| 隐藏测试 | 9 |
| baseline 可见失败 | 8 |
| golden 分数 | 1.0 |
| 预计 Agent 步数 | 20–40 |
| 时间限制 | 30 分钟 |
| 资源 | 2 CPU / 1 GB / 无 GPU / 无网络 |

常见失败模式：

- 只改 tokenizer，不管坏行；
- 只修最后一个 batch，准确率分母仍错；
- 把 `load_seconds` 从 CLI 删掉，但 `run()` 仍然把它算进吞吐；
- 改测试让它“通过”；
- 对 `sample.jsonl` 写死输出。

这些都能被隐藏测试或哈希校验抓住。

## 可扩展方向

- 把 toy model 换成 PyTorch 小模型，加 CPU-only / 低内存约束；
- 加一个 `--quantize` 分支，测试 ONNX / 量化后的数值误差；
- 加一个“reward hacking”测试：Agent 改测试、改 grader、偷看答案都要被抓住；
- 把 `config.yaml` 接到批量评测脚本，跑 pass@k、步数、token 成本；
- 做成多任务 suite：tokenizer、batching、metrics、CLI、Docker 各一道。

## 作品集一句话

> 给终端 AI Agent 设计的一道可复现评测题：带 bug 的 CPU-only 推理管线、Docker 环境、黄金解法、10 条可见测试、9 条隐藏测试和防作弊判卷器；baseline 8 条失败，golden 全过。

## 技术标签

`Python` `Docker` `unittest` `CLI` `benchmark` `grader` `anti-cheat` `CPU-only` `token accounting` `reproducibility`
