#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""堪舆（八宅 + 玄空飞星）纯标准库排盘脚本。

支持模式：
1. 八宅排盘：--mode bazhai --zuo 坎（或 坐北朝南） [--gender 男 --birth-year 1990]
2. 玄空飞星：--mode xuankong --yun 9 --zuo 子（或 --degree 0）

输出：
- 八宅：东四宅/西四宅、八方位吉凶星与建议功能区、可选个人命卦与宅命匹配度。
- 玄空：运盘、山盘、向盘三层九宫格（含二十四山顺逆判定）与格局诊断（旺山旺向/双星会向/双星会坐/上山下水/伏吟/反吟）。
"""
from __future__ import annotations

import argparse
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PALACES_ORDER = ["坎", "艮", "震", "巽", "离", "坤", "兑", "乾"]
PALACE_META = {
    1: ("坎一", "正北", "水"),
    2: ("坤二", "西南", "土"),
    3: ("震三", "正东", "木"),
    4: ("巽四", "东南", "木"),
    5: ("中五", "中宫", "土"),
    6: ("乾六", "西北", "金"),
    7: ("兑七", "正西", "金"),
    8: ("艮八", "东北", "土"),
    9: ("离九", "正南", "火"),
}
GUA_BY_NUM = {1: "坎", 2: "坤", 3: "震", 4: "巽", 6: "乾", 7: "兑", 8: "艮", 9: "离"}
NUM_BY_GUA = {v: k for k, v in GUA_BY_NUM.items()}

EAST_FOUR = {"坎", "离", "震", "巽"}
STAR_ADVICE = {
    "生气": ("大吉（贪狼木）", "主旺财生机，宜大门、主卧、客厅"),
    "天医": ("吉（巨门土）", "主健康贵人，宜主卧、老人房、灶口向"),
    "延年": ("吉（武曲金）", "主和合寿元，宜主卧、书房、大门"),
    "伏位": ("小吉（辅弼木）", "主安稳守成，宜书房、卧室"),
    "祸害": ("小凶（禄存土）", "主琐碎口舌，宜储藏、走廊"),
    "六煞": ("凶（文曲水）", "主桃花退财，宜卫生间、杂物间"),
    "五鬼": ("大凶（廉贞火）", "主口舌火灾，宜卫生间、厨房灶身压凶"),
    "绝命": ("大凶（破军金）", "主破耗病厄，宜卫生间、储物压凶"),
}

BAZHAI_TABLE = {
    "坎": {"坎": "伏位", "艮": "五鬼", "震": "天医", "巽": "生气", "离": "延年", "坤": "绝命", "兑": "祸害", "乾": "六煞"},
    "离": {"离": "伏位", "坤": "六煞", "兑": "五鬼", "乾": "绝命", "坎": "延年", "艮": "祸害", "震": "生气", "巽": "天医"},
    "震": {"震": "伏位", "巽": "延年", "离": "生气", "坤": "祸害", "兑": "绝命", "乾": "五鬼", "坎": "天医", "艮": "六煞"},
    "巽": {"巽": "伏位", "离": "天医", "坤": "五鬼", "兑": "六煞", "乾": "祸害", "坎": "生气", "艮": "绝命", "震": "延年"},
    "乾": {"乾": "伏位", "坎": "六煞", "艮": "天医", "震": "五鬼", "巽": "祸害", "离": "绝命", "坤": "延年", "兑": "生气"},
    "坤": {"坤": "伏位", "兑": "天医", "乾": "延年", "坎": "绝命", "艮": "生气", "震": "祸害", "巽": "五鬼", "离": "六煞"},
    "艮": {"艮": "伏位", "震": "六煞", "巽": "绝命", "离": "祸害", "坤": "生气", "兑": "延年", "乾": "天医", "坎": "五鬼"},
    "兑": {"兑": "伏位", "乾": "生气", "坎": "祸害", "艮": "延年", "震": "绝命", "巽": "六煞", "离": "五鬼", "坤": "天医"},
}

ZUO_ALIAS = {
    "坎": "坎", "坐北朝南": "坎", "北": "坎",
    "离": "离", "坐南朝北": "离", "南": "离",
    "震": "震", "坐东朝西": "震", "东": "震",
    "兑": "兑", "坐西朝东": "兑", "西": "兑",
    "巽": "巽", "坐东南朝西北": "巽", "东南": "巽",
    "乾": "乾", "坐西北朝东南": "乾", "西北": "乾",
    "坤": "坤", "坐西南朝东北": "坤", "西南": "坤",
    "艮": "艮", "坐东北朝西南": "艮", "东北": "艮",
}

# 二十四山顺时针方位（从正北子 0° 开始，每山 15°）：
# (山名, 所属宫位1-9, 三元龙地/天/人, 阴阳顺逆 True=阳顺 False=阴逆, 对山)
MOUNTAINS_24 = [
    ("子", 1, "天", False, "午"),
    ("癸", 1, "人", False, "丁"),
    ("丑", 8, "地", False, "未"),
    ("艮", 8, "天", True, "坤"),
    ("寅", 8, "人", True, "申"),
    ("甲", 3, "地", True, "庚"),
    ("卯", 3, "天", False, "酉"),
    ("乙", 3, "人", False, "辛"),
    ("辰", 4, "地", False, "戌"),
    ("巽", 4, "天", True, "乾"),
    ("巳", 4, "人", True, "亥"),
    ("丙", 9, "地", True, "壬"),
    ("午", 9, "天", False, "子"),
    ("丁", 9, "人", False, "癸"),
    ("未", 2, "地", False, "丑"),
    ("坤", 2, "天", True, "艮"),
    ("申", 2, "人", True, "寅"),
    ("庚", 7, "地", True, "甲"),
    ("酉", 7, "天", False, "卯"),
    ("辛", 7, "人", False, "乙"),
    ("戌", 6, "地", False, "辰"),
    ("乾", 6, "天", True, "巽"),
    ("亥", 6, "人", True, "巳"),
    ("壬", 1, "地", True, "丙"),
]
MOUNTAIN_MAP = {m[0]: m for m in MOUNTAINS_24}
PALACE_LONG_YANG = {(m[1], m[2]): m[3] for m in MOUNTAINS_24}


def personal_minggua(year: int, gender: str) -> dict:
    if gender == "男":
        n = (2000 - year) % 9 or 9
        if n == 5:
            n = 2  # 男五黄寄坤二
            note = "（男五黄寄坤二）"
        else:
            note = ""
    else:
        n = (year - 1904) % 9 or 9
        if n == 5:
            n = 8  # 女五黄寄艮八
            note = "（女五黄寄艮八）"
        else:
            note = ""
    gua = GUA_BY_NUM[n]
    group = "东四命" if gua in EAST_FOUR else "西四命"
    return {"year": year, "gender": gender, "gua": gua, "group": group, "note": note}


def compute_bazhai(zuo_raw: str, birth_year: int | None, gender: str | None) -> dict:
    if zuo_raw not in ZUO_ALIAS:
        raise ValueError(f"无法识别坐山/朝向：{zuo_raw}（请用 坎/离/震/巽/乾/坤/兑/艮 或 坐北朝南 等）")
    house_gua = ZUO_ALIAS[zuo_raw]
    house_group = "东四宅" if house_gua in EAST_FOUR else "西四宅"
    mapping = BAZHAI_TABLE[house_gua]
    sectors = []
    for g in PALACES_ORDER:
        star = mapping[g]
        lvl, advice = STAR_ADVICE[star]
        sectors.append({
            "palace": g,
            "dir": PALACE_META[NUM_BY_GUA[g]][1],
            "star": star,
            "level": lvl,
            "advice": advice,
        })
    mg = personal_minggua(birth_year, gender) if (birth_year and gender) else None
    match = None
    if mg:
        same = (mg["group"][:2] == house_group[:2])
        match = "宅命相配（同属" + house_group[:2] + "）" if same else f"宅命不合（{mg['group']}住{house_group}，须结合开门与卧室微调）"
    return {
        "mode": "bazhai",
        "house_gua": house_gua,
        "house_group": house_group,
        "sectors": sectors,
        "minggua": mg,
        "match": match,
    }


def fly(center_star: int, forward: bool) -> dict[int, int]:
    """洛书飞星：中5 -> 乾6 -> 兑7 -> 艮8 -> 离9 -> 坎1 -> 坤2 -> 震3 -> 巽4。"""
    step = 1 if forward else -1
    palaces = [5, 6, 7, 8, 9, 1, 2, 3, 4]
    out = {}
    for i, p in enumerate(palaces):
        out[p] = ((center_star - 1 + step * i) % 9) + 1
    return out


def mountain_from_degree(deg: float) -> tuple[str, float]:
    d = deg % 360.0
    idx = int(((d + 7.5) % 360.0) // 15.0)
    center = idx * 15.0
    diff = ((d - center + 180.0) % 360.0) - 180.0
    return MOUNTAINS_24[idx][0], round(diff, 2)


def compute_xuankong(yun: int, mountain: str | None, degree: float | None) -> dict:
    assert 1 <= yun <= 9, "元运须为 1-9"
    deg_note = ""
    if degree is not None:
        mountain, offset = mountain_from_degree(degree)
        deg_note = f"罗盘度数 {degree}° → {mountain}山（偏离中心 {offset:+.1f}°）"
        if abs(offset) > 4.5:
            deg_note += "【提示：近兼向/出卦边界，实盘须核兼线替卦】"
    if not mountain or mountain not in MOUNTAIN_MAP:
        raise ValueError("请提供有效二十四山名（如 子、午、壬、巽）或 --degree 坐山度数")

    m_name, zuo_p, zuo_long, zuo_yang, xiang_name = MOUNTAIN_MAP[mountain]
    _, xiang_p, xiang_long, xiang_yang, _ = MOUNTAIN_MAP[xiang_name]

    yun_pan = fly(yun, True)
    shan_center = yun_pan[zuo_p]
    xiang_center = yun_pan[xiang_p]

    shan_fwd = zuo_yang if shan_center == 5 else PALACE_LONG_YANG[(shan_center, zuo_long)]
    xiang_fwd = xiang_yang if xiang_center == 5 else PALACE_LONG_YANG[(xiang_center, xiang_long)]

    shan_pan = fly(shan_center, shan_fwd)
    xiang_pan = fly(xiang_center, xiang_fwd)

    # 格局判断
    shan_at_zuo = shan_pan[zuo_p] == yun
    xiang_at_xiang = xiang_pan[xiang_p] == yun
    shan_at_xiang = shan_pan[xiang_p] == yun
    xiang_at_zuo = xiang_pan[zuo_p] == yun

    if shan_at_zuo and xiang_at_xiang:
        pattern = "旺山旺向（丁财两旺之格，仍须合室外形势山水平配）"
    elif shan_at_xiang and xiang_at_xiang:
        pattern = "双星会向（旺财不旺丁，向首宜见秀水明堂）"
    elif shan_at_zuo and xiang_at_zuo:
        pattern = "双星会坐（旺丁不旺财，坐后宜见实山靠背）"
    elif shan_at_xiang and xiang_at_zuo:
        pattern = "上山下水（丁财两失之格，须凭外局山水救应或调整布局）"
    else:
        pattern = "一般飞星格局（逐宫合看令星与生克）"

    extra_notes = []
    if shan_center == yun and shan_fwd:
        extra_notes.append("山盘伏吟")
    if xiang_center == yun and xiang_fwd:
        extra_notes.append("向盘伏吟")
    if shan_pan[5] == yun or xiang_pan[5] == yun:
        extra_notes.append("令星入囚（中五宫见当运星，主气局受滞）")

    cells = {}
    for p in range(1, 10):
        cells[p] = {
            "palace": p,
            "name": PALACE_META[p][0],
            "dir": PALACE_META[p][1],
            "yun": yun_pan[p],
            "shan": shan_pan[p],
            "xiang": xiang_pan[p],
            "role": "坐山" if p == zuo_p else ("向首" if p == xiang_p else ""),
        }

    return {
        "mode": "xuankong",
        "yun": yun,
        "zuo_mountain": m_name,
        "xiang_mountain": xiang_name,
        "zuo_long": f"{zuo_long}元龙({'阳顺' if zuo_yang else '阴逆'})",
        "shan_fly": f"{shan_center}入中{'顺' if shan_fwd else '逆'}飞",
        "xiang_fly": f"{xiang_center}入中{'顺' if xiang_fwd else '逆'}飞",
        "deg_note": deg_note,
        "pattern": pattern,
        "extra_notes": extra_notes,
        "cells": cells,
    }


def format_report(data: dict) -> str:
    if data["mode"] == "bazhai":
        lines = [
            f"八宅排盘：{data['house_gua']}宅（{data['house_group']}）",
        ]
        if data["minggua"]:
            mg = data["minggua"]
            lines.append(f"命卦：{mg['year']}年{mg['gender']} → {mg['gua']}命（{mg['group']}）{mg['note']} ｜ {data['match']}（注：立春前生按上年计）")
        lines.extend(["", "| 方位/宫位 | 游年星 | 吉凶级别 | 布局建议 |", "|---|---|---|---|"])
        for s in data["sectors"]:
            lines.append(f"| {s['dir']}（{s['palace']}） | {s['star']} | {s['level']} | {s['advice']} |")
        return "\n".join(lines)

    lines = [
        f"玄空飞星：{data['yun']}运 {data['zuo_mountain']}山{data['xiang_mountain']}向（{data['zuo_long']}）",
        f"飞星参数：山盘【{data['shan_fly']}】 ｜ 向盘【{data['xiang_fly']}】",
    ]
    if data["deg_note"]:
        lines.append(data["deg_note"])
    lines.append(f"总格判定：{data['pattern']}" + (f"；提示：{'、'.join(data['extra_notes'])}" if data["extra_notes"] else ""))
    lines.extend(["", "| 宫位 | 运盘 | 山星(丁/静) | 向星(财/动) | 位置标记 |", "|---|---|---|---|---|"])
    for p in [4, 9, 2, 3, 5, 7, 8, 1, 6]:
        c = data["cells"][p]
        lines.append(f"| {c['name']}({c['dir']}) | {c['yun']} | {c['shan']} | {c['xiang']} | {c['role'] or '—'} |")
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="堪舆八宅与玄空飞星排盘脚本")
    p.add_argument("--mode", required=True, choices=["bazhai", "xuankong"])
    p.add_argument("--zuo", help="八宅坐向（如 坎 / 坐北朝南）或玄空坐山名（如 子 / 壬）")
    p.add_argument("--birth-year", type=int, help="八宅命卦出生年")
    p.add_argument("--gender", choices=["男", "女"], help="八宅命卦性别")
    p.add_argument("--yun", type=int, default=9, help="玄空元运 1-9（2024-2043为9运）")
    p.add_argument("--degree", type=float, help="玄空坐山罗盘度数 0-360（正北为0）")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()

    if a.mode == "bazhai":
        if not a.zuo:
            raise SystemExit("bazhai 模式须提供 --zuo，如 --zuo 坐北朝南")
        data = compute_bazhai(a.zuo, a.birth_year, a.gender)
    else:
        data = compute_xuankong(a.yun, a.zuo, a.degree)

    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))


if __name__ == "__main__":
    main()
