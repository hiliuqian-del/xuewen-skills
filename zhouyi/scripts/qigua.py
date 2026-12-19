#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《周易》起卦与六十四卦查表计算脚本（纯标准库）。

支持：
1. 金钱卦：--method coin --coins 7,8,9,6,7,8（初爻到上爻）
2. 梅花时间起卦：--method time --year-branch 午 --month 11 --day 10 --hour-branch 申
3. 数字卦：--method number --nums 5 8 [--hour-branch 申]
4. 已有卦象直查：--method lookup --upper 坎 --lower 震 [--moving 1,4] 或 --hexagram 屯

输出：本卦（序/名/上下卦/卦象/卦辞要点）、动爻、变卦、互卦、错卦、综卦、变占简法及体用参考。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")

# 先天八卦数 1..8 -> (卦名, 符号, 五行, 自下而上三爻tuple)
XIANTIAN = {
    1: ("乾", "☰", "金", (1, 1, 1)),
    2: ("兑", "☱", "金", (1, 1, 0)),
    3: ("离", "☲", "火", (1, 0, 1)),
    4: ("震", "☳", "木", (1, 0, 0)),
    5: ("巽", "☴", "木", (0, 1, 1)),
    6: ("坎", "☵", "水", (0, 1, 0)),
    7: ("艮", "☶", "土", (0, 0, 1)),
    8: ("坤", "☷", "土", (0, 0, 0)),
}
NAME_TO_TRIGRAM = {v[0]: v for v in XIANTIAN.values()}
BITS_TO_TRIGRAM = {v[3]: v for v in XIANTIAN.values()}

