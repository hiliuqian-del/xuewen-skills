#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""时家奇门（转盘法）纯标准库排盘脚本。

支持：
1. 公历时间自动定局排盘：--datetime "2026-12-18 15:50" [--method chaibu]
2. 手工指定局数/干支校验：--day-stem 丙 --day-branch 寅 --hour-stem 丙 --hour-branch 申 --dun 阳 --ju 1

输出：四柱干支、节气与三元局数（拆补法）、值符/值使、九宫地盘/天盘/九星/八门/八神，
并自动标注五不遇时、旬空、马星、六仪击刑、入墓参考、门迫、伏吟/返吟及四凶二吉格。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

STEMS = list("甲乙丙丁戊己庚辛壬癸")
BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")
STEM_WX = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
           "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
WX_GEN = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WX_CTRL = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

# 三奇六仪布地盘顺序
SANQI_LIUYI = ["戊", "己", "庚", "辛", "壬", "癸", "丁", "丙", "乙"]
XUN_SHOU_YI = {0: "戊", 10: "己", 20: "庚", 30: "辛", 40: "壬", 50: "癸"}
XUN_SHOU_NAME = {0: "甲子戊", 10: "甲戌己", 20: "甲申庚", 30: "甲午辛", 40: "甲辰壬", 50: "甲寅癸"}

# 九宫基础属性：(宫名, 方位, 五行, 本位星, 本位门)
PALACE_INFO = {
    1: ("坎一", "北", "水", "天蓬", "休门"),
    2: ("坤二", "西南", "土", "天芮", "死门"),
    3: ("震三", "东", "木", "天冲", "伤门"),
    4: ("巽四", "东南", "木", "天辅", "杜门"),
    5: ("中五", "中", "土", "天禽", "—"),
    6: ("乾六", "西北", "金", "天心", "开门"),
    7: ("兑七", "西", "金", "天柱", "惊门"),
    8: ("艮八", "东北", "土", "天任", "生门"),
    9: ("离九", "南", "火", "天英", "景门"),
}

# 外八宫顺时针环序
RING = [1, 8, 3, 4, 9, 2, 7, 6]
STAR_RING = ["天蓬", "天任", "天冲", "天辅", "天英", "天芮", "天柱", "天心"]
DOOR_RING = ["休门", "生门", "伤门", "杜门", "景门", "死门", "惊门", "开门"]
SHEN_RING = ["值符", "螣蛇", "太阴", "六合", "白虎", "玄武", "九地", "九天"]

DOOR_WX = {"休门": "水", "生门": "土", "伤门": "木", "杜门": "木",
           "景门": "火", "死门": "土", "惊门": "金", "开门": "金"}
STAR_WX = {"天蓬": "水", "天任": "土", "天冲": "木", "天辅": "木",
           "天英": "火", "天芮": "土", "天禽": "土", "天柱": "金", "天心": "金"}
BRANCH_WX = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
             "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水"}

KEYING_MD_PATH = pathlib.Path(__file__).resolve().parent.parent / "references" / "keying.md"
_KEYING_CACHE: dict[tuple[str, str], dict] | None = None


def load_keying_table(md_path: pathlib.Path = KEYING_MD_PATH) -> dict[tuple[str, str], dict]:
    """从 references/keying.md 读取 81 格《十干克应》直查表（单一权威源）。"""
    global _KEYING_CACHE
    if md_path == KEYING_MD_PATH and _KEYING_CACHE is not None:
        return _KEYING_CACHE
    if not md_path.exists():
        return {}
    md = md_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"^\| \*\*([戊己庚辛壬癸乙丙丁]) \+ ([戊己庚辛壬癸乙丙丁])\*\* \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$",
        re.M,
    )
    table: dict[tuple[str, str], dict] = {}
    for hy, ey, name, rating, meaning in pattern.findall(md):
        table[(hy, ey)] = {
            "source": "《十干克应》·references/keying.md",
            "name": re.sub(r"\*", "", name).strip(),
            "rating": rating.strip(),
            "meaning": meaning.strip(),
        }
    if md_path == KEYING_MD_PATH:
        _KEYING_CACHE = table
    return table


