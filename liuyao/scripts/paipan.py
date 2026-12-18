#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""六爻（纳甲筮法）纯标准库装卦脚本（完全独立，不依赖其他技能目录）。

支持：
1. 摇卦结果：--yaos 7,8,9,6,7,8（初爻到上爻：6老阴 7少阳 8少阴 9老阳）
2. 指定卦名：--hexagram 屯 --moving 1,4
3. 自动定月建/日干支/旬空/月破：传 --datetime "2026-12-18 15:50" 或 --date 2026-12-18；
   亦可手工指定 --month-branch 子 --day-stem 丙 --day-branch 寅。

输出：八宫归属、世应、纳甲天干地支五行、六亲、六神、伏神、变卦及化进退神/回头生克/旬空月破日冲提示。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
BRANCH_WX = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
             "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水"}
CLASH = {"子": "午", "午": "子", "丑": "未", "未": "丑", "寅": "申", "申": "寅",
         "卯": "酉", "酉": "卯", "辰": "戌", "戌": "辰", "巳": "亥", "亥": "巳"}
COMBINE = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
           "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
ADVANCE_PAIR = {("亥", "子"), ("寅", "卯"), ("巳", "午"), ("申", "酉"),
                ("丑", "辰"), ("辰", "未"), ("未", "戌"), ("戌", "丑")}
RETREAT_PAIR = {(b, a) for a, b in ADVANCE_PAIR}

WX_GEN = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WX_CTRL = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

# 八卦基本信息：(卦名, 五行, bits初→上, 内卦三爻天干+地支, 外卦三爻天干+地支)
TRIGRAMS = {
    "乾": ("金", (1, 1, 1), ("甲", ["子", "寅", "辰"]), ("壬", ["午", "申", "戌"])),
    "坎": ("水", (0, 1, 0), ("戊", ["寅", "辰", "午"]), ("戊", ["申", "戌", "子"])),
    "艮": ("土", (0, 0, 1), ("丙", ["辰", "午", "申"]), ("丙", ["戌", "子", "寅"])),
    "震": ("木", (1, 0, 0), ("庚", ["子", "寅", "辰"]), ("庚", ["午", "申", "戌"])),
    "巽": ("木", (0, 1, 1), ("辛", ["丑", "亥", "酉"]), ("辛", ["未", "巳", "卯"])),
    "离": ("火", (1, 0, 1), ("己", ["卯", "丑", "亥"]), ("己", ["酉", "未", "巳"])),
    "坤": ("土", (0, 0, 0), ("乙", ["未", "巳", "卯"]), ("癸", ["丑", "亥", "酉"])),
    "兑": ("金", (1, 1, 0), ("丁", ["巳", "卯", "丑"]), ("丁", ["亥", "酉", "未"])),
}
BITS_TO_TRIGRAM = {v[1]: k for k, v in TRIGRAMS.items()}

