#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""梅花易数起卦与体用断卦辅助脚本（纯标准库）。

支持：
1. 时间起卦：--method time --year-branch 午 --month 11 --day 10 --hour-branch 申
2. 数字起卦：--method number --nums 5 8 [--hour-branch 申]
3. 方位/物象起卦：--method object --upper 离 --lower 震 --hour-branch 午

输出：本卦、互卦、变卦、体卦/用卦判定、体互变全盘生克关系、四时旺衰评估与万物类象参考。
"""
from __future__ import annotations

import argparse
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")

XIANTIAN = {
    1: ("乾", "☰", "金", "西北", (1, 1, 1), "天、父、君、首、马、金玉、圆物"),
    2: ("兑", "☱", "金", "西", (1, 1, 0), "泽、少女、口舌、羊、毁折之物"),
    3: ("离", "☲", "火", "南", (1, 0, 1), "火、中女、目、文书、龟蟹、干物"),
    4: ("震", "☳", "木", "东", (1, 0, 0), "雷、长男、足、龙、竹木、发声之物"),
    5: ("巽", "☴", "木", "东南", (0, 1, 1), "风、长女、股、鸡、绳直之物"),
    6: ("坎", "☵", "水", "北", (0, 1, 0), "水、中男、耳、豕、酒、隐伏之物"),
    7: ("艮", "☶", "土", "东北", (0, 0, 1), "山、少男、手、狗、石、止物"),
    8: ("坤", "☷", "土", "西南", (0, 0, 0), "地、母、腹、牛、布帛、方物"),
}
NAME_TO_INFO = {v[0]: (k, *v) for k, v in XIANTIAN.items()}
BITS_TO_INFO = {v[4]: (k, *v) for k, v in XIANTIAN.items()}

WX_GEN = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WX_CTRL = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

PAIR_NAME = {
    ("乾", "乾"): "乾", ("坤", "坤"): "坤", ("坎", "震"): "屯", ("艮", "坎"): "蒙",
    ("坎", "乾"): "需", ("乾", "坎"): "讼", ("坤", "坎"): "师", ("坎", "坤"): "比",
    ("巽", "乾"): "小畜", ("乾", "兑"): "履", ("坤", "乾"): "泰", ("乾", "坤"): "否",
    ("乾", "离"): "同人", ("离", "乾"): "大有", ("坤", "艮"): "谦", ("震", "坤"): "豫",
    ("兑", "震"): "随", ("艮", "巽"): "蛊", ("坤", "兑"): "临", ("巽", "坤"): "观",
    ("离", "震"): "噬嗑", ("艮", "离"): "贲", ("艮", "坤"): "剥", ("坤", "震"): "复",
    ("乾", "震"): "无妄", ("艮", "乾"): "大畜", ("艮", "震"): "颐", ("兑", "巽"): "大过",
    ("坎", "坎"): "坎", ("离", "离"): "离", ("兑", "艮"): "咸", ("震", "巽"): "恒",
    ("乾", "艮"): "遁", ("震", "乾"): "大壮", ("离", "坤"): "晋", ("坤", "离"): "明夷",
    ("巽", "离"): "家人", ("离", "兑"): "睽", ("坎", "艮"): "蹇", ("震", "坎"): "解",
    ("艮", "兑"): "损", ("巽", "震"): "益", ("兑", "乾"): "夬", ("乾", "巽"): "姤",
    ("兑", "坤"): "萃", ("坤", "巽"): "升", ("兑", "坎"): "困", ("坎", "巽"): "井",
    ("兑", "离"): "革", ("离", "巽"): "鼎", ("震", "震"): "震", ("艮", "艮"): "艮",
    ("巽", "艮"): "渐", ("震", "兑"): "归妹", ("震", "离"): "丰", ("离", "艮"): "旅",
    ("巽", "巽"): "巽", ("兑", "兑"): "兑", ("巽", "坎"): "涣", ("坎", "兑"): "节",
    ("巽", "兑"): "中孚", ("震", "艮"): "小过", ("坎", "离"): "既济", ("离", "坎"): "未济",
}


def wx_rel(ti_wx: str, other_wx: str, label: str) -> str:
    if ti_wx == other_wx:
        return f"{label}与体比和（吉顺）"
    if WX_GEN[other_wx] == ti_wx:
        return f"{label}生体（吉，得助）"
    if WX_CTRL[ti_wx] == other_wx:
        return f"体克{label}（小吉，费力可控）"
    if WX_GEN[ti_wx] == other_wx:
        return f"体生{label}（耗泄，付出多）"
    return f"{label}克体（凶，阻力受制）"


def season_strength(ti_wx: str, season: str | None) -> str | None:
    if not season:
        return None
    strong = {"春": "木", "夏": "火", "秋": "金", "冬": "水", "四季": "土"}
    wang = strong[season]
    if ti_wx == wang:
        return f"{season}令当旺（得令有力）"
    if WX_GEN[wang] == ti_wx:
        return f"{season}令相气（次旺）"
    if WX_GEN[ti_wx] == wang:
        return f"{season}令休气（偏弱）"
    if WX_CTRL[ti_wx] == wang:
        return f"{season}令囚气（受累）"
    return f"{season}令死气（最弱，忌克）"


def tri_dict(info: tuple) -> dict:
    return {"num": info[0], "name": info[1], "symbol": info[2], "wuxing": info[3], "dir": info[4], "xiang": info[6]}


def analyze(bits: list[int], moving: int, src: str, season: str | None) -> dict:
    lo = BITS_TO_INFO[tuple(bits[:3])]
    up = BITS_TO_INFO[tuple(bits[3:])]
    ben_name = PAIR_NAME[(up[1], lo[1])]

    b_bits = bits[:]
    b_bits[moving - 1] = 1 - b_bits[moving - 1]
    b_lo = BITS_TO_INFO[tuple(b_bits[:3])]
    b_up = BITS_TO_INFO[tuple(b_bits[3:])]
    bian_name = PAIR_NAME[(b_up[1], b_lo[1])]

    h_bits = [bits[1], bits[2], bits[3], bits[2], bits[3], bits[4]]
    h_lo = BITS_TO_INFO[tuple(h_bits[:3])]
    h_up = BITS_TO_INFO[tuple(h_bits[3:])]
    hu_name = PAIR_NAME[(h_up[1], h_lo[1])]

    if moving <= 3:
        ti, yong = up, lo
        ti_pos, yong_pos = "上卦", "下卦"
        bian_yong = b_lo
    else:
        ti, yong = lo, up
        ti_pos, yong_pos = "下卦", "上卦"
        bian_yong = b_up

    ti_wx = ti[3]
    return {
        "source": src,
        "ben_gua": {"name": ben_name, "upper": tri_dict(up), "lower": tri_dict(lo)},
        "moving_yao": moving,
        "hu_gua": {"name": hu_name, "upper": tri_dict(h_up), "lower": tri_dict(h_lo)},
        "bian_gua": {"name": bian_name, "upper": tri_dict(b_up), "lower": tri_dict(b_lo)},
        "ti": {"pos": ti_pos, **tri_dict(ti)},
        "yong": {"pos": yong_pos, **tri_dict(yong)},
        "relations": {
            "ben_ti_yong": wx_rel(ti_wx, yong[3], "用卦"),
            "hu_upper": wx_rel(ti_wx, h_up[3], "上互"),
            "hu_lower": wx_rel(ti_wx, h_lo[3], "下互"),
            "bian_yong": wx_rel(ti_wx, bian_yong[3], "变卦用方"),
        },
        "ti_season": season_strength(ti_wx, season),
    }


def format_report(data: dict) -> str:
    b, h, bg = data["ben_gua"], data["hu_gua"], data["bian_gua"]
    ti, yong, rel = data["ti"], data["yong"], data["relations"]
    lines = [
        f"起卦：{data['source']}",
        f"本卦：【{b['name']}】（{b['upper']['symbol']}{b['upper']['name']}{b['upper']['wuxing']}上 / {b['lower']['symbol']}{b['lower']['name']}{b['lower']['wuxing']}下） ｜ 动爻：第{data['moving_yao']}爻",
        f"互卦：【{h['name']}】（{h['upper']['name']}{h['upper']['wuxing']}上 / {h['lower']['name']}{h['lower']['wuxing']}下）",
        f"变卦：【{bg['name']}】（{bg['upper']['name']}{bg['upper']['wuxing']}上 / {bg['lower']['name']}{bg['lower']['wuxing']}下）",
        "",
        f"体用划分：体={ti['pos']}【{ti['name']}({ti['wuxing']})】 ｜ 用={yong['pos']}【{yong['name']}({yong['wuxing']})】",
        f"  - 主断（本卦）：{rel['ben_ti_yong']}",
        f"  - 过程（互卦）：{rel['hu_upper']}；{rel['hu_lower']}",
        f"  - 结局（变卦）：{rel['bian_yong']}",
    ]
    if data["ti_season"]:
        lines.append(f"  - 卦气旺衰：{data['ti_season']}")
    lines.extend([
        "",
        f"类象提示：体【{ti['name']}】={ti['xiang']}；用【{yong['name']}】={yong['xiang']}",
    ])
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="梅花易数起卦与体用分析脚本")
    p.add_argument("--method", required=True, choices=["time", "number", "object"])
    p.add_argument("--year-branch", choices=BRANCHES)
    p.add_argument("--month", type=int)
    p.add_argument("--day", type=int)
    p.add_argument("--hour-branch", choices=BRANCHES)
    p.add_argument("--nums", type=int, nargs="+")
    p.add_argument("--upper", choices=list(NAME_TO_INFO))
    p.add_argument("--lower", choices=list(NAME_TO_INFO))
    p.add_argument("--season", choices=["春", "夏", "秋", "冬", "四季"], help="当前季节（用于评体卦旺衰）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()

    if a.method == "time":
        if not (a.year_branch and a.month and a.day and a.hour_branch):
            raise SystemExit("time 模式须传 --year-branch --month --day --hour-branch")
        yb = BRANCHES.index(a.year_branch) + 1
        hb = BRANCHES.index(a.hour_branch) + 1
        up_n = (yb + a.month + a.day) % 8 or 8
        lo_n = (yb + a.month + a.day + hb) % 8 or 8
        mv = (yb + a.month + a.day + hb) % 6 or 6
        bits = list(XIANTIAN[lo_n][4]) + list(XIANTIAN[up_n][4])
        src = f"时间卦（{a.year_branch}年 农历{a.month}月{a.day}日 {a.hour_branch}时）"
    elif a.method == "number":
        if not a.nums or len(a.nums) not in (2, 3):
            raise SystemExit("number 模式须传 2 或 3 个整数")
        up_n = a.nums[0] % 8 or 8
        lo_n = a.nums[1] % 8 or 8
        if len(a.nums) == 3:
            mv = a.nums[2] % 6 or 6
        elif a.hour_branch:
            mv = (a.nums[0] + a.nums[1] + BRANCHES.index(a.hour_branch) + 1) % 6 or 6
        else:
            mv = (a.nums[0] + a.nums[1]) % 6 or 6
        bits = list(XIANTIAN[lo_n][4]) + list(XIANTIAN[up_n][4])
        src = f"数字卦 {a.nums}" + (f"（加{a.hour_branch}时）" if a.hour_branch else "")
    else:
        if not (a.upper and a.lower and a.hour_branch):
            raise SystemExit("object 模式须传 --upper --lower --hour-branch")
        up_n = NAME_TO_INFO[a.upper][0]
        lo_n = NAME_TO_INFO[a.lower][0]
        hb = BRANCHES.index(a.hour_branch) + 1
        mv = (up_n + lo_n + hb) % 6 or 6
        bits = list(XIANTIAN[lo_n][4]) + list(XIANTIAN[up_n][4])
        src = f"方位物象卦（上{a.upper} 下{a.lower} {a.hour_branch}时）"

    data = analyze(bits, mv, src, a.season)
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))


if __name__ == "__main__":
    main()