def star_month_qi(star_name: str, month_branch: str | None) -> str | None:
    """《御定奇门宝鉴》九星五气：我生旺、同我相、我克休、克我囚、生我废。"""
    if not month_branch or month_branch not in BRANCH_WX:
        return None
    primary = star_name.split("/")[0]
    sw = STAR_WX.get(primary)
    mw = BRANCH_WX[month_branch]
    if not sw:
        return None
    if WX_GEN[sw] == mw:
        return "旺"
    if sw == mw:
        return "相"
    if WX_CTRL[sw] == mw:
        return "休"
    if WX_CTRL[mw] == sw:
        return "囚"
    return "废"

# 六仪击刑（奇仪落宫）
JIXING = {("戊", 3), ("己", 2), ("庚", 8), ("辛", 9), ("壬", 4), ("癸", 4)}
# 通行三奇六仪入墓参考（部分乙奇有未/戌两说）
RUMU = {("丙", 6), ("戊", 6), ("丁", 8), ("己", 8), ("庚", 8), ("辛", 4), ("壬", 4), ("癸", 2), ("乙", 2)}

# 地支落宫（用于空亡、驿马落宫标示）
BRANCH_PALACE = {
    "子": 1, "丑": 8, "寅": 8, "卯": 3, "辰": 4, "巳": 4,
    "午": 9, "未": 2, "申": 2, "酉": 7, "戌": 6, "亥": 6,
}
YIMA = {**dict.fromkeys("寅午戌", "申"), **dict.fromkeys("申子辰", "寅"),
        **dict.fromkeys("巳酉丑", "亥"), **dict.fromkeys("亥卯未", "巳")}

# 24 节气阴阳遁三元局数
TERM_JU = {
    "冬至": ("阳", (1, 7, 4)), "小寒": ("阳", (2, 8, 5)), "大寒": ("阳", (3, 9, 6)),
    "立春": ("阳", (8, 5, 2)), "雨水": ("阳", (9, 6, 3)), "惊蛰": ("阳", (1, 7, 4)),
    "春分": ("阳", (3, 9, 6)), "清明": ("阳", (4, 1, 7)), "谷雨": ("阳", (5, 2, 8)),
    "立夏": ("阳", (4, 1, 7)), "小满": ("阳", (5, 2, 8)), "芒种": ("阳", (6, 3, 9)),
    "夏至": ("阴", (9, 3, 6)), "小暑": ("阴", (8, 2, 5)), "大暑": ("阴", (7, 1, 4)),
    "立秋": ("阴", (2, 5, 8)), "处暑": ("阴", (1, 4, 7)), "白露": ("阴", (9, 3, 6)),
    "秋分": ("阴", (7, 1, 4)), "寒露": ("阴", (6, 9, 3)), "霜降": ("阴", (5, 8, 2)),
    "立冬": ("阴", (6, 9, 3)), "小雪": ("阴", (5, 8, 2)), "大雪": ("阴", (4, 7, 1)),
}

SOLAR_TERMS_BY_LON = [
    (0, "春分"), (15, "清明"), (30, "谷雨"), (45, "立夏"), (60, "小满"), (75, "芒种"),
    (90, "夏至"), (105, "小暑"), (120, "大暑"), (135, "立秋"), (150, "处暑"), (165, "白露"),
    (180, "秋分"), (195, "寒露"), (210, "霜降"), (225, "立冬"), (240, "小雪"), (255, "大雪"),
    (270, "冬至"), (285, "小寒"), (300, "大寒"), (315, "立春"), (330, "雨水"), (345, "惊蛰"),
]
JIE_LON = [
    (315, "立春", 2), (345, "惊蛰", 3), (15, "清明", 4), (45, "立夏", 5),
    (75, "芒种", 6), (105, "小暑", 7), (135, "立秋", 8), (165, "白露", 9),
    (195, "寒露", 10), (225, "立冬", 11), (255, "大雪", 0), (285, "小寒", 1),
]
TIGER = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚",
         "辛": "庚", "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}
RAT = {"甲": "甲", "己": "甲", "乙": "丙", "庚": "丙", "丙": "戊",
       "辛": "戊", "丁": "庚", "壬": "庚", "戊": "壬", "癸": "壬"}

