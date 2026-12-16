# 学问技能包 · Xuewen Skills

给 AI Agent 用的知识与思维框架技能合集，基于 [Agent Skills](https://agentskills.io) 的 `SKILL.md` 格式，适用于 DeepSeek Harness、Claude Code、Antigravity 等支持技能加载的 Agent。

共 **11 个技能**，分三类：**五术**（命、相、卜）、**谋略**（兵家 / 纵横 / 厚黑）、**现代**（心理学）。每个技能目录包含 `SKILL.md`（框架、流程与规矩）、`references/` 速查表与 `references/原著提炼.md`（2026-12-16 增补：公版原书逐篇提炼，依据维基文库核实）。

> **原著提炼版说明**：五术 7 包均新增原典提炼；周易据《周易》经文六十四卦逐卦提炼（十翼未抓全，文件内已标注）；紫微据《紫微斗数全书》三卷本；堪舆含《葬书》《青囊经》全文（《沈氏玄空学》仅有公版序言层，已标注）；八字据《渊海子平》《三命通会》前九卷、《滴天髓》辑要、《穷通宝鉴》；六爻据《增删卜易》全文约 13 万字；奇门据《烟波钓叟歌》全歌；梅花据《梅花易数》卷一至卷三。谋略 3 包据四库本《鬼谷子》十二篇（含阴符七篇、持枢、中经，转丸胠箧已佚并标注）、《孙子兵法》十三篇、李宗吾《厚黑学》全文。心理学为卡尼曼 / 西奥迪尼 / 迈尔斯框架提炼，不抄现代著作原文。

## 技能一览

### 五术类

| 技能 | 目录 | 分支 | 内容 |
|---|---|---|---|
| 《易经》 | [`zhouyi`](zhouyi/) | 卜 | 金钱卦 / 梅花易数 / 数字卦起卦，六十四卦速查，变占简法，变卦与体用分析 |
| 紫微斗数 | [`ziwei-doushu`](ziwei-doushu/) | 命 | **排盘脚本**（命身宫、五行局、十四主星、辅星、四化、大限），十二宫解读，格局判断 |
| 八字 | [`bazi`](bazi/) | 命 | 四柱排盘、十神、旺衰格局、用神、大运流年 |
| 六爻 | [`liuyao`](liuyao/) | 卜 | 摇卦装卦、纳甲纳支、六亲六神、寻用神、旺衰冲合、应期推断 |
| 奇门遁甲 | [`qimen`](qimen/) | 卜 | 阴阳遁定局、九宫排盘、八门九星八神、用神取象、格局判断 |
| 梅花易数 | [`meihua`](meihua/) | 卜 | 时间 / 数字 / 方位起卦，体用生克、互卦变卦、卦气旺衰 |
| 堪舆（风水） | [`kanyu`](kanyu/) | 相 | 形势派（龙穴砂水向）、八宅、玄空飞星、阳宅布局与形煞化解 |

### 谋略类

| 技能 | 目录 | 内容 |
|---|---|---|
| 厚黑学 | [`houhei`](houhei/) | 李宗吾厚黑学框架：脸厚心黑、补锅法、锯箭法、求官六字真言、厚黑三层次 |
| 鬼谷子 | [`guiguzi`](guiguzi/) | 捭阖、反应、内揵、抵巇、飞箝、忤合、揣摩、权谋、决断等纵横术框架与谈判流程 |
| 孙子兵法 | [`sunzi-bingfa`](sunzi-bingfa/) | 十三篇框架、五事七计、知彼知己、奇正虚实，竞争与决策分析 |

### 现代类

| 技能 | 目录 | 内容 |
|---|---|---|
| 心理学 | [`xinlixue`](xinlixue/) | 认知偏差、行为 / 社会 / 发展 / 人格心理学、情绪与动机、心理健康常识 |

## 安装

复制需要的技能目录到 Agent 的技能目录即可：

```bash
git clone https://github.com/hiliuqian-del/xuewen-skills.git
cd xuewen-skills

# Claude Code
mkdir -p ~/.claude/skills && cp -r */ ~/.claude/skills/

# DeepSeek Harness（按本机技能目录调整）
mkdir -p ~/.dsh/skills && cp -r */ ~/.dsh/skills/

# Antigravity（全局技能目录只扫一层）
mkdir -p ~/.gemini/config/skills && cp -r */ ~/.gemini/config/skills/
```

按需只装单个技能：`cp -r zhouyi ~/.claude/skills/`。

Windows PowerShell：

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Get-ChildItem -Directory | ForEach-Object {
  Copy-Item -Recurse $_.FullName "$env:USERPROFILE\.claude\skills\"
}
```

## 快速开始

装好后直接用自然语言提问，Agent 会自动命中对应技能：

- 「用紫微斗数排盘：农历乙巳年四月十一丑时，女」
- 「用八字看我 1990-09-09 上午的五行喜忌」
- 「梅花易数起一卦，问这个项目要不要接」
- 「六爻摇卦：三枚硬币掷六次，结果从下到上 7 8 9 6 7 8」
- 「奇门遁甲起局，看今天下午谈合作选哪个方向」
- 「看一下这个户型，阳台朝南、大门朝东，风水上有什么要注意的」
- 「用孙子兵法的五事七计分析一下我们和对手的差距」
- 「用鬼谷子的揣摩框架准备一场加薪谈判」
- 「我最近总是拖延，从心理学角度分析一下原因」

## 紫微排盘脚本

`ziwei-doushu/scripts/paipan.py` 为纯标准库 Python 脚本，输出命身宫、五行局、十四主星、常用辅星、生年四化与大限：

```bash
python3 ziwei-doushu/scripts/paipan.py \
  --year-stem 乙 --year-branch 巳 --month 4 --day 11 \
  --hour-branch 丑 --gender 女
```

> 输入为农历年月日时；闰月、晚子时换日口径先定再传 `month`。火铃等流派口径不一的星曜未收入脚本，解读时按需补注。其余 10 个技能为纯规则文本，排盘由 Agent 按 SKILL 流程逐步列出供核对。

## 定位与口径

- **定位为传统文化 / 知识框架参考与决策辅助**，不提供命运断言，不替代医疗、法律、投资、心理咨询等专业意见。
- 五术类：不断言生死疾病、不用于赌博投机、健康问题建议就医、结构改动以建筑规范为准；排盘先核对历法口径（阳历 / 农历、闰月、早子 / 晚子时、真太阳时），流派差异须声明，同一盘不因追问改口径。
- 谋略类：古典文本解读与博弈分析，明确不教唆欺诈、操控、害人；只给策略选项与代价。
- 心理学：不做临床诊断与治疗；流行心理学说法标注证据强度与争议。
- 奇门、六爻等手排技能要求「逐步列盘、供核对」，不跳步直接给结论。

## 目录结构

```text
xuewen-skills/
├── README.md
├── LICENSE
├── zhouyi/            # 易经
│   ├── SKILL.md
│   └── references/{64gua.md, 原著提炼.md}
├── ziwei-doushu/      # 紫微斗数
│   ├── SKILL.md
│   ├── references/{paipan.md, 原著提炼.md}
│   └── scripts/paipan.py
├── bazi/              # 八字
├── liuyao/            # 六爻
├── qimen/             # 奇门遁甲
├── meihua/            # 梅花易数
├── kanyu/             # 堪舆
├── houhei/            # 厚黑学
├── guiguzi/           # 鬼谷子
├── sunzi-bingfa/      # 孙子兵法
└── xinlixue/          # 心理学
```

## 贡献

欢迎补充流派注记、修正排盘规则或提交脚本。请保持：

1. `SKILL.md` frontmatter 的 `name` 与目录名一致，`description` 写清触发场景；
2. 涉及流派分歧时注明口径，不把一家之说写成定论；
3. 新增排盘脚本用公开算例验算，并在 `SKILL.md` 写明用法；
4. 保持各技能的免责边界与「不教唆伤害」规矩。

## 制作说明

原始合集与 2026-12-16 增补的原著提炼内容由 Muse 按 Nelson 指示制作，本仓库在其基础上整理开源。

## 许可证

[MIT](LICENSE)
