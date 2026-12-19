#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""八字（四柱/子平术）纯标准库排盘脚本。

功能：
1. 公历日期时间 -> 精确四柱干支（含儒略日算日柱 + Meeus 太阳黄经求解 24 节气交接）。
2. 支持真太阳时校正（经度 + 均时差）、三种晚子时口径（zi_chu / zaowan_zi / zi_zheng）。
3. 自动输出藏干、十神、纳音、旬空、十二长生、五行计数、得令/通根参考、起运岁数与大运列表。

用法示例：
  python bazi/scripts/paipan.py --datetime "1990-09-09 10:00" --gender 男
  python bazi/scripts/paipan.py --datetime "2026-12-18 23:30" --gender 女 --zi-mode zaowan_zi --lon 121.47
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
BRANCH_WX = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
             "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水"}

# 地支藏干（本气、中气、余气）
HIDDEN_STEMS = {
    "子": ["癸"],
    "丑": ["己", "癸", "辛"],
    "寅": ["甲", "丙", "戊"],
    "卯": ["乙"],
    "辰": ["戊", "乙", "癸"],
    "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"],
    "未": ["己", "丁", "乙"],
    "申": ["庚", "壬", "戊"],
    "酉": ["辛"],
    "戌": ["戊", "辛", "丁"],
    "亥": ["壬", "甲"],
}

# 五虎遁（年干 -> 正月寅月天干）与五鼠遁（日干 -> 子时天干）
TIGER = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚",
         "辛": "庚", "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}
RAT = {"甲": "甲", "己": "甲", "乙": "丙", "庚": "丙", "丙": "戊",
       "辛": "戊", "丁": "庚", "壬": "庚", "戊": "壬", "癸": "壬"}

# 60 甲子纳音（每两柱同纳音，共 30 组）
NAYIN_30 = [
    "海中金", "炉中火", "大林木", "路旁土", "剑锋金",
    "山头火", "涧下水", "城头土", "白蜡金", "杨柳木",
    "泉中水", "屋上土", "霹雳火", "松柏木", "长流水",
    "砂中金", "山下火", "平地木", "壁上土", "金箔金",
    "覆灯火", "天河水", "大驿土", "钗钏金", "桑柘木",
    "大溪水", "沙中土", "天上火", "石榴木", "大海水",
]

# 十二长生（按传统阳顺阴逆）
CHANGSHENG_NAMES = ["长生", "沐浴", "冠带", "临官", "帝旺", "衰", "病", "死", "墓", "绝", "胎", "养"]
CHANGSHENG_START = {
    "甲": 11, "丙": 2, "戊": 2, "庚": 5, "壬": 8,   # 亥、寅、巳、申顺行
    "乙": 6, "丁": 9, "己": 9, "辛": 0, "癸": 3,     # 午、酉、子、卯逆行
}

# 24 节气（按太阳黄经 0° 春分起，每 15° 一节气）
SOLAR_TERMS_BY_LON = [
    (0, "春分"), (15, "清明"), (30, "谷雨"), (45, "立夏"), (60, "小满"), (75, "芒种"),
    (90, "夏至"), (105, "小暑"), (120, "大暑"), (135, "立秋"), (150, "处暑"), (165, "白露"),
    (180, "秋分"), (195, "寒露"), (210, "霜降"), (225, "立冬"), (240, "小雪"), (255, "大雪"),
    (270, "冬至"), (285, "小寒"), (300, "大寒"), (315, "立春"), (330, "雨水"), (345, "惊蛰"),
]

# 十二节（月柱分界）对应太阳黄经与地支索引（寅=2 .. 丑=1）
JIE_LON = [
    (315, "立春", 2), (345, "惊蛰", 3), (15, "清明", 4), (45, "立夏", 5),
    (75, "芒种", 6), (105, "小暑", 7), (135, "立秋", 8), (165, "白露", 9),
    (195, "寒露", 10), (225, "立冬", 11), (255, "大雪", 0), (285, "小寒", 1),
]

WX_GEN = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WX_CTRL = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

TIAOHOU_MD_PATH = pathlib.Path(__file__).resolve().parent.parent / "references" / "tiaohou.md"
_TIAOHOU_CACHE: dict[tuple[str, str], dict] | None = None