PATTERN_RULES = {
    ("戊", "丙"): "青龙返首（吉格，忌击刑入墓）",
    ("丙", "戊"): "飞鸟跌穴（吉格）",
    ("乙", "辛"): "青龙逃走（凶格）",
    ("辛", "乙"): "白虎猖狂（凶格）",
    ("丁", "癸"): "朱雀投江（凶格）",
    ("癸", "丁"): "螣蛇夭矫（凶格）",
    ("庚", "丙"): "太白入荧（凶格）",
    ("丙", "庚"): "荧入太白（凶格）",
    ("庚", "癸"): "大格（凶格）",
    ("庚", "壬"): "小格/上格（凶格）",
}


def jdn_from_date(d: dt.date) -> int:
    y, m, day = d.year, d.month, d.day
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + day + b - 1524


def jd_from_utc(t_utc: dt.datetime) -> float:
    return jdn_from_date(t_utc.date()) + (t_utc.hour + t_utc.minute / 60.0) / 24.0 - 0.5


def utc_from_jd(jd: float) -> dt.datetime:
    jd_plus = jd + 0.5
    z = int(math.floor(jd_plus))
    f = jd_plus - z
    alpha = int((z - 1867216.25) / 36524.25)
    a = z if z < 2299161 else z + 1 + alpha - alpha // 4
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day_f = b - d - int(30.6001 * e) + f
    day = int(day_f)
    rem = (day_f - day) * 24.0
    hour = int(rem)
    minute = int((rem - hour) * 60.0)
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    return dt.datetime(year, month, day, tzinfo=dt.timezone.utc) + dt.timedelta(hours=hour, minutes=minute)