# 64 卦上/下卦名 -> 卦名
PAIR_TO_HEX = {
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
HEX_TO_PAIR = {v: k for k, v in PAIR_TO_HEX.items()}

# 数学构造京房八宫 64 卦归属与世应
PALACE_META: dict[tuple[int, ...], dict] = {}
PALACE_ORDER = ["乾", "坎", "艮", "震", "巽", "离", "坤", "兑"]
STEPS = [
    ("本宫", [], 6, 3),
    ("一世", [0], 1, 4),
    ("二世", [0, 1], 2, 5),
    ("三世", [0, 1, 2], 3, 6),
    ("四世", [0, 1, 2, 3], 4, 1),
    ("五世", [0, 1, 2, 3, 4], 5, 2),
    ("游魂", [0, 1, 2, 4], 4, 1),
    ("归魂", [4], 3, 6),
]
for p_name in PALACE_ORDER:
    wx, tri_bits, _, _ = TRIGRAMS[p_name]
    base = list(tri_bits) + list(tri_bits)
    for role, flips, shi, ying in STEPS:
        b = base[:]
        for idx in flips:
            b[idx] = 1 - b[idx]
        PALACE_META[tuple(b)] = {
            "palace": p_name,
            "palace_wx": wx,
            "role": role,
            "shi": shi,
            "ying": ying,
            "palace_bits": tuple(base),
        }

LIUSHEN_SEQ = ["青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"]
LIUSHEN_START = {"甲": 0, "乙": 0, "丙": 1, "丁": 1, "戊": 2, "己": 3, "庚": 4, "辛": 4, "壬": 5, "癸": 5}

# 节气黄经分界（仅需十二节定月建）
JIE_LON = [
    (315, 2), (345, 3), (15, 4), (45, 5), (75, 6), (105, 7),
    (135, 8), (165, 9), (195, 10), (225, 11), (255, 0), (285, 1),
]


def jdn_from_date(d: dt.date) -> int:
    y, m, day = d.year, d.month, d.day
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + day + b - 1524


def solar_lon_utc(t_utc: dt.datetime) -> float:
    jdn = jdn_from_date(t_utc.date())
    jd = jdn + (t_utc.hour + t_utc.minute / 60.0) / 24.0 - 0.5
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0
    m = math.radians((357.52911 + 35999.05029 * t) % 360.0)
    c = (1.914602 - 0.004817 * t) * math.sin(m) + 0.019993 * math.sin(2 * m)
    return (l0 + c - 0.00569) % 360.0


def derive_month_day_gz(local_dt: dt.datetime) -> tuple[str, str, str]:
    """根据公历时间推算月建地支与日干支。"""
    day_idx = (jdn_from_date(local_dt.date()) - 11) % 60
    day_stem, day_branch = STEMS[day_idx % 10], BRANCHES[day_idx % 12]
    utc_dt = local_dt - dt.timedelta(hours=8)
    lon = solar_lon_utc(utc_dt)
    # 找不超过 lon 的最近节气黄经（按环距离）
    best_br = 2
    best_diff = 999.0
    for j_lon, br in JIE_LON:
        diff = (lon - j_lon) % 360.0
        if diff < best_diff:
            best_diff = diff
            best_br = br
    return BRANCHES[best_br], day_stem, day_branch


def liuqin(palace_wx: str, yao_wx: str) -> str:
    if yao_wx == palace_wx:
        return "兄弟"
    if WX_GEN[palace_wx] == yao_wx:
        return "子孙"
    if WX_CTRL[palace_wx] == yao_wx:
        return "妻财"
    if WX_CTRL[yao_wx] == palace_wx:
        return "官鬼"
    return "父母"


def najia_lines(bits: tuple[int, ...], palace_wx: str) -> list[dict]:
    lower = BITS_TO_TRIGRAM[bits[:3]]
    upper = BITS_TO_TRIGRAM[bits[3:]]
    _, _, (in_st, in_brs), _ = TRIGRAMS[lower]
    _, _, _, (out_st, out_brs) = TRIGRAMS[upper]
    lines = []
    for i in range(6):
        stem = in_st if i < 3 else out_st
        br = in_brs[i] if i < 3 else out_brs[i - 3]
        wx = BRANCH_WX[br]
        lines.append({
            "pos": i + 1,
            "yin_yang": "阳" if bits[i] == 1 else "阴",
            "stem": stem,
            "branch": br,
            "wuxing": wx,
            "liuqin": liuqin(palace_wx, wx),
        })
    return lines


def xunkong_branches(day_stem: str, day_branch: str) -> list[str]:
    s, b = STEMS.index(day_stem), BRANCHES.index(day_branch)
    for k in range(60):
        if k % 10 == s and k % 12 == b:
            xun_start = k - (k % 10)
            return [BRANCHES[(xun_start + 10) % 12], BRANCHES[(xun_start + 11) % 12]]
    return []


def compute_liuyao(
    bits: tuple[int, ...],
    moving: list[int],
    month_branch: str | None = None,
    day_stem: str | None = None,
    day_branch: str | None = None,
) -> dict:
    meta = PALACE_META[bits]
    lower = BITS_TO_TRIGRAM[bits[:3]]
    upper = BITS_TO_TRIGRAM[bits[3:]]
    hex_name = PAIR_TO_HEX[(upper, lower)]
    palace_wx = meta["palace_wx"]

    ben_lines = najia_lines(bits, palace_wx)
    palace_lines = najia_lines(meta["palace_bits"], palace_wx)

    # 变卦（注意：变爻六亲仍以本卦卦宫五行为我）
    bian_info = None
    bian_lines_map: dict[int, dict] = {}
    if moving:
        b_bits = list(bits)
        for m in moving:
            b_bits[m - 1] = 1 - b_bits[m - 1]
        b_tuple = tuple(b_bits)
        b_lower = BITS_TO_TRIGRAM[b_tuple[:3]]
        b_upper = BITS_TO_TRIGRAM[b_tuple[3:]]
        b_meta = PALACE_META[b_tuple]
        bian_info = {
            "name": PAIR_TO_HEX[(b_upper, b_lower)],
            "upper": b_upper,
            "lower": b_lower,
            "palace": f"{b_meta['palace']}宫（{b_meta['palace_wx']}）",
        }
        for bl in najia_lines(b_tuple, palace_wx):
            bian_lines_map[bl["pos"]] = bl

    # 伏神（本卦缺失之六亲从本宫首卦取伏神）
    present_lq = {l["liuqin"] for l in ben_lines}
    missing_lq = [lq for lq in ["父母", "兄弟", "子孙", "妻财", "官鬼"] if lq not in present_lq]
    fushen_by_pos: dict[int, dict] = {}
    for pl in palace_lines:
        if pl["liuqin"] in missing_lq:
            fushen_by_pos[pl["pos"]] = pl

    # 六神 & 空亡 & 月破日冲
    shen_list = []
    if day_stem:
        start = LIUSHEN_START[day_stem]
        shen_list = [LIUSHEN_SEQ[(start + i) % 6] for i in range(6)]
    kong = xunkong_branches(day_stem, day_branch) if (day_stem and day_branch) else []
    yuepo = CLASH[month_branch] if month_branch else None
    richong = CLASH[day_branch] if day_branch else None

    rows = []
    for i, l in enumerate(ben_lines):
        pos = l["pos"]
        is_moving = pos in moving
        flags = []
        if pos == meta["shi"]:
            flags.append("世")
        if pos == meta["ying"]:
            flags.append("应")
        if l["branch"] in kong:
            flags.append("旬空")
        if yuepo and l["branch"] == yuepo:
            flags.append("月破")
        if richong and l["branch"] == richong:
            flags.append("日冲" + ("(日破/暗动)" if not is_moving else "(冲动)"))

        bian_desc = None
        if is_moving and pos in bian_lines_map:
            bl = bian_lines_map[pos]
            rel_notes = []
            b_wx, n_wx = l["wuxing"], bl["wuxing"]
            if WX_GEN[n_wx] == b_wx:
                rel_notes.append("回头生")
            elif WX_CTRL[n_wx] == b_wx:
                rel_notes.append("回头克")
            if (l["branch"], bl["branch"]) in ADVANCE_PAIR:
                rel_notes.append("化进神")
            elif (l["branch"], bl["branch"]) in RETREAT_PAIR:
                rel_notes.append("化退神")
            if bl["branch"] in kong:
                rel_notes.append("化空")
            if yuepo and bl["branch"] == yuepo:
                rel_notes.append("化破")
            bian_desc = {
                "text": f"{bl['liuqin']} {bl['stem']}{bl['branch']}{bl['wuxing']}",
                "notes": rel_notes,
            }

        rows.append({
            **l,
            "liushen": shen_list[i] if shen_list else None,
            "is_moving": is_moving,
            "flags": flags,
            "fushen": fushen_by_pos.get(pos),
            "bian": bian_desc,
        })

    return {
        "hexagram": hex_name,
        "upper": upper,
        "lower": lower,
        "palace": f"{meta['palace']}宫（{palace_wx}·{meta['role']}）",
        "shi": meta["shi"],
        "ying": meta["ying"],
        "moving": moving,
        "bian_gua": bian_info,
        "month_branch": month_branch,
        "day_gz": (day_stem + day_branch) if (day_stem and day_branch) else None,
        "xunkong": "".join(kong) if kong else None,
        "missing_liuqin": missing_lq,
        "lines": rows,
    }


def format_report(data: dict) -> str:
    hdr = f"本卦：【{data['hexagram']}】（{data['upper']}上{data['lower']}下） ｜ {data['palace']} ｜ 世{data['shi']}应{data['ying']}"
    if data["bian_gua"]:
        hdr += f" → 变卦：【{data['bian_gua']['name']}】"
    time_line = []
    if data["month_branch"]:
        time_line.append(f"月建：{data['month_branch']}（月破{CLASH[data['month_branch']]}）")
    if data["day_gz"]:
        time_line.append(f"日辰：{data['day_gz']}（旬空：{data['xunkong']}，日冲：{CLASH[data['day_gz'][1]]}）")
    lines = [hdr]
    if time_line:
        lines.append(" ｜ ".join(time_line))
    if data["missing_liuqin"]:
        lines.append("缺用神（已标伏神）：" + "、".join(data["missing_liuqin"]))
    lines.append("")
    lines.append("| 爻位 | 六神 | 伏神 | 本卦六亲干支 | 阴阳/动静 | 世应/状态 | 变爻（以本宫定六亲） |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in reversed(data["lines"]):
        yy = "▅▅▅▅▅" if r["yin_yang"] == "阳" else "▅▅　▅▅"
        mv = " ○动" if r["is_moving"] and r["yin_yang"] == "阳" else (" ×动" if r["is_moving"] else "")
        fu = f"{r['fushen']['liuqin']} {r['fushen']['stem']}{r['fushen']['branch']}{r['fushen']['wuxing']}" if r["fushen"] else "—"
        bn = f"{r['bian']['text']}" + (f"（{'、'.join(r['bian']['notes'])}）" if r["bian"]["notes"] else "") if r["bian"] else "—"
        lines.append(
            f"| {r['pos']}爻 | {r['liushen'] or '—'} | {fu} | {r['liuqin']} {r['stem']}{r['branch']}{r['wuxing']} | {yy}{mv} | {'、'.join(r['flags']) or '—'} | {bn} |"
        )
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="六爻纳甲装卦脚本")
    p.add_argument("--yaos", help="初爻到上爻 6 个数（6/7/8/9），如 7,8,9,6,7,8")
    p.add_argument("--hexagram", help="直接指定卦名，如 屯")
    p.add_argument("--moving", default="", help="配合 --hexagram 的动爻序号，如 1,4")
    p.add_argument("--datetime", help="起卦公历时间 'YYYY-MM-DD HH:MM'，自动推算月建日辰")
    p.add_argument("--date", help="起卦公历日期 'YYYY-MM-DD'，自动推算月建日辰")
    p.add_argument("--month-branch", choices=BRANCHES, help="手工指定月建地支")
    p.add_argument("--day-stem", choices=STEMS, help="手工指定日天干")
    p.add_argument("--day-branch", choices=BRANCHES, help="手工指定日地支")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()

    if a.yaos:
        vals = [int(x.strip()) for x in a.yaos.split(",")]
        if len(vals) != 6 or any(v not in (6, 7, 8, 9) for v in vals):
            raise SystemExit("--yaos 须为 6 个 6/7/8/9")
        bits = tuple(1 if v in (7, 9) else 0 for v in vals)
        moving = [i + 1 for i, v in enumerate(vals) if v in (6, 9)]
    elif a.hexagram:
        if a.hexagram not in HEX_TO_PAIR:
            raise SystemExit(f"未知卦名：{a.hexagram}")
        u, l = HEX_TO_PAIR[a.hexagram]
        bits = TRIGRAMS[l][1] + TRIGRAMS[u][1]
        moving = sorted({int(x) for x in a.moving.split(",") if x.strip()})
    else:
        raise SystemExit("请提供 --yaos 或 --hexagram")

    mb, ds, db = a.month_branch, a.day_stem, a.day_branch
    if a.datetime or a.date:
        raw = (a.datetime or a.date).strip()
        fmt = "%Y-%m-%d %H:%M" if " " in raw else "%Y-%m-%d"
        d_mb, d_ds, d_db = derive_month_day_gz(dt.datetime.strptime(raw, fmt))
        mb = mb or d_mb
        ds = ds or d_ds
        db = db or d_db

    data = compute_liuyao(bits, moving, month_branch=mb, day_stem=ds, day_branch=db)
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))


if __name__ == "__main__":
    main()