# 周易 64 卦：(序, 卦名, 上卦, 下卦, 卦辞要点)
HEXAGRAMS_64 = [
    (1, "乾", "乾", "乾", "元亨利贞，自强不息，刚健进取"),
    (2, "坤", "坤", "坤", "元亨利牝马之贞，厚德载物，顺势承接"),
    (3, "屯", "坎", "震", "元亨利贞，勿用有攸往，利建侯；初生艰难，宜立根基"),
    (4, "蒙", "艮", "坎", "亨，匪我求童蒙；启蒙求教，忌急进"),
    (5, "需", "坎", "乾", "有孚，光亨贞吉，利涉大川；等待时机"),
    (6, "讼", "乾", "坎", "有孚窒惕，中吉终凶；争讼宜止"),
    (7, "师", "坤", "坎", "贞丈人吉无咎；统众用兵，纪律为先"),
    (8, "比", "坎", "坤", "吉，原筮元永贞；亲比团结"),
    (9, "小畜", "巽", "乾", "亨，密云不雨；小有积蓄，蓄势待发"),
    (10, "履", "乾", "兑", "履虎尾不咥人，亨；谨慎行事"),
    (11, "泰", "坤", "乾", "小往大来，吉亨；上下交泰，通达"),
    (12, "否", "乾", "坤", "否之匪人，不利君子贞；闭塞，宜守"),
    (13, "同人", "乾", "离", "同人于野，亨，利涉大川；同心协力"),
    (14, "大有", "离", "乾", "元亨；丰盛富有，持盈保泰"),
    (15, "谦", "坤", "艮", "亨，君子有终；谦逊受益"),
    (16, "豫", "震", "坤", "利建侯行师；顺势而动，防逸乐"),
    (17, "随", "兑", "震", "元亨利贞无咎；随顺时势"),
    (18, "蛊", "艮", "巽", "元亨利涉大川，先甲三日后甲三日；整治积弊"),
    (19, "临", "坤", "兑", "元亨利贞，至于八月有凶；居高临下，盛极防衰"),
    (20, "观", "巽", "坤", "盥而不荐，有孚颙若；观察示范"),
    (21, "噬嗑", "离", "震", "亨，利用狱；明罚敕法，去障"),
    (22, "贲", "艮", "离", "亨，小利有攸往；文饰适度"),
    (23, "剥", "艮", "坤", "不利有攸往；剥落衰退，宜守"),
    (24, "复", "坤", "震", "亨，出入无疾，七日来复；一阳来复，转机"),
    (25, "无妄", "乾", "震", "元亨利贞，其匪正有眚；守正勿妄"),
    (26, "大畜", "艮", "乾", "利贞，不家食吉，利涉大川；大积蓄，养贤"),
    (27, "颐", "艮", "震", "贞吉，观颐自求口实；养生慎言"),
    (28, "大过", "兑", "巽", "栋桡，利有攸往，亨；非常之时非常之举"),
    (29, "坎", "坎", "坎", "习坎有孚，维心亨，行有尚；重险，守信脱困"),
    (30, "离", "离", "离", "利贞亨，畜牝牛吉；依附光明，柔顺"),
    (31, "咸", "兑", "艮", "亨利贞，取女吉；感应相通"),
    (32, "恒", "震", "巽", "亨无咎利贞，利有攸往；恒久守常"),
    (33, "遁", "乾", "艮", "亨，小利贞；退避保身"),
    (34, "大壮", "震", "乾", "利贞；强盛勿骄，守正用壮"),
    (35, "晋", "离", "坤", "康侯用锡马蕃庶，昼日三接；晋升光明"),
    (36, "明夷", "坤", "离", "利艰贞；光明受伤，韬光养晦"),
    (37, "家人", "巽", "离", "利女贞；治家有序"),
    (38, "睽", "离", "兑", "小事吉；乖异中求同"),
    (39, "蹇", "坎", "艮", "利西南不利东北，利见大人贞吉；险阻难行，求助"),
    (40, "解", "震", "坎", "利西南，无所往其来复吉；解除困厄"),
    (41, "损", "艮", "兑", "有孚元吉无咎可贞，利有攸往；损下益上，节制"),
    (42, "益", "巽", "震", "利有攸往，利涉大川；增益进取"),
    (43, "夬", "兑", "乾", "扬于王庭，孚号有厉；决断去小人，防反噬"),
    (44, "姤", "乾", "巽", "女壮，勿用取女；不期而遇，防阴长"),
    (45, "萃", "兑", "坤", "亨，王假有庙，利见大人；聚集荟萃"),
    (46, "升", "坤", "巽", "元亨，用见大人勿恤，南征吉；上升进取"),
    (47, "困", "兑", "坎", "亨贞大人吉无咎，有言不信；困境守志"),
    (48, "井", "坎", "巽", "改邑不改井，无丧无得；井养不穷，守常惠人"),
    (49, "革", "兑", "离", "己日乃孚，元亨利贞悔亡；变革去故"),
    (50, "鼎", "离", "巽", "元吉亨；鼎新革故，养贤"),
    (51, "震", "震", "震", "亨，震来虩虩笑言哑哑；震动警醒，临危不乱"),
    (52, "艮", "艮", "艮", "艮其背不获其身，无咎；止于当止"),
    (53, "渐", "巽", "艮", "女归吉利贞；渐进有序"),
    (54, "归妹", "震", "兑", "征凶无攸利；婚嫁失序，防急进"),
    (55, "丰", "震", "离", "亨王假之，勿忧宜日中；丰盛盛大，防盛极"),
    (56, "旅", "离", "艮", "小亨旅贞吉；旅途在外，柔顺自守"),
    (57, "巽", "巽", "巽", "小亨利有攸往，利见大人；谦逊渗透"),
    (58, "兑", "兑", "兑", "亨利贞；喜悦和乐，防谄媚"),
    (59, "涣", "巽", "坎", "亨王假有庙，利涉大川利贞；涣散聚合，化险"),
    (60, "节", "坎", "兑", "亨，苦节不可贞；节制有度"),
    (61, "中孚", "巽", "兑", "豚鱼吉利涉大川利贞；诚信感物"),
    (62, "小过", "震", "艮", "亨利贞，可小事不可大事；小有过越，宜下不宜上"),
    (63, "既济", "坎", "离", "亨小利贞，初吉终乱；事已成，防终乱"),
    (64, "未济", "离", "坎", "亨，小狐汔济濡其尾，无攸利；事未成，慎终如始"),
]

BY_PAIR = {(u, l): (num, name, desc) for num, name, u, l, desc in HEXAGRAMS_64}
BY_NAME = {name: (num, name, u, l, desc) for num, name, u, l, desc in HEXAGRAMS_64}

WX_GEN = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WX_CTRL = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

REF_DIR = pathlib.Path(__file__).resolve().parent.parent / "references"
DAXIANG_MD_PATH = REF_DIR / "shiyi_yuanzhu.md"
YUANZHU_MD_PATH = REF_DIR / "原著提炼.md"
_DAXIANG_CACHE: dict[int, dict] | None = None
_YUANZHU_CACHE: dict[int, dict] | None = None