def solar_lon_ut(jd_ut: float) -> float:
    t = (jd_ut - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0
    m = math.radians((357.52911 + 35999.05029 * t) % 360.0)
    c = (1.914602 - 0.004817 * t) * math.sin(m) + 0.019993 * math.sin(2 * m)
    omega = math.radians(125.04 - 1934.136 * t)
    return (l0 + c - 0.00569 - 0.00478 * math.sin(omega)) % 360.0


def solve_term(target_lon: float, approx_jd: float) -> float:
    jd = approx_jd
    for _ in range(10):
        diff = (target_lon - solar_lon_ut(jd) + 180.0) % 360.0 - 180.0
        if abs(diff) < 1e-6:
            break
        jd += diff / 0.98564736
    return jd


def all_terms_around(year: int) -> list[tuple[str, dt.datetime]]:
    out = []
    for y in (year - 1, year, year + 1):
        vernal = jd_from_utc(dt.datetime(y, 3, 20, 12, 0, tzinfo=dt.timezone.utc))
        for lon, name in SOLAR_TERMS_BY_LON:
            off = lon if lon < 270 else lon - 360
            jd = solve_term(lon, vernal + off / 360.0 * 365.2422)
            out.append((name, (utc_from_jd(jd) + dt.timedelta(hours=8)).replace(tzinfo=None)))
    out.sort(key=lambda x: x[1])
    return out


def gz_idx(stem: str, branch: str) -> int:
    s, b = STEMS.index(stem), BRANCHES.index(branch)
    for k in range(60):
        if k % 10 == s and k % 12 == b:
            return k
    raise ValueError(f"无效干支: {stem}{branch}")


def derive_pillars_and_ju(local_dt: dt.datetime) -> dict:
    terms = all_terms_around(local_dt.year)
    prev_term = max((t for t in terms if t[1] <= local_dt), key=lambda x: x[1])
    lichun = next(t[1] for t in terms if t[0] == "立春" and t[1].year == local_dt.year)
    bazi_year = local_dt.year if local_dt >= lichun else local_dt.year - 1
    y_idx = (bazi_year - 1984) % 60
    y_st, y_br = STEMS[y_idx % 10], BRANCHES[y_idx % 12]

    jie_names = {n: br for _, n, br in JIE_LON}
    prev_jie = max((t for t in terms if t[0] in jie_names and t[1] <= local_dt), key=lambda x: x[1])
    m_br_idx = jie_names[prev_jie[0]]
    m_st = STEMS[(STEMS.index(TIGER[y_st]) + (m_br_idx - 2) % 12) % 10]
    m_br = BRANCHES[m_br_idx]

    # 时家奇门按晚子时23点归次日或当日皆有口径，此处默认23点换日柱（与常规排盘一致并注明）
    d_date = local_dt.date() + dt.timedelta(days=1) if local_dt.hour == 23 else local_dt.date()
    d_idx = (jdn_from_date(d_date) - 11) % 60
    d_st, d_br = STEMS[d_idx % 10], BRANCHES[d_idx % 12]

    h_br_idx = ((local_dt.hour + 1) // 2) % 12
    h_st = STEMS[(STEMS.index(RAT[d_st]) + h_br_idx) % 10]
    h_br = BRANCHES[h_br_idx]

    yuan_idx = (d_idx % 15) // 5  # 0上 1中 2下（拆补法）
    yuan_name = ["上元", "中元", "下元"][yuan_idx]
    dun, ju_tuple = TERM_JU[prev_term[0]]
    ju = ju_tuple[yuan_idx]
    return {
        "pillars": [y_st + y_br, m_st + m_br, d_st + d_br, h_st + h_br],
        "month_branch": m_br,
        "day_stem": d_st,
        "day_branch": d_br,
        "hour_stem": h_st,
        "hour_branch": h_br,
        "term": prev_term[0],
        "yuan": yuan_name,
        "dun": dun,
        "ju": ju,
    }


def compute_qimen(
    day_stem: str,
    day_branch: str,
    hour_stem: str,
    hour_branch: str,
    dun: str,
    ju: int,
    meta_note: str = "",
    month_branch: str | None = None,
) -> dict:
    assert 1 <= ju <= 9 and dun in ("阳", "阴")
    h_idx = gz_idx(hour_stem, hour_branch)
    xun_base = h_idx - (h_idx % 10)
    xun_yi = XUN_SHOU_YI[xun_base]
    xun_name = XUN_SHOU_NAME[xun_base]
    h_offset = h_idx % 10

    # 1. 布地盘
    earth: dict[int, str] = {}
    step = 1 if dun == "阳" else -1
    for i, yi in enumerate(SANQI_LIUYI):
        p = ((ju - 1 + step * i) % 9) + 1
        earth[p] = yi

    # 2. 找旬首落宫（定值符星、值使门）
    p0 = next(p for p, yi in earth.items() if yi == xun_yi)
    eff_p0 = 2 if p0 == 5 else p0
    zhifu_star = "天禽(寄坤二)" if p0 == 5 else PALACE_INFO[p0][3]
    zhishi_door = "死门" if p0 == 5 else PALACE_INFO[p0][4]

    # 3. 值符随时干转天盘（若时干为甲，取旬首仪）
    target_yi = xun_yi if hour_stem == "甲" else hour_stem
    star_target = next(p for p, yi in earth.items() if yi == target_yi)
    eff_star_target = 2 if star_target == 5 else star_target
    shift = (RING.index(eff_star_target) - RING.index(eff_p0)) % 8

    heaven_star: dict[int, str] = {}
    heaven_yi: dict[int, list[str]] = {}
    for i, orig_p in enumerate(RING):
        dest_p = RING[(i + shift) % 8]
        st_name = STAR_RING[i]
        yis = [earth[orig_p]]
        if orig_p == 2:
            st_name = "天芮/天禽"
            yis.append(earth[5])
        heaven_star[dest_p] = st_name
        heaven_yi[dest_p] = yis

    # 4. 值使随时支转人盘（中五参与计步，落五寄坤二）
    door_target = ((p0 - 1 + step * h_offset) % 9) + 1
    eff_door_target = 2 if door_target == 5 else door_target
    base_door = "死门" if zhishi_door == "死门" else zhishi_door
    door_start_ring_idx = DOOR_RING.index(base_door)
    dest_ring_idx = RING.index(eff_door_target)
    door_map: dict[int, str] = {}
    for k in range(8):
        door_map[RING[(dest_ring_idx + k) % 8]] = DOOR_RING[(door_start_ring_idx + k) % 8]

    # 5. 八神（从值符落宫起，阳顺阴逆）
    shen_map: dict[int, str] = {}
    shen_step = 1 if dun == "阳" else -1
    for k, sh_name in enumerate(SHEN_RING):
        shen_map[RING[(RING.index(eff_star_target) + shen_step * k) % 8]] = sh_name

    # 空亡与马星
    xunkong_brs = [BRANCHES[(xun_base + 10) % 12], BRANCHES[(xun_base + 11) % 12]]
    kong_palaces = {BRANCH_PALACE[b] for b in xunkong_brs}
    yima_br = YIMA[hour_branch]
    yima_palace = BRANCH_PALACE[yima_br]

    # 五不遇时：时干克日干（阳克阳、阴克阴）
    wubuyu = (STEMS.index(hour_stem) - STEMS.index(day_stem)) % 10 == 6

    # 伏吟/返吟判别
    fuyin_star = (eff_star_target == eff_p0)
    fuyin_door = (eff_door_target == eff_p0)
    fanyin_star = ((RING.index(eff_star_target) - RING.index(eff_p0)) % 8 == 4)
    fanyin_door = ((RING.index(eff_door_target) - RING.index(eff_p0)) % 8 == 4)

    keying_tbl = load_keying_table()
    palaces_out = {}
    for p in range(1, 10):
        name, dir_str, p_wx, _, _ = PALACE_INFO[p]
        if p == 5:
            palaces_out[p] = {
                "palace": p, "name": name, "dir": dir_str,
                "earth": earth[5], "note": "中五寄坤二宫",
            }
            continue
        tags = []
        if p in kong_palaces:
            tags.append("空亡")
        if p == yima_palace:
            tags.append(f"马星({yima_br})")
        door = door_map[p]
        if WX_CTRL[DOOR_WX[door]] == p_wx:
            tags.append("门迫")
        e_yi = earth[p]
        h_yis = heaven_yi[p]
        keying_items = []
        for hy in h_yis:
            if (hy, p) in JIXING:
                tags.append(f"{hy}击刑")
            if (hy, p) in RUMU:
                tags.append(f"{hy}入墓(参考)")
            if (hy, e_yi) in PATTERN_RULES:
                tags.append(PATTERN_RULES[(hy, e_yi)])
            if hy == "庚" and e_yi == day_stem:
                tags.append("伏干格(庚加日干)")
            if hy == day_stem and e_yi == "庚":
                tags.append("飞干格(日干加庚)")
            if (hy, e_yi) in keying_tbl:
                keying_items.append({"pair": f"{hy}+{e_yi}", **keying_tbl[(hy, e_yi)]})
        st_name = heaven_star[p]
        palaces_out[p] = {
            "palace": p,
            "name": name,
            "dir": dir_str,
            "shen": shen_map[p],
            "star": st_name,
            "star_qi": star_month_qi(st_name, month_branch),
            "door": door,
            "heaven_yi": h_yis,
            "earth": e_yi,
            "tags": tags,
            "keying": keying_items,
        }

    return {
        "dun": dun,
        "ju": ju,
        "meta_note": meta_note,
        "day_gz": day_stem + day_branch,
        "hour_gz": hour_stem + hour_branch,
        "month_branch": month_branch,
        "xun_shou": xun_name,
        "xunkong": "".join(xunkong_brs),
        "yima": yima_br,
        "zhifu": zhifu_star,
        "zhifu_palace": eff_star_target,
        "zhishi": zhishi_door,
        "zhishi_palace": eff_door_target,
        "global_flags": [
            *(["五不遇时"] if wubuyu else []),
            *(["星伏吟"] if fuyin_star else []),
            *(["门伏吟"] if fuyin_door else []),
            *(["星返吟"] if fanyin_star else []),
            *(["门返吟"] if fanyin_door else []),
        ],
        "palaces": palaces_out,
    }


def format_report(data: dict) -> str:
    lines = [
        f"局数：{data['dun']}遁{data['ju']}局" + (f"（{data['meta_note']}）" if data["meta_note"] else ""),
        f"日时：{data['day_gz']}日 {data['hour_gz']}时 ｜ 旬首：{data['xun_shou']} ｜ 旬空：{data['xunkong']} ｜ 马星：{data['yima']}",
        f"值符：{data['zhifu']}（落{PALACE_INFO[data['zhifu_palace']][0]}） ｜ 值使：{data['zhishi']}（落{PALACE_INFO[data['zhishi_palace']][0]}）",
    ]
    if data["global_flags"]:
        lines.append("全局提示：" + "、".join(data["global_flags"]))
    lines.append("")
    # 洛书九宫格顺序：4 9 2 / 3 5 7 / 8 1 6
    grid = [(4, "巽四东南"), (9, "离九正南"), (2, "坤二西南"),
            (3, "震三正东"), (5, "中五寄坤"), (7, "兑七正西"),
            (8, "艮八东北"), (1, "坎一正北"), (6, "乾六西北")]
    lines.append("| 宫位 | 八神 | 九星 | 八门 | 天盘奇仪 | 地盘 | 格局/神煞提示 |")
    lines.append("|---|---|---|---|---|---|---|")
    for p_num, _ in grid:
        cell = data["palaces"][p_num]
        if p_num == 5:
            lines.append(f"| {cell['name']}({cell['dir']}) | — | — | — | — | {cell['earth']} | {cell['note']} |")
        else:
            hy = "/".join(cell["heaven_yi"])
            tg = "、".join(cell["tags"]) if cell["tags"] else "—"
            st_disp = f"{cell['star']}[{cell['star_qi']}]" if cell.get("star_qi") else cell["star"]
            lines.append(f"| {cell['name']}({cell['dir']}) | {cell['shen']} | {st_disp} | {cell['door']} | {hy} | {cell['earth']} | {tg} |")
    lines.append("")
    lines.append("克应原典直查（《十干克应》·references/keying.md，星气依《御定奇门宝鉴》月令五气诀）：")
    has_keying = False
    for p_num, _ in grid:
        if p_num == 5:
            continue
        cell = data["palaces"][p_num]
        for k in cell.get("keying", []):
            has_keying = True
            qi = f"[{cell['star_qi']}]" if cell.get("star_qi") else ""
            lines.append(
                f"- {cell['name']}({cell['dir']}) {cell['star']}{qi}·{cell['door']} ｜ {k['pair']} {k['name']}（{k['rating']}）：{k['meaning']}"
            )
    if not has_keying:
        lines.append("- 未找到 references/keying.md 对应条目，严禁凭记忆默写《十干克应》断语。")
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="时家奇门（转盘法）排盘脚本")
    p.add_argument("--datetime", help="公历时间 'YYYY-MM-DD HH:MM'（拆补法自动定局）")
    p.add_argument("--day-stem", choices=STEMS)
    p.add_argument("--day-branch", choices=BRANCHES)
    p.add_argument("--hour-stem", choices=STEMS)
    p.add_argument("--hour-branch", choices=BRANCHES)
    p.add_argument("--month-branch", choices=BRANCHES, help="手工指定月支（用于九星旺相休囚废五气）")
    p.add_argument("--dun", choices=["阳", "阴"], help="手工覆盖阴阳遁")
    p.add_argument("--ju", type=int, choices=range(1, 10), help="手工覆盖局数 1-9")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()

    if a.datetime:
        info = derive_pillars_and_ju(dt.datetime.strptime(a.datetime.strip(), "%Y-%m-%d %H:%M"))
        ds = a.day_stem or info["day_stem"]
        db = a.day_branch or info["day_branch"]
        hs = a.hour_stem or info["hour_stem"]
        hb = a.hour_branch or info["hour_branch"]
        dun = a.dun or info["dun"]
        ju = a.ju or info["ju"]
        mb = a.month_branch or info["month_branch"]
        note = f"{info['term']}·{info['yuan']}·拆补法；四柱 {' '.join(info['pillars'])}"
    elif a.day_stem and a.day_branch and a.hour_stem and a.hour_branch and a.dun and a.ju:
        ds, db, hs, hb, dun, ju = a.day_stem, a.day_branch, a.hour_stem, a.hour_branch, a.dun, a.ju
        mb = a.month_branch
        note = "手工指定局数"
    else:
        raise SystemExit("请传 --datetime，或同时传 --day-stem --day-branch --hour-stem --hour-branch --dun --ju")

    data = compute_qimen(ds, db, hs, hb, dun, ju, note, month_branch=mb)
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))


if __name__ == "__main__":
    main()
