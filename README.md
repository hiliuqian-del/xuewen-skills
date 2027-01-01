# 学问技能包 · Xuewen Skills

[![CI](https://github.com/hiliuqian-del/xuewen-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/hiliuqian-del/xuewen-skills/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-stdlib%20only-brightgreen)](#为什么不是又一份提示词合集)
[![Skills](https://img.shields.io/badge/Agent%20Skills-11-orange)](#技能一览)
[![Tests](https://img.shields.io/badge/Tests-16%20passed-success)](#质检与测试)

给 AI Agent 用的 **11 个开源知识与决策框架技能**：覆盖**八字、紫微斗数、易经、六爻、奇门遁甲、梅花易数、堪舆（风水）、孙子兵法、鬼谷子、厚黑学、心理学**。

基于 [Agent Skills](https://agentskills.io) 开放规范（`SKILL.md`），兼容 **Claude Code、DeepSeek Harness (DSH)、Antigravity、Codex、Cursor、OpenClaw** 等支持技能目录的 Agent。7 个计算型技能配备**纯 Python 标准库零依赖排盘/起卦脚本**，内置**原典条目直查**与**盲推隔离规则**，专治大模型算错历法、胡编古文和顺着记忆瞎套。

> [English Summary](#english-overview) · [痛点对比](#为什么不是又一份提示词合集) · [实测输出](#实测输出预览) · [技能一览](#技能一览) · [安装](#安装与更新) · [测试](#质检与测试) · [口径声明](#定位与口径)

<!-- TODO: 后续可放一张「裸模型瞎算 vs 脚本精算 + 三栏原文引用」对比图，如 docs/compare.png -->

---

## English Overview

**Xuewen Skills** is a collection of **11 MIT-licensed Agent Skills** (`SKILL.md` format) covering Chinese traditional knowledge systems and modern decision frameworks: **BaZi (Four Pillars), Zi Wei Dou Shu, I Ching (Zhouyi), Liu Yao, Qi Men Dun Jia, Mei Hua Yi Shu, Feng Shui (Kanyu), Sun Tzu's Art of War, Guiguzi, Houhei, and Cognitive Psychology**.

- **Deterministic, zero-dependency Python engines** (stdlib only, Python 3.10+) for all 7 computational skills—no `pip install`, no LLM calendar/modulo hallucinations.
- **Grounded classical lookups**: verified tables embedded directly in scripts (`120` BaZi *Qiongtong Baojian* entries, `81` Qi Men *Shigan Keying* formations, `64` I Ching *Daxiang* & original-text entries) with strict 3-column output rules (*Original Text / Literal Translation / Modern Mapping*).
- **Blind-inference isolation**: explicitly forbids back-fitting known user memory onto charts or readings.
- **Cross-platform CI**: validated on Ubuntu & Windows (Python 3.10 / 3.12) via `scripts/validate_skills.py` and 16 regression tests.

> **Disclaimer**: Provided strictly as cultural, historical, and decision-framework reference—not fortune-telling guarantees or medical, legal, financial, or clinical advice.

---

## 为什么不是又一份提示词合集

直接让大模型看八字、起奇门、引古籍，翻车点几乎固定。这个仓库把能用程序锁死的部分全部下沉到脚本和核验表：

| 常见翻车点 | 纯 Prompt 技能 | Xuewen Skills |
|---|---|---|
| 公历转四柱 / 节气 / 真太阳时 / 排局 | 大模型心算，容易差一天、错节气、乱定局 | 7 个**纯 Python 标准库**脚本精确计算（含 24 节气精算、晚子时三口径、拆补法定局） |
| 外部依赖与环境折腾 | 常需 Node / 第三方包 / MCP 常驻服务 | **零第三方依赖**，有 Python 3.10+ 就能直接跑，支持 `--json` 输出二次集成 |
| 古文引用幻觉 | 凭训练语料默写，张冠李戴或编造句读 | 随盘直出库内原典（120 / 81 / 64 全覆盖单测）+ **原文白名单与三栏拆分** |
| 迎合用户记忆“很准” | 拿已知经历反套命盘/卦象充当灵验 | 7 门数术 `SKILL.md` 明文加锁**盲推隔离**，禁止反套档案与历史记忆 |
| 跨工具维护与质量保证 | 散装 Markdown，断链和格式错误没人管 | CI 自动跑 `validate_skills.py` + 16 组回归单测（Ubuntu / Windows × Python 3.10 / 3.12） |

---

## 实测输出预览

运行奇门遁甲排盘脚本（无任何第三方依赖）：

```bash
python qimen/scripts/paipan.py --datetime "2026-12-18 15:50"
```

实际终端输出（逐字截取）：

```text
局数：阴遁4局（大雪·上元·拆补法；四柱 丙午 庚子 丙寅 丙申）
日时：丙寅日 丙申时 ｜ 旬首：甲午辛 ｜ 旬空：辰巳 ｜ 马星：寅
值符：天蓬（落乾六） ｜ 值使：休门（落艮八）

| 宫位 | 八神 | 九星 | 八门 | 天盘奇仪 | 地盘 | 格局/神煞提示 |
|---|---|---|---|---|---|---|
| 巽四(东南) | 白虎 | 天英[囚] | 伤门 | 壬 | 戊 | 空亡、壬击刑、壬入墓(参考) |
| 离九(南) | 六合 | 天芮/天禽[休] | 杜门 | 庚/乙 | 壬 | 小格/上格（凶格） |
| 坤二(西南) | 太阴 | 天柱[旺] | 景门 | 丁 | 庚 | — |
| 震三(东) | 玄武 | 天辅[废] | 生门 | 戊 | 己 | 戊击刑 |
| 中五(中) | — | — | — | — | 乙 | 中五寄坤二宫 |
| 兑七(西) | 螣蛇 | 天心[旺] | 死门 | 丙 | 丁 | — |
| 艮八(东北) | 九地 | 天冲[废] | 休门 | 己 | 癸 | 马星(寅)、己入墓(参考) |
| 坎一(北) | 九天 | 天任[休] | 开门 | 癸 | 辛 | — |
| 乾六(西北) | 值符 | 天蓬[相] | 惊门 | 辛 | 丙 | — |

克应原典直查（《十干克应》·references/keying.md，星气依《御定奇门宝鉴》月令五气诀）：
- 巽四(东南) 天英[囚]·伤门 ｜ 壬+戊 小蛇化龙（吉）：事业发达、贵人提拔，女性占孕或喜事吉庆
- 离九(南) 天芮/天禽[休]·杜门 ｜ 庚+壬 小格 / 上格（远行失道）（凶）：远行迷失、音信不通、消息滞塞
- 离九(南) 天芮/天禽[休]·杜门 ｜ 乙+壬 日奇入地（凶）：尊卑悖乱、是非暗害，防小人背后生事
- 坤二(西南) 天柱[旺]·景门 ｜ 丁+庚 文书阻隔 / 织女寻牛（凶）：文书不达、音信隔绝，行人归迟，或因私招怨
- 震三(东) 天辅[废]·生门 ｜ 戊+己 贵人入狱（凶）：公私皆不利，陷于僵局受困，待冲破入墓之时方有转机
- 兑七(西) 天心[旺]·死门 ｜ 丙+丁 星奇朱雀 / 月奇朱雀（吉）：贵人文书大吉；得**生门**为「天遁」吉格（常人宜守常度）
- 艮八(东北) 天冲[废]·休门 ｜ 己+癸 地刑玄武（凶）：病患沉疴、词讼囚困，多由隐晦私事引发
- 坎一(北) 天任[休]·开门 ｜ 癸+辛 网盖天牢（凶）：占病占讼皆凶、误触法网；吉门吉星可虚惊脱险
- 乾六(西北) 天蓬[相]·惊门 ｜ 辛+丙 干合悖师（中/偏凶）：丙辛虽合然易因钱财契约起纷争，吉门可就、凶门致讼
```

所有排盘/起卦脚本同样支持 `--json`，方便接入其他工作流或 MCP 封装：

```bash
python bazi/scripts/paipan.py --datetime "1990-09-09 10:00" --gender 男 --json
python qimen/scripts/paipan.py --datetime "2026-12-18 15:50" --json
python ziwei-doushu/scripts/paipan.py --year-stem 乙 --year-branch 巳 --month 4 --day 11 --hour-branch 丑 --gender 女 --json
```

---

## 技能一览

所有技能彼此独立，支持全装或按需单装。

### 五术类（7 个纯标准库排盘/起卦脚本 + 典籍直查）

| 技能 | 目录 | 脚本能力 | 典籍与参考表 |
|---|---|---|---|
| 八字（BaZi） | [`bazi`](bazi/) | [paipan.py](bazi/scripts/paipan.py) — 公历转四柱（Meeus 节气精算）、真太阳时、三口径晚子时、十神藏干、纳音空亡、起运大运、调候直查 | `原著提炼.md` + `sucha.md` + **`tiaohou.md`（120 格调候与七大正格救应）** |
| 紫微斗数（Zi Wei） | [`ziwei-doushu`](ziwei-doushu/) | [paipan.py](ziwei-doushu/scripts/paipan.py) — 命身宫、五行局、十四主星庙旺、空宫借星、辅星火铃、四化流派切换、大限飞星 | `原著提炼.md` + `paipan.md` + **`zuhe.md`（三赋格局与十二宫双星断诀）** |
| 《易经》（I Ching） | [`zhouyi`](zhouyi/) | [qigua.py](zhouyi/scripts/qigua.py) — 金钱/时间/数字/直查起卦、本互变错综卦、变占简法、大象与经文直查 | `原著提炼.md` + `64gua.md` + `shiyi.md` + **`shiyi_yuanzhu.md`（十翼核心原文与 64 卦大象）** |
| 六爻（Liu Yao） | [`liuyao`](liuyao/) | [paipan.py](liuyao/scripts/paipan.py) — 京房八宫世应、纳甲纳支、六亲六神、伏神、变爻本宫定六亲、化进退神与旬空月破 | `原著提炼.md` + `sucha.md` + **`duanfa_xiangjie.md`（《黄金策》与《增删卜易》分门断要）** |
| 奇门遁甲（Qi Men） | [`qimen`](qimen/) | [paipan.py](qimen/scripts/paipan.py) — 时家转盘（拆补法自动定局）、地天人神四盘、五不遇时/击刑/入墓/门迫与克应直查 | `原著提炼.md` + `sucha.md` + **`keying.md`（81 格十干克应与九星气应）** |
| 梅花易数（Mei Hua） | [`meihua`](meihua/) | [qigua.py](meihua/scripts/qigua.py) — 时间/数字/方位物象起卦、本互变卦、体用生克、四时旺衰评估与万物类象 | `原著提炼.md` + `sucha.md` |
| 堪舆/风水（Feng Shui） | [`kanyu`](kanyu/) | [paipan.py](kanyu/scripts/paipan.py) — 八宅九宫 + 个人命卦配对、玄空九运二十四山顺逆飞星与格局诊断、形煞化解 | `原著提炼.md` + `sucha.md` + **`xuankong_bazhai.md`（替星诀、双星断意与游年全诀）** |

### 谋略与现代类（4 个思维框架技能）

| 技能 | 目录 | 核心内容 |
|---|---|---|
| 孙子兵法（Sun Tzu） | [`sunzi-bingfa`](sunzi-bingfa/) | 四库本十三篇框架、五事七计对比矩阵、伐谋伐交层级、地形九地与慎战止损线 |
| 鬼谷子（Guiguzi） | [`guiguzi`](guiguzi/) | 四库本上中十二篇（标明转丸、胠箧已佚）+ 下卷《本经阴符七篇》《持枢》《中经》，揣摩量权与谈判骨架 |
| 厚黑学（Houhei） | [`houhei`](houhei/) | 李宗吾《厚黑学》全文脉络与现代组织病理对照（锯箭法、补锅法、六字真言）、防坑自保清单 |
| 心理学（Psychology） | [`xinlixue`](xinlixue/) | 卡尼曼/西奥迪尼/迈尔斯框架：认知偏差自查、决策前五问、习惯回路、社会影响防御与情绪调节 |

---

## 安装与更新

### 方式一：`npx skills` 一行安装（推荐通用方式）

```bash
# 安装全部 11 个技能
npx skills add hiliuqian-del/xuewen-skills

# 仅安装指定技能（示例：八字 + 易经）
npx skills add hiliuqian-del/xuewen-skills --skill bazi --skill zhouyi
```

### 方式二：仓库自带安装脚本

仓库提供 `install.ps1` 和 `install.sh`，默认支持 **Claude Code（`~/.claude/skills`）、DSH（`~/.dsh/skills`）、Antigravity（`~/.gemini/config/skills`）**；接入 **Codex、Cursor、OpenClaw** 等其他 Agent 时，用 `-CustomDir` / `--dir` 指定对应技能目录即可。

**Windows PowerShell**
```powershell
git clone https://github.com/hiliuqian-del/xuewen-skills.git
cd xuewen-skills

# 安装全部 11 个技能到 Claude Code + DSH + Antigravity
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target all

# 仅安装指定技能到 Antigravity
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target antigravity -Skills zhouyi,bazi

# 安装到自定义目录（如 Codex / Cursor / OpenClaw 的 skills 目录）
powershell -ExecutionPolicy Bypass -File .\install.ps1 -CustomDir "C:\path\to\agent\skills"
```

**macOS / Linux (Bash)**
```bash
git clone https://github.com/hiliuqian-del/xuewen-skills.git
cd xuewen-skills

# 安装全部技能到三端默认目录
./install.sh --target all

# 仅安装指定技能到 Claude Code
./install.sh --target claude --skills bazi,ziwei-doushu

# 安装到自定义目录
./install.sh --dir /path/to/agent/skills
```

---

## 快速开始

装好后直接用自然语言提问，Agent 会自动命中对应 `SKILL.md` 并优先调用 `scripts/` 精算排盘：

- 「用紫微斗数排盘：农历乙巳年四月十一丑时，女」
- 「用八字看我 1990-09-09 上午的五行喜忌」
- 「梅花易数起一卦，问这个项目要不要接」
- 「六爻摇卦：三枚硬币掷六次，结果从下到上 7 8 9 6 7 8」
- 「奇门遁甲起局，看今天下午谈合作选哪个方向」
- 「看一下这个户型，坐北朝南、1990 年男，风水上有什么要注意的」
- 「用孙子兵法的五事七计分析一下我们和对手的差距」
- 「用鬼谷子的揣摩框架准备一场加薪谈判」
- 「我最近总是拖延，从心理学角度分析一下原因」

---

## 质检与测试

纯 Python 3.10+ 标准库运行，GitHub Actions 在 `ubuntu-latest` / `windows-latest` × Python `3.10` / `3.12` 矩阵上自动验证：

```bash
python scripts/validate_skills.py
python -m unittest discover -s tests -v
```

校验与测试覆盖：
- `scripts/validate_skills.py`：11 个 `SKILL.md` frontmatter 规范（单行 `description`、`name == 目录名`）、无断链、无未索引文档、7 个脚本 `py_compile` 通过且含 Windows UTF-8 输出保护。
- `tests/test_scripts.py`（16 组用例）：已知命盘/卦局回归、早晚子时三口径、节气交接边界预警、**《穷通宝鉴》120 格全覆盖**、**《十干克应》81 格与九星气应全覆盖**、**《周易》64 卦大象与经文全覆盖**、八宫 64 卦归属、八宅对称性与玄空格局等。

---

## 定位与口径

- **传统文化 / 知识框架参考与决策辅助**，不作命运断言，不替代医疗、法律、投资、心理咨询或建筑结构/消防规范。
- **原典来源**：主要依据维基文库公有领域古籍逐篇提炼核实；其中 `kanyu/references/xuankong_bazhai.md` 已在文首明确标注公版收录边界（《沈氏玄空学》《八宅明镜》暂无整本公版收录，按公开传承口诀汇总）。
- **五术类**：不断言生死灾祸、不用于赌博投机；排盘先核历法口径（阳/农历、闰月、早晚子时、真太阳时），流派差异须声明；执行盲推隔离，禁止反套已知背景记忆。
- **谋略类**：古典文本解读与正当博弈分析，不教唆欺诈、设局、操控或害人。
- **心理学**：不做临床诊断与治疗；流行心理学说法标注信效度争议。

---

## 目录结构

```text
xuewen-skills/
├── README.md
├── LICENSE
├── install.ps1 / install.sh
├── scripts/validate_skills.py
├── tests/test_scripts.py
├── .github/workflows/ci.yml
├── bazi/          # 八字（paipan.py + sucha.md + tiaohou.md + 原著提炼.md）
├── ziwei-doushu/  # 紫微斗数（paipan.py + paipan.md + zuhe.md + 原著提炼.md）
├── zhouyi/        # 易经（qigua.py + 64gua.md + shiyi.md + shiyi_yuanzhu.md + 原著提炼.md）
├── liuyao/        # 六爻（paipan.py + sucha.md + duanfa_xiangjie.md + 原著提炼.md）
├── qimen/         # 奇门遁甲（paipan.py + sucha.md + keying.md + 原著提炼.md）
├── meihua/        # 梅花易数（qigua.py + sucha.md + 原著提炼.md）
├── kanyu/         # 堪舆风水（paipan.py + sucha.md + xuankong_bazhai.md + 原著提炼.md）
├── houhei/        # 厚黑学（sucha.md + 原著提炼.md）
├── guiguzi/       # 鬼谷子（sucha.md + 原著提炼.md）
├── sunzi-bingfa/  # 孙子兵法（sucha.md + 原著提炼.md）
└── xinlixue/      # 心理学（sucha.md + 原著提炼.md）
```

## 许可证

[MIT](LICENSE)