def load_tiaohou_table(md_path: pathlib.Path = TIAOHOU_MD_PATH) -> dict[tuple[str, str], dict]:
    """从 references/tiaohou.md 读取十干×十二月 120 格调候直查表（单一权威源）。"""
    global _TIAOHOU_CACHE
    if md_path == TIAOHOU_MD_PATH and _TIAOHOU_CACHE is not None:
        return _TIAOHOU_CACHE
    if not md_path.exists():
        return {}
    table: dict[tuple[str, str], dict] = {}
    stem: str | None = None
    for line in md_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            m = re.match(r"^## [一二三四五六七八九十]+、([甲乙丙丁戊己庚辛壬癸])", line)
            stem = m.group(1) if m else None
            continue
        if not stem or not line.startswith("| **"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 6:
            continue
        month_col = re.sub(r"\*", "", cols[0]).strip()
        branches = re.findall(r"[子丑寅卯辰巳午未申酉戌亥]", month_col)
        entry = {
            "source": "《穷通宝鉴》·references/tiaohou.md",
            "stem": stem,
            "month_label": month_col,
            "climate": cols[1],
            "primary": cols[2],
            "helper": cols[3],
            "taboo": cols[4],
            "summary": cols[5],
        }
        for br in branches:
            table[(stem, br)] = entry
    if md_path == TIAOHOU_MD_PATH:
        _TIAOHOU_CACHE = table
    return table


def jdn_from_date(d: dt.date) -> int:
    """公历日期转儒略日数（正午整数 JDN）。"""
    y, m, day = d.year, d.month, d.day
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + day + b - 1524


def jd_from_utc_datetime(t_utc: dt.datetime) -> float:
    """UTC datetime 转连续儒略日 JD。"""
    jdn = jdn_from_date(t_utc.date())
    frac = (t_utc.hour + (t_utc.minute + t_utc.second / 60.0) / 60.0) / 24.0 - 0.5
    return jdn + frac


def utc_datetime_from_jd(jd: float) -> dt.datetime:
    """连续儒略日 JD 转 UTC datetime。"""
    jd_plus = jd + 0.5
    z = int(math.floor(jd_plus))
    f = jd_plus - z
    if z < 2299161:
        a = z
    else:
        alpha = int((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - alpha // 4
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day_float = b - d - int(30.6001 * e) + f
    day = int(day_float)
    rem = (day_float - day) * 24.0
    hour = int(rem)
    rem = (rem - hour) * 60.0
    minute = int(rem)
    second = int(round((rem - minute) * 60.0))
    if second >= 60:
        second -= 60
        minute += 1
    if minute >= 60:
        minute -= 60
        hour += 1
    month = e - 1 if e < 14 else e - 13
    year = c - 4716 if month > 2 else c - 4715
    base = dt.datetime(year, month, day, tzinfo=dt.timezone.utc)
    return base + dt.timedelta(hours=hour, minutes=minute, seconds=second)


def delta_t_days(year_float: float) -> float:
    """近似力学时差 ΔT = TT - UT（天），用于 1900-2100 节气精算。"""
    t = (year_float - 2000.0) / 100.0
    if 1986 <= year_float < 2005:
        u = year_float - 2000.0
        sec = 63.86 + 0.3345 * u - 0.060374 * u**2 + 0.0017275 * u**3 + 0.000651814 * u**4
    elif 2005 <= year_float <= 2050:
        u = year_float - 2000.0
        sec = 62.92 + 0.32217 * u + 0.005589 * u**2
    elif 1900 <= year_float < 1986:
        u = year_float - 1950.0
        sec = 29.07 + 0.407 * u - u**2 / 233.0 + u**3 / 2547.0
    else:
        sec = -20.0 + 32.0 * (t + 0.2) ** 2
    return sec / 86400.0


def solar_apparent_longitude(jd_ut: float) -> float:
    """Meeus 算法计算太阳视黄经（度，[0, 360)）。"""
    year_approx = 2000.0 + (jd_ut - 2451545.0) / 365.25
    jd_tt = jd_ut + delta_t_days(year_approx)
    t = (jd_tt - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0
    m = math.radians((357.52911 + 35999.05029 * t - 0.0001537 * t * t) % 360.0)
    c = (
        (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m)
        + (0.019993 - 0.000101 * t) * math.sin(2 * m)
        + 0.000289 * math.sin(3 * m)
    )
    true_lon = l0 + c
    omega = math.radians(125.04 - 1934.136 * t)
    app_lon = true_lon - 0.00569 - 0.00478 * math.sin(omega)
    return app_lon % 360.0


def equation_of_time_minutes(jd_ut: float) -> float:
    """计算均时差（分钟），用于真太阳时修正。"""
    t = (jd_ut - 2451545.0) / 36525.0
    l0 = math.radians((280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0)
    m = math.radians((357.52911 + 35999.05029 * t - 0.0001537 * t * t) % 360.0)
    e = 0.016708634 - 0.000042037 * t - 0.0000001267 * t * t
    eps = math.radians(23.439291 - 0.0130042 * t)
    y = math.tan(eps / 2.0) ** 2
    eot_rad = (
        y * math.sin(2 * l0)
        - 2 * e * math.sin(m)
        + 4 * e * y * math.sin(m) * math.cos(2 * l0)
        - 0.5 * y * y * math.sin(4 * l0)
        - 1.25 * e * e * math.sin(2 * m)
    )
    return math.degrees(eot_rad) * 4.0


def solve_solar_term_jd(target_lon: float, approx_jd: float) -> float:
    """牛顿迭代求解太阳视黄经等于 target_lon 的 JD (UT)。"""
    jd = approx_jd
    for _ in range(12):
        lon = solar_apparent_longitude(jd)
        diff = (target_lon - lon + 180.0) % 360.0 - 180.0
        if abs(diff) < 1e-7:
            break
        jd += diff / 0.98564736
    return jd


def solar_terms_for_year(year: int) -> list[tuple[float, str, int | None, dt.datetime]]:
    """返回某公历年的 24 节气（按北京时间 UTC+8 排序）。"""
    jie_map = {lon: br for lon, _, br in JIE_LON}
    # 估算每个黄经在当年大致日期：春分约 3月20日
    vernal_jd = jd_from_utc_datetime(dt.datetime(year, 3, 20, 12, 0, tzinfo=dt.timezone.utc))
    results = []
    for lon, name in SOLAR_TERMS_BY_LON:
        # 270~345 在公历年初（1-3月），0~255 在 3-12月
        offset_lon = lon if lon < 270 else lon - 360
        approx = vernal_jd + offset_lon / 360.0 * 365.2422
        jd_exact = solve_solar_term_jd(lon, approx)
        cst_dt = (utc_datetime_from_jd(jd_exact) + dt.timedelta(hours=8)).replace(tzinfo=None)
        results.append((lon, name, jie_map.get(lon), cst_dt))
    results.sort(key=lambda x: x[3])
    return results


def jie_list_around(year: int) -> list[tuple[str, int, dt.datetime]]:
    """返回前后三年内的十二节（月柱分界）列表。"""
    items = []
    for y in (year - 1, year, year + 1):
        for _, name, br_idx, t in solar_terms_for_year(y):
            if br_idx is not None:
                items.append((name, br_idx, t))
    items.sort(key=lambda x: x[2])
    return items


def gz_name(idx: int) -> str:
    idx %= 60
    return STEMS[idx % 10] + BRANCHES[idx % 12]


def gz_index(stem: str, branch: str) -> int:
    s, b = STEMS.index(stem), BRANCHES.index(branch)
    for k in range(60):
        if k % 10 == s and k % 12 == b:
            return k
    raise ValueError(f"无效干支组合: {stem}{branch}")


def day_gz_index(d: dt.date) -> int:
    """日柱 60 甲子序号（经 1990-09-09 丁丑=13、2026-12-18 丙寅=2 核验）。"""
    return (jdn_from_date(d) - 11) % 60


def xunkong(gz_idx: int) -> str:
    """根据干支序号求旬空二支。"""
    xun_start = gz_idx - (gz_idx % 10)
    k1 = (xun_start + 10) % 12
    k2 = (xun_start + 11) % 12
    return BRANCHES[k1] + BRANCHES[k2]


def nayin(gz_idx: int) -> str:
    return NAYIN_30[(gz_idx % 60) // 2]


def ten_god(day_stem: str, target_stem: str) -> str:
    """以日干为我，求目标天干的十神。"""
    d_idx, t_idx = STEMS.index(day_stem), STEMS.index(target_stem)
    same_polarity = (d_idx % 2) == (t_idx % 2)
    dw, tw = STEM_WX[day_stem], STEM_WX[target_stem]
    if dw == tw:
        return "比肩" if same_polarity else "劫财"
    if WX_GEN[dw] == tw:
        return "食神" if same_polarity else "伤官"
    if WX_CTRL[dw] == tw:
        return "偏财" if same_polarity else "正财"
    if WX_CTRL[tw] == dw:
        return "七杀" if same_polarity else "正官"
    return "偏印" if same_polarity else "正印"


def changsheng(day_stem: str, branch: str) -> str:
    b_idx = BRANCHES.index(branch)
    start = CHANGSHENG_START[day_stem]
    forward = STEMS.index(day_stem) % 2 == 0
    step = (b_idx - start) % 12 if forward else (start - b_idx) % 12
    return CHANGSHENG_NAMES[step]


def compute_bazi(
    local_dt: dt.datetime,
    gender: str | None = None,
    zi_mode: str = "zaowan_zi",
    lon: float | None = None,
) -> dict:
    """计算完整八字盘面与大运。"""
    # 真太阳时调整（输入视为北京时间 UTC+8）
    if lon is not None:
        utc_dt = (local_dt - dt.timedelta(hours=8)).replace(tzinfo=dt.timezone.utc)
        jd_ut = jd_from_utc_datetime(utc_dt)
        eot = equation_of_time_minutes(jd_ut)
        shift_min = (lon - 120.0) * 4.0 + eot
        calc_dt = local_dt + dt.timedelta(minutes=shift_min)
    else:
        shift_min = 0.0
        calc_dt = local_dt

    # 节气列表
    jies = jie_list_around(calc_dt.year)
    lichun_this = next(t for name, _, t in jies if name == "立春" and t.year == calc_dt.year)
    bazi_year = calc_dt.year if calc_dt >= lichun_this else calc_dt.year - 1
    year_gz_idx = (bazi_year - 1984) % 60
    year_stem = STEMS[year_gz_idx % 10]
    year_branch = BRANCHES[year_gz_idx % 12]

    # 月柱：找 calc_dt 之前最近的「节」和之后最近的「节」
    prev_jie = max((item for item in jies if item[2] <= calc_dt), key=lambda x: x[2])
    next_jie = min((item for item in jies if item[2] > calc_dt), key=lambda x: x[2])
    month_branch_idx = prev_jie[1]
    month_branch = BRANCHES[month_branch_idx]
    month_offset = (month_branch_idx - 2) % 12
    month_stem = STEMS[(STEMS.index(TIGER[year_stem]) + month_offset) % 10]
    month_gz_idx = gz_index(month_stem, month_branch)

    # 日柱与时柱（含晚子时三种口径）
    base_date = calc_dt.date()
    hour = calc_dt.hour
    hour_branch_idx = ((hour + 1) // 2) % 12
    hour_branch = BRANCHES[hour_branch_idx]

    is_late_zi = (hour == 23)
    if is_late_zi and zi_mode == "zi_chu":
        day_date_for_pillar = base_date + dt.timedelta(days=1)
        day_date_for_hour = day_date_for_pillar
    elif is_late_zi and zi_mode == "zaowan_zi":
        day_date_for_pillar = base_date
        day_date_for_hour = base_date + dt.timedelta(days=1)
    else:  # zi_zheng or non-23h
        day_date_for_pillar = base_date
        day_date_for_hour = base_date

    day_gz_idx = day_gz_index(day_date_for_pillar)
    day_stem = STEMS[day_gz_idx % 10]
    day_branch = BRANCHES[day_gz_idx % 12]

    hour_day_stem = STEMS[day_gz_index(day_date_for_hour) % 10]
    hour_stem = STEMS[(STEMS.index(RAT[hour_day_stem]) + hour_branch_idx) % 10]
    hour_gz_idx = gz_index(hour_stem, hour_branch)

    pillars = []
    for label, idx in [("年柱", year_gz_idx), ("月柱", month_gz_idx), ("日柱", day_gz_idx), ("时柱", hour_gz_idx)]:
        s, b = STEMS[idx % 10], BRANCHES[idx % 12]
        hidden = [{"stem": h, "ten_god": ten_god(day_stem, h), "wuxing": STEM_WX[h]} for h in HIDDEN_STEMS[b]]
        pillars.append({
            "label": label,
            "ganzhi": s + b,
            "stem": s,
            "branch": b,
            "stem_wx": STEM_WX[s],
            "branch_wx": BRANCH_WX[b],
            "ten_god": "日主" if label == "日柱" else ten_god(day_stem, s),
            "hidden": hidden,
            "nayin": nayin(idx),
            "xunkong": xunkong(idx),
            "changsheng": changsheng(day_stem, b),
        })

    # 五行计数（本柱天干 + 地支本气，另附全藏干计数）
    wx_surface = {w: 0 for w in "木火土金水"}
    wx_all_hidden = {w: 0 for w in "木火土金水"}
    for p in pillars:
        wx_surface[p["stem_wx"]] += 1
        wx_surface[p["branch_wx"]] += 1
        wx_all_hidden[p["stem_wx"]] += 1
        for h in p["hidden"]:
            wx_all_hidden[h["wuxing"]] += 1

    # 得令判别（日主五行与月令五行关系）
    dw, mw = STEM_WX[day_stem], BRANCH_WX[month_branch]
    if dw == mw:
        deling = "旺（月令同气）"
    elif WX_GEN[mw] == dw:
        deling = "相（月令生我）"
    elif WX_GEN[dw] == mw:
        deling = "休（我生月令）"
    elif WX_CTRL[dw] == mw:
        deling = "囚（我克月令）"
    else:
        deling = "死（月令克我）"

    # 通根统计（四柱地支藏干含日主同行五行）
    tonggen = [p["branch"] for p in pillars if any(h["wuxing"] == dw for h in p["hidden"])]

    # 节气边界提示（纯标准库简算与天文台精确时刻通常差数分钟，临近交节须提示复核）
    min_to_prev = (calc_dt - prev_jie[2]).total_seconds() / 60.0
    min_to_next = (next_jie[2] - calc_dt).total_seconds() / 60.0
    boundary_warning = None
    if min_to_prev <= 20:
        boundary_warning = f"距前节【{prev_jie[0]}】仅约 {min_to_prev:.0f} 分钟，跨节气边界时建议核对天文台精确交节秒数。"
    elif min_to_next <= 20:
        boundary_warning = f"距后节【{next_jie[0]}】仅约 {min_to_next:.0f} 分钟，跨节气边界时建议核对天文台精确交节秒数。"

    # 大运计算
    dayun_info = None
    if gender:
        yang_year = (year_gz_idx % 2 == 0)
        forward = yang_year == (gender == "男")  # 阳男阴女顺排
        ref_jie = next_jie[2] if forward else prev_jie[2]
        delta_hours = abs((ref_jie - calc_dt).total_seconds()) / 3600.0
        # 传统折算：3天(72小时)=1年(365.24天)，即 1天=4个月，1时辰(2h)=10天
        total_days_luck = delta_hours * (365.0 / 72.0)
        qiyun_years = int(total_days_luck // 365)
        rem_days = total_days_luck - qiyun_years * 365
        qiyun_months = int(rem_days // 30)
        qiyun_days = int(round(rem_days - qiyun_months * 30))
        qiyun_dt = calc_dt + dt.timedelta(days=total_days_luck)
        steps = []
        for i in range(1, 11):
            idx = (month_gz_idx + i) % 60 if forward else (month_gz_idx - i) % 60
            s, b = STEMS[idx % 10], BRANCHES[idx % 12]
            start_age = qiyun_years + (i - 1) * 10
            start_year = qiyun_dt.year + (i - 1) * 10
            steps.append({
                "index": i,
                "ganzhi": s + b,
                "ten_god": ten_god(day_stem, s),
                "start_age": start_age,
                "start_year": start_year,
                "changsheng": changsheng(day_stem, b),
            })
        dayun_info = {
            "direction": "顺排" if forward else "逆排",
            "ref_jie_name": next_jie[0] if forward else prev_jie[0],
            "ref_jie_time": ref_jie.strftime("%Y-%m-%d %H:%M"),
            "delta_days": round(delta_hours / 24.0, 2),
            "qiyun_text": f"{qiyun_years}岁{qiyun_months}个月{qiyun_days}天（约{qiyun_dt.year}年起运）",
            "steps": steps,
        }

    return {
        "input_time": local_dt.strftime("%Y-%m-%d %H:%M"),
        "calc_time": calc_dt.strftime("%Y-%m-%d %H:%M"),
        "true_solar_shift_min": round(shift_min, 2) if lon is not None else None,
        "zi_mode": zi_mode,
        "is_late_zi": is_late_zi,
        "prev_jie": {"name": prev_jie[0], "time": prev_jie[2].strftime("%Y-%m-%d %H:%M")},
        "next_jie": {"name": next_jie[0], "time": next_jie[2].strftime("%Y-%m-%d %H:%M")},
        "boundary_warning": boundary_warning,
        "day_master": day_stem,
        "day_master_wx": dw,
        "pillars": pillars,
        "deling": deling,
        "tonggen_branches": tonggen,
        "wx_surface": wx_surface,
        "wx_all_hidden": wx_all_hidden,
        "dayun": dayun_info,
        "tiaohou_ref": load_tiaohou_table().get((day_stem, month_branch)),
    }


def format_report(data: dict) -> str:
    lines = [
        f"输入时间：{data['input_time']}（北京时间）"
        + (f" ｜ 真太阳时：{data['calc_time']}（校正 {data['true_solar_shift_min']:+.1f} 分钟）"
           if data["true_solar_shift_min"] is not None else ""),
        f"晚子时口径：{data['zi_mode']}" + ("（当前落入23时晚子时）" if data["is_late_zi"] else ""),
        f"节气区间：前节【{data['prev_jie']['name']} {data['prev_jie']['time']}】→ 后节【{data['next_jie']['name']} {data['next_jie']['time']}】",
        *(["[边界提示] " + data["boundary_warning"]] if data.get("boundary_warning") else []),
        "",
        "| 柱位 | 干支 | 五行 | 十神 | 藏干（十神） | 纳音 | 旬空 | 长生 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for p in data["pillars"]:
        hid = "、".join(f"{h['stem']}({h['ten_god']})" for h in p["hidden"])
        lines.append(
            f"| {p['label']} | {p['ganzhi']} | {p['stem_wx']}{p['branch_wx']} | {p['ten_god']} | {hid} | {p['nayin']} | {p['xunkong']} | {p['changsheng']} |"
        )
    lines.extend([
        "",
        f"日主：{data['day_master']}（{data['day_master_wx']}） ｜ 得令：{data['deling']} ｜ 通根地支：{'、'.join(data['tonggen_branches']) or '无'}",
        "表层五行（四干四支）：" + " ".join(f"{k}{v}" for k, v in data["wx_surface"].items()),
        "含藏干五行（全盘透藏）：" + " ".join(f"{k}{v}" for k, v in data["wx_all_hidden"].items()),
    ])
    if data["dayun"]:
        dy = data["dayun"]
        lines.extend([
            "",
            f"大运（{dy['direction']}，至【{dy['ref_jie_name']} {dy['ref_jie_time']}】约 {dy['delta_days']} 天）：{dy['qiyun_text']}",
            " → ".join(f"{s['start_age']}岁({s['start_year']}) {s['ganzhi']}[{s['ten_god']}]" for s in dy["steps"]),
        ])
    th = data.get("tiaohou_ref")
    lines.append("")
    if th:
        lines.extend([
            f"调候原典直查（{th['source']}，本盘对应条目）：",
            f"- 干支月令：{th['stem']}日 · {th['month_label']} ｜ 气候：{th['climate']}",
            f"- 首选调候/用神：{th['primary']}",
            f"- 佐神与配合：{th['helper']}",
            f"- 病忌与救应：{th['taboo']}",
            f"- 原典要诀：{th['summary']}",
        ])
    else:
        lines.append("调候原典直查：未找到 references/tiaohou.md 对应条目，严禁凭记忆默写《穷通宝鉴》原文。")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="八字（四柱）纯标准库排盘脚本")
    parser.add_argument("--datetime", required=True, help="出生公历时间，格式 'YYYY-MM-DD HH:MM' 或 'YYYY-MM-DD'")
    parser.add_argument("--gender", choices=["男", "女"], help="性别（提供则排大运）")
    parser.add_argument("--zi-mode", default="zaowan_zi", choices=["zi_chu", "zaowan_zi", "zi_zheng"],
                        help="23:00-24:00晚子时口径：zi_chu子初换日 / zaowan_zi早晚子分柱(默认) / zi_zheng子正换日")
    parser.add_argument("--lon", type=float, default=None, help="出生地经度（东经正数，如上海 121.47），提供则校正真太阳时")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式")
    args = parser.parse_args()

    raw = args.datetime.strip()
    fmt = "%Y-%m-%d %H:%M" if " " in raw else "%Y-%m-%d"
    local_dt = dt.datetime.strptime(raw, fmt)
    data = compute_bazi(local_dt, gender=args.gender, zi_mode=args.zi_mode, lon=args.lon)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))


if __name__ == "__main__":
    main()
