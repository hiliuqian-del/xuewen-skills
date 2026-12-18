# 学问技能包 · Xuewen Skills

给 AI Agent 用的知识与思维框架技能合集，基于 [Agent Skills](https://agentskills.io) 的 `SKILL.md` 格式，适用于 Claude Code、DeepSeek Harness (DSH)、Antigravity 等支持技能加载的 Agent。

共 **11 个技能**，分三类：**五术**（命、相、卜）、**谋略**（兵家 / 纵横 / 厚黑）、**现代**（心理学）。每个技能均包含：
- `SKILL.md`：触发边界、脚本/资料索引（渐进式披露）、标准化流程与输出模板；
- `references/`：结构化速查表 + `原著提炼.md`（公版古籍逐篇核实提炼，现代心理学提炼框架）；
- `scripts/`：7 个计算型技能（紫微、八字、周易、六爻、梅花、奇门、堪舆）均配备**纯 Python 标准库独立排盘脚本**，消除大模型历法与模运算幻觉。

> **原著提炼说明**：《周易》含经文逐卦提炼（`原著提炼.md`）与十翼义理方法论（`shiyi.md`）；紫微据《紫微斗数全书》三卷本并补齐十四主星庙旺利陷表；堪舆含《葬书》《青囊经》全文及《沈氏玄空学》序言层与二十四山飞星规则；八字据《渊海子平》《三命通会》前九卷、《滴天髓》《穷通宝鉴》；六爻据《增删卜易》全文；奇门据《烟波钓叟歌》全歌；梅花据《梅花易数》卷一至卷三；鬼谷子据四库本上中十二篇（转丸、胠箧已佚标注）及下卷《本经阴符七篇》《持枢》《中经》；孙子兵法据四库本十三篇；厚黑学据李宗吾《厚黑学》全文；心理学为卡尼曼 / 西奥迪尼 / 迈尔斯框架提炼。

## 技能一览

### 五术类（均配纯标准库排盘/起卦脚本）

| 技能 | 目录 | 脚本能力 | 核心内容 |
|---|---|---|---|
| 《易经》 | [`zhouyi`](zhouyi/) | [qigua.py](zhouyi/scripts/qigua.py) | 金钱/时间/数字/直查起卦，本互变错综卦，变占简法，64 卦经文 + 十翼框架 |
| 紫微斗数 | [`ziwei-doushu`](ziwei-doushu/) | [paipan.py](ziwei-doushu/scripts/paipan.py) | 命身宫、五行局、十四主星及庙旺、空宫借星、辅星火铃、四化流派切换、大限飞星 |
| 八字 | [`bazi`](bazi/) | [paipan.py](bazi/scripts/paipan.py) | 公历转四柱（Meeus 节气精算）、真太阳时、三种晚子时口径、十神藏干、纳音空亡、起运大运 |
| 六爻 | [`liuyao`](liuyao/SKILL.md) | [paipan.py](liuyao/scripts/paipan.py) | 京房八宫世应、纳甲纳支、六亲六神、伏神、变爻本宫定六亲、化进退神与旬空月破 |
| 奇门遁甲 | [`qimen`](qimen/) | [paipan.py](qimen/scripts/paipan.py) | 时家转盘（拆补法自动定局）、地天人神四盘、寄宫与五不遇时/击刑/入墓/门迫/四凶二吉标注 |
| 梅花易数 | [`meihua`](meihua/) | [qigua.py](meihua/scripts/qigua.py) | 时间/数字/方位物象起卦、本互变卦、体用生克、四时旺衰评估与万物类象 |
| 堪舆（风水） | [`kanyu`](kanyu/) | [paipan.py](kanyu/scripts/paipan.py) | 八宅九宫 + 个人命卦配对、玄空九运二十四山顺逆飞星与格局诊断、形煞化解 |

### 谋略与现代类

| 技能 | 目录 | 核心内容 |
|---|---|---|
| 厚黑学 | [`houhei`](houhei/) | 李宗吾原著讽刺与现代组织病理对照（锯箭法、补锅法、六字真言）、防坑自保清单 |
| 鬼谷子 | [`guiguzi`](guiguzi/) | 十二篇 + 阴符七篇/持枢/中经，揣摩量权、捭阖反应、谈判话术骨架与跨技能联动 |
| 孙子兵法 | [`sunzi-bingfa`](sunzi-bingfa/) | 十三篇框架、五事七计对比矩阵、伐谋伐交层级、地形九地与慎战止损线 |
| 心理学 | [`xinlixue`](xinlixue/) | 认知偏差自查、决策前五问、习惯回路、西奥迪尼七原则防御、情绪调节与科学边界 |

## 安装与更新

仓库提供跨平台安装脚本，支持按目标工具一键安装或更新全部/指定技能（所有技能彼此独立，支持单装）：

### Windows PowerShell
```powershell
git clone https://github.com/hiliuqian-del/xuewen-skills.git
cd xuewen-skills

# 安装全部 11 个技能到 Claude Code + DSH + Antigravity
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target all

# 仅安装指定技能到 Antigravity
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target antigravity -Skills zhouyi,bazi
```

### macOS / Linux (Bash)
```bash
git clone https://github.com/hiliuqian-del/xuewen-skills.git
cd xuewen-skills

# 安装全部技能到三端默认目录
./install.sh --target all

# 仅安装指定技能到 Claude Code
./install.sh --target claude --skills bazi,ziwei-doushu
```

## 快速开始

装好后直接用自然语言提问，Agent 会自动命中对应技能并优先调用 `scripts/` 精确排盘：

- 「用紫微斗数排盘：农历乙巳年四月十一丑时，女」
- 「用八字看我 1990-09-09 上午的五行喜忌」
- 「梅花易数起一卦，问这个项目要不要接」
- 「六爻摇卦：三枚硬币掷六次，结果从下到上 7 8 9 6 7 8」
- 「奇门遁甲起局，看今天下午谈合作选哪个方向」
- 「看一下这个户型，坐北朝南、1990 年男，风水上有什么要注意的」
- 「用孙子兵法的五事七计分析一下我们和对手的差距」
- 「用鬼谷子的揣摩框架准备一场加薪谈判」
- 「我最近总是拖延，从心理学角度分析一下原因」

所有排盘脚本均支持 `--json` 输出，便于二次集成：

```bash
python bazi/scripts/paipan.py --datetime "1990-09-09 10:00" --gender 男 --json
python qimen/scripts/paipan.py --datetime "2026-12-18 15:50" --json
python ziwei-doushu/scripts/paipan.py --year-stem 乙 --year-branch 巳 --month 4 --day 11 --hour-branch 丑 --gender 女 --json
```

## 质检与测试

仓库内置结构校验脚本与全脚本单元测试（纯 Python 3.10+ 标准库，CI 自动运行）：

```bash
python scripts/validate_skills.py
python -m unittest discover -s tests -v
```

## 定位与口径

- **定位为传统文化 / 知识框架参考与决策辅助**，不提供命运断言，不替代医疗、法律、投资、心理咨询或建筑结构规范等专业意见。
- 五术类：不断言生死疾病、不用于赌博投机；排盘先核对历法口径（阳历 / 农历、闰月、早晚子时、真太阳时），流派差异须声明，同一盘不因追问改口径。
- 谋略类：古典文本解读与正当博弈分析，明确不教唆欺诈、设局、操控或害人。
- 心理学：不做临床诊断与治疗；流行心理学说法标注信效度争议。

## 目录结构

```text
xuewen-skills/
├── README.md
├── LICENSE
├── install.ps1 / install.sh
├── scripts/validate_skills.py
├── tests/test_scripts.py
├── .github/workflows/ci.yml
├── bazi/          # 八字（含 scripts/paipan.py）
├── ziwei-doushu/  # 紫微斗数（含 scripts/paipan.py）
├── zhouyi/        # 易经（含 scripts/qigua.py + references/shiyi.md）
├── liuyao/        # 六爻（含 scripts/paipan.py）
├── qimen/         # 奇门遁甲（含 scripts/paipan.py）
├── meihua/        # 梅花易数（含 scripts/qigua.py）
├── kanyu/         # 堪舆（含 scripts/paipan.py）
├── houhei/        # 厚黑学
├── guiguzi/       # 鬼谷子
├── sunzi-bingfa/  # 孙子兵法
└── xinlixue/      # 心理学
```

## 许可证

[MIT](LICENSE)