def load_daxiang_table(md_path: pathlib.Path = DAXIANG_MD_PATH) -> dict[int, dict]:
    """从 references/shiyi_yuanzhu.md 读取 64 卦《大象传》全文（按卦序 1..64）。"""
    global _DAXIANG_CACHE
    if md_path == DAXIANG_MD_PATH and _DAXIANG_CACHE is not None:
        return _DAXIANG_CACHE
    if not md_path.exists():
        return {}
    md = md_path.read_text(encoding="utf-8")
    table: dict[int, dict] = {}
    for idx_s, name, orig, cue in re.findall(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", md, re.M):
        table[int(idx_s)] = {
            "source": "《周易·大象传》·references/shiyi_yuanzhu.md",
            "name": name.strip(),
            "text": orig.strip(),
            "anchor": cue.strip(),
        }
    if md_path == DAXIANG_MD_PATH:
        _DAXIANG_CACHE = table
    return table


def load_yuanzhu_table(md_path: pathlib.Path = YUANZHU_MD_PATH) -> dict[int, dict]:
    """从 references/原著提炼.md 读取 64 卦经文进程与关键爻短引（按卦序 1..64）。"""
    global _YUANZHU_CACHE
    if md_path == YUANZHU_MD_PATH and _YUANZHU_CACHE is not None:
        return _YUANZHU_CACHE
    if not md_path.exists():
        return {}
    md = md_path.read_text(encoding="utf-8")
    table: dict[int, dict] = {}
    pattern = re.compile(
        r"^### (\d+)\.\s*([^\n]+)\n- 进程：([^\n]+)\n- 关键爻：([^\n]+)\n- 应用：([^\n]+)",
        re.M,
    )
    for idx_s, name, progress, key_yao, app in pattern.findall(md):
        table[int(idx_s)] = {
            "source": "《周易正义》经文·references/原著提炼.md",
            "name": name.strip(),
            "progress": progress.strip(),
            "key_yao": key_yao.strip(),
            "application": app.strip(),
        }
    if md_path == YUANZHU_MD_PATH:
        _YUANZHU_CACHE = table
    return table


def _attach_classics(hex_info: dict, daxiang_tbl: dict[int, dict], yuanzhu_tbl: dict[int, dict]) -> dict:
    idx = hex_info["index"]
    out = dict(hex_info)
    if idx in daxiang_tbl:
        out["daxiang"] = daxiang_tbl[idx]
    if idx in yuanzhu_tbl:
        out["yuanzhu"] = yuanzhu_tbl[idx]
    return out


def hex_from_bits(bits: list[int]) -> dict:
    """bits 为初爻到上爻的 6 个 0/1。"""
    lower = BITS_TO_TRIGRAM[tuple(bits[:3])]
    upper = BITS_TO_TRIGRAM[tuple(bits[3:])]
    num, name, desc = BY_PAIR[(upper[0], lower[0])]
    return {
        "index": num,
        "name": name,
        "upper": {"name": upper[0], "symbol": upper[1], "wuxing": upper[2]},
        "lower": {"name": lower[0], "symbol": lower[1], "wuxing": lower[2]},
        "bits": bits,
        "summary": desc,
    }


def tiyong_relation(ti_wx: str, yong_wx: str) -> str:
    if ti_wx == yong_wx:
        return "比和（吉顺）"
    if WX_GEN[yong_wx] == ti_wx:
        return "用生体（吉，得助）"
    if WX_CTRL[ti_wx] == yong_wx:
        return "体克用（小吉，费力得成）"
    if WX_GEN[ti_wx] == yong_wx:
        return "体生用（耗泄，多付出）"
    return "用克体（凶，受制阻力大）"


def bian_zhan_rule(moving: list[int], hex_name: str) -> str:
    n = len(moving)
    if n == 0:
        return "无动爻：看本卦卦辞。"
    if n == 1:
        return f"一爻动（第{moving[0]}爻）：以本卦第{moving[0]}爻爻辞为主，参看变卦趋势。"
    if n == 2:
        return f"两爻动（第{moving[0]}、{moving[1]}爻）：看两动爻爻辞，以上爻（第{moving[1]}爻）为主。"
    if n == 3:
        return "三爻动：看本卦与变卦卦辞，本卦为体、变卦为用。"
    if n in (4, 5):
        still = [i for i in range(1, 7) if i not in moving]
        return f"{n}爻动：看变卦中不动之爻（第{'、'.join(map(str, still))}爻，多以下爻为主）。"
    if hex_name == "乾":
        return "六爻全动（乾卦）：用「用九」辞，参看坤卦。"
    if hex_name == "坤":
        return "六爻全动（坤卦）：用「用六」辞，参看乾卦。"
    return "六爻全动：看变卦卦辞。"


def analyze(bits: list[int], moving: list[int], source_desc: str) -> dict:
    daxiang_tbl = load_daxiang_table()
    yuanzhu_tbl = load_yuanzhu_table()
    ben = _attach_classics(hex_from_bits(bits), daxiang_tbl, yuanzhu_tbl)
    changed_bits = [1 - b if (i + 1) in moving else b for i, b in enumerate(bits)]
    bian = _attach_classics(hex_from_bits(changed_bits), daxiang_tbl, yuanzhu_tbl) if moving else None
    hu_bits = [bits[1], bits[2], bits[3], bits[2], bits[3], bits[4]]
    hu = hex_from_bits(hu_bits)
    cuo = hex_from_bits([1 - b for b in bits])
    zong = hex_from_bits(list(reversed(bits)))

    tiyong = None
    if len(moving) == 1:
        m = moving[0]
        if m <= 3:
            ti, yong = ben["upper"], ben["lower"]
            ti_pos, yong_pos = "上卦", "下卦"
        else:
            ti, yong = ben["lower"], ben["upper"]
            ti_pos, yong_pos = "下卦", "上卦"
        tiyong = {
            "ti": f"{ti_pos}{ti['name']}（{ti['wuxing']}）",
            "yong": f"{yong_pos}{yong['name']}（{yong['wuxing']}）",
            "relation": tiyong_relation(ti["wuxing"], yong["wuxing"]),
        }

    return {
        "source": source_desc,
        "ben_gua": ben,
        "moving_yaos": moving,
        "bian_gua": bian,
        "hu_gua": hu,
        "cuo_gua": cuo,
        "zong_gua": zong,
        "bian_zhan_rule": bian_zhan_rule(moving, ben["name"]),
        "tiyong": tiyong,
    }


def format_report(data: dict) -> str:
    b = data["ben_gua"]
    yao_marks = ["▅▅▅▅▅" if v == 1 else "▅▅　▅▅" for v in b["bits"]]
    lines = [
        f"起卦方式：{data['source']}",
        f"本卦：第{b['index']}卦【{b['name']}】（{b['upper']['symbol']}{b['upper']['name']}上 / {b['lower']['symbol']}{b['lower']['name']}下）",
        f"卦辞要点：{b['summary']}",
        f"动爻：{'、'.join(f'第{m}爻' for m in data['moving_yaos']) if data['moving_yaos'] else '无动爻'}",
        f"变占法则：{data['bian_zhan_rule']}",
        "",
        "六爻卦画（上→初）：",
    ]
    for idx in range(5, -1, -1):
        mark = " ○" if (idx + 1) in data["moving_yaos"] and b["bits"][idx] == 1 else (" ×" if (idx + 1) in data["moving_yaos"] else "")
        lines.append(f"  {idx + 1}爻  {yao_marks[idx]}{mark}")
    lines.append("")
    if data["bian_gua"]:
        bg = data["bian_gua"]
        lines.append(f"变卦：第{bg['index']}卦【{bg['name']}】（{bg['upper']['name']}上/{bg['lower']['name']}下）—— {bg['summary']}")
    hg = data["hu_gua"]
    lines.append(f"互卦：第{hg['index']}卦【{hg['name']}】（{hg['upper']['name']}上/{hg['lower']['name']}下）")
    lines.append(f"错卦（旁通）：【{data['cuo_gua']['name']}】 ｜ 综卦（覆卦）：【{data['zong_gua']['name']}】")
    if data["tiyong"]:
        ty = data["tiyong"]
        lines.append(f"体用速判：体={ty['ti']}，用={ty['yong']} → {ty['relation']}")
    lines.extend(["", "原典直查（本卦/变卦唯一允许引用的库内原文）："])
    items = [("本卦", b)] + ([("变卦", data["bian_gua"])] if data["bian_gua"] else [])
    for label, g in items:
        dx = g.get("daxiang")
        yz = g.get("yuanzhu")
        if dx:
            lines.append(f"- {label}【{g['name']}】《大象》：{dx['text']}（行动锚点：{dx['anchor']}）")
        if yz:
            lines.append(f"  六爻进程：{yz['progress']}")
            lines.append(f"  关键爻：{yz['key_yao']}")
        if not dx and not yz:
            lines.append(f"- {label}【{g['name']}】：未找到库内原典条目，严禁凭记忆默写原文。")
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="《周易》起卦与卦象计算脚本")
    p.add_argument("--method", required=True, choices=["coin", "time", "number", "lookup"])
    p.add_argument("--coins", help="金钱卦初爻到上爻 6 个数，如 7,8,9,6,7,8")
    p.add_argument("--year-branch", choices=BRANCHES, help="农历年地支（time 法用）")
    p.add_argument("--month", type=int, help="农历月 1-12（time 法用）")
    p.add_argument("--day", type=int, help="农历日 1-30（time 法用）")
    p.add_argument("--hour-branch", choices=BRANCHES, help="时辰地支（time 法用，或 number 法加时辰）")
    p.add_argument("--nums", type=int, nargs="+", help="数字卦 2 个或 3 个正整数")
    p.add_argument("--upper", choices=list(NAME_TO_TRIGRAM), help="lookup 上卦")
    p.add_argument("--lower", choices=list(NAME_TO_TRIGRAM), help="lookup 下卦")
    p.add_argument("--hexagram", help="lookup 卦名，如 屯")
    p.add_argument("--moving", default="", help="lookup 动爻序号，如 1,4")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()

    if a.method == "coin":
        if not a.coins:
            raise SystemExit("coin 模式必须传 --coins，如 7,8,9,6,7,8")
        vals = [int(x.strip()) for x in a.coins.split(",")]
        if len(vals) != 6 or any(v not in (6, 7, 8, 9) for v in vals):
            raise SystemExit("--coins 须为 6 个 6/7/8/9 的数值（初爻到上爻）")
        bits = [1 if v in (7, 9) else 0 for v in vals]
        moving = [i + 1 for i, v in enumerate(vals) if v in (6, 9)]
        src = f"金钱卦 {vals}"
    elif a.method == "time":
        if not (a.year_branch and a.month and a.day and a.hour_branch):
            raise SystemExit("time 模式须传 --year-branch --month --day --hour-branch")
        yb = BRANCHES.index(a.year_branch) + 1
        hb = BRANCHES.index(a.hour_branch) + 1
        up_idx = (yb + a.month + a.day) % 8 or 8
        lo_idx = (yb + a.month + a.day + hb) % 8 or 8
        mv = (yb + a.month + a.day + hb) % 6 or 6
        bits = list(XIANTIAN[lo_idx][3]) + list(XIANTIAN[up_idx][3])
        moving = [mv]
        src = f"梅花时间卦（{a.year_branch}年 农历{a.month}月{a.day}日 {a.hour_branch}时）"
    elif a.method == "number":
        if not a.nums or len(a.nums) not in (2, 3):
            raise SystemExit("number 模式须传 2 个或 3 个整数，如 --nums 5 8")
        up_idx = a.nums[0] % 8 or 8
        lo_idx = a.nums[1] % 8 or 8
        if len(a.nums) == 3:
            mv = a.nums[2] % 6 or 6
        elif a.hour_branch:
            mv = (a.nums[0] + a.nums[1] + BRANCHES.index(a.hour_branch) + 1) % 6 or 6
        else:
            mv = (a.nums[0] + a.nums[1]) % 6 or 6
        bits = list(XIANTIAN[lo_idx][3]) + list(XIANTIAN[up_idx][3])
        moving = [mv]
        src = f"数字卦 {a.nums}" + (f"（加{a.hour_branch}时）" if a.hour_branch else "")
    else:
        if a.hexagram:
            if a.hexagram not in BY_NAME:
                raise SystemExit(f"未知卦名：{a.hexagram}")
            _, _, u_name, l_name, _ = BY_NAME[a.hexagram]
        elif a.upper and a.lower:
            u_name, l_name = a.upper, a.lower
        else:
            raise SystemExit("lookup 模式须传 --hexagram 或 --upper + --lower")
        bits = list(NAME_TO_TRIGRAM[l_name][3]) + list(NAME_TO_TRIGRAM[u_name][3])
        moving = sorted({int(x) for x in a.moving.split(",") if x.strip()})
        src = f"指定卦象（{u_name}上{l_name}下）"

    data = analyze(bits, moving, src)
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))


if __name__ == "__main__":
    main()
