#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""紫微斗数排盘（命身宫/五行局/十四主星+庙旺/辅星+火铃/四化流派/空宫借星/大限+大限四化）。

输入农历年月日时；闰月与子时换日口径由调用方先定，month 传有效月份。
用法:
  python paipan.py --year-stem 乙 --year-branch 巳 --month 4 --day 11 --hour-branch 丑 --gender 女
  python paipan.py --year-stem 乙 --year-branch 巳 --month 4 --day 11 --hour-branch 丑 --gender 女 --huoling forward --sihua-school tongxing --json
"""
from __future__ import annotations

import argparse
import json
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BR = list("子丑寅卯辰巳午未申酉戌亥")
ST = list("甲乙丙丁戊己庚辛壬癸")
PALACES = ["命宫", "兄弟", "夫妻", "子女", "财帛", "疾厄", "迁移", "交友", "官禄", "田宅", "福德", "父母"]

# 五行局: 年干组 -> 命宫地支(子..亥) -> (五行,局数)
JU = {
    "甲己": "水水火火木木土土金金火火",
    "乙庚": "火火土土金金木木水水土土",
    "丙辛": "土土木木水水金金火火木木",
    "丁壬": "木木金金火火水水土土金金",
    "戊癸": "金金水水土土火火木木水水",
}
JU_NUM = {"水": 2, "木": 3, "金": 4, "土": 5, "火": 6}
TIGER = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚",
         "辛": "庚", "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}

# 四化流派（禄/权/科/忌）
SIHUA_SCHOOLS = {
    "tongxing": {
        "label": "通行口径（庚：阳武阴同）",
        "table": {
            "甲": "廉贞 破军 武曲 太阳", "乙": "天机 天梁 紫微 太阴", "丙": "天同 天机 文昌 廉贞",
            "丁": "太阴 天同 天机 巨门", "戊": "贪狼 太阴 右弼 天机", "己": "武曲 贪狼 天梁 文曲",
            "庚": "太阳 武曲 太阴 天同", "辛": "巨门 太阳 文曲 文昌", "壬": "天梁 紫微 左辅 武曲",
            "癸": "破军 巨门 太阴 贪狼",
        },
    },
    "quanshu": {
        "label": "全书常见口径（戊：贪阴阳机，庚：阳武同相，壬：梁紫府武）",
        "table": {
            "甲": "廉贞 破军 武曲 太阳", "乙": "天机 天梁 紫微 太阴", "丙": "天同 天机 文昌 廉贞",
            "丁": "太阴 天同 天机 巨门", "戊": "贪狼 太阴 太阳 天机", "己": "武曲 贪狼 天梁 文曲",
            "庚": "太阳 武曲 天同 天相", "辛": "巨门 太阳 文曲 文昌", "壬": "天梁 紫微 天府 武曲",
            "癸": "破军 巨门 太阴 贪狼",
        },
    },
}

# 十四主星庙旺利陷（按子..亥顺序）
BRIGHTNESS = {
    "紫微": "平庙旺旺得旺庙庙旺旺得旺",
    "天机": "庙陷得旺利平庙陷得旺利平",
    "太阳": "陷不旺庙旺旺庙得得平不陷",
    "武曲": "旺庙得利庙平旺庙得利庙平",
    "天同": "旺不利平平庙陷不旺平平庙",
    "廉贞": "平利庙平利陷平利庙平利陷",
    "天府": "庙庙庙得庙得旺庙得旺庙得",
    "太阴": "庙庙旺陷平陷陷不利旺旺庙",
    "贪狼": "旺庙平利庙陷旺庙平利庙陷",
    "巨门": "旺不庙庙平平旺陷庙庙平旺",
    "天相": "庙庙庙陷得得庙得庙陷得得",
    "天梁": "庙旺庙庙旺陷庙旺陷得旺陷",
    "七杀": "旺庙庙旺得平旺庙庙平旺平",
    "破军": "庙旺得陷旺平庙旺得陷旺平",
}

LUCUN = dict(zip(ST, "寅卯巳午巳午申酉亥子"))
KUIYUE = {
    "甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"),
    "乙": ("子", "申"), "己": ("子", "申"),
    "丙": ("亥", "酉"), "丁": ("亥", "酉"),
    "壬": ("卯", "巳"), "癸": ("卯", "巳"), "辛": ("午", "寅"),
}
TIANMA = {
    **dict.fromkeys("寅午戌", "申"),
    **dict.fromkeys("申子辰", "寅"),
    **dict.fromkeys("巳酉丑", "亥"),
    **dict.fromkeys("亥卯未", "巳"),
}
# 火星/铃星起宫（寅午戌、申子辰、巳酉丑、亥卯未）
HUOLING_BASE = {
    **dict.fromkeys("申子辰", ("寅", "戌")),
    **dict.fromkeys("寅午戌", ("丑", "卯")),
    **dict.fromkeys("巳酉丑", ("卯", "戌")),
    **dict.fromkeys("亥卯未", ("酉", "戌")),
}


def ziwei_pos(ju: int, day: int) -> int:
    c = (-day) % ju
    q = (day + c) // ju
    pos = 2 + (q - 1) + (-c if c % 2 else c)
    return pos % 12


def compute_ziwei(
    year_stem: str,
    month: int,
    day: int,
    hour_branch: str,
    year_branch: str | None = None,
    gender: str | None = None,
    sihua_school: str = "tongxing",
    huoling: str = "forward",
) -> dict:
    assert 1 <= month <= 12 and 1 <= day <= 30, "month 须 1-12，day 须 1-30"
    h = BR.index(hour_branch)
    month_palace = (2 + month - 1) % 12
    ming = (month_palace - h) % 12
    shen = (month_palace + h) % 12
    group = next(k for k in JU if year_stem in k)
    wuxing = JU[group][ming]
    ju = JU_NUM[wuxing]
    zw = ziwei_pos(ju, day)
    tf = (4 - zw) % 12  # 天府：寅申轴镜像，非对宫

    stars: dict[int, list[str]] = {}
    for name, off in [("紫微", 0), ("天机", -1), ("太阳", -3), ("武曲", -4), ("天同", -5), ("廉贞", -8)]:
        stars.setdefault((zw + off) % 12, []).append(name)
    for name, off in [("天府", 0), ("太阴", 1), ("贪狼", 2), ("巨门", 3), ("天相", 4), ("天梁", 5), ("七杀", 6), ("破军", 10)]:
        stars.setdefault((tf + off) % 12, []).append(name)

    aux: dict[int, list[str]] = {}

    def put(name: str, idx: int) -> None:
        aux.setdefault(idx % 12, []).append(name)

    put("左辅", 4 + month - 1)
    put("右弼", 10 - (month - 1))
    put("文昌", 10 - h)
    put("文曲", 4 + h)
    put("地空", 11 - h)
    put("地劫", 11 + h)
    lu = BR.index(LUCUN[year_stem])
    put("禄存", lu)
    put("擎羊", lu + 1)
    put("陀罗", lu - 1)
    kui, yue = KUIYUE[year_stem]
    put("天魁", BR.index(kui))
    put("天钺", BR.index(yue))
    if year_branch:
        put("天马", BR.index(TIANMA[year_branch]))
        if huoling != "none":
            huo_b, ling_b = HUOLING_BASE[year_branch]
            huo_idx, ling_idx = BR.index(huo_b), BR.index(ling_b)
            if huoling == "yin_yang" and gender:
                yang_year = ST.index(year_stem) % 2 == 0
                fwd = yang_year == (gender == "男")
                step = h if fwd else -h
            else:
                step = h
            put("火星", huo_idx + step)
            put("铃星", ling_idx + step)

    school_cfg = SIHUA_SCHOOLS[sihua_school]
    sihua = dict(zip(["化禄", "化权", "化科", "化忌"], school_cfg["table"][year_stem].split()))

    palaces_out = []
    for i, palace in enumerate(PALACES):
        b = (ming - i) % 12
        stem = ST[(ST.index(TIGER[year_stem]) + (b - 2) % 12) % 10]
        main_list = stars.get(b, [])
        main_with_bright = [f"{s}({BRIGHTNESS[s][b]})" for s in main_list]
        opp_b = (b + 6) % 12
        opp_stars = [f"{s}({BRIGHTNESS[s][opp_b]})" for s in stars.get(opp_b, [])] if not main_list else []
        aux_list = aux.get(b, [])
        marks = [f"{s}{k}" for k, s in sihua.items() if s in main_list + aux_list]
        palaces_out.append({
            "palace": palace,
            "stem_branch": f"{stem}{BR[b]}",
            "branch": BR[b],
            "main_stars": main_with_bright,
            "borrowed_from_opposite": {"branch": BR[opp_b], "stars": opp_stars} if opp_stars else None,
            "aux_stars": aux_list,
            "sihua": marks,
            "is_shen": (b == shen),
        })

    daxian_out = None
    if gender:
        yang_year = ST.index(year_stem) % 2 == 0
        forward = yang_year == (gender == "男")
        daxian_out = []
        for i in range(12):
            p_idx = (-((1 if forward else -1) * i)) % 12
            b = (ming - p_idx) % 12
            stem = ST[(ST.index(TIGER[year_stem]) + (b - 2) % 12) % 10]
            dx_sihua = dict(zip(["禄", "权", "科", "忌"], school_cfg["table"][stem].split()))
            daxian_out.append({
                "age_range": f"{ju + 10 * i}-{ju + 10 * i + 9}",
                "palace": PALACES[p_idx],
                "stem_branch": f"{stem}{BR[b]}",
                "sihua": dx_sihua,
            })

    return {
        "ming": f"{palaces_out[0]['stem_branch']}",
        "shen_branch": BR[shen],
        "wuxing_ju": f"{wuxing}{ju}局",
        "ziwei_branch": BR[zw],
        "tianfu_branch": BR[tf],
        "sihua_school": school_cfg["label"],
        "sihua_year": sihua,
        "huoling_mode": huoling if year_branch else "skipped(缺年支)",
        "palaces": palaces_out,
        "daxian": daxian_out,
    }


def format_text(data: dict) -> str:
    lines = [
        f"命宫 {data['ming']} ｜ 身宫 {data['shen_branch']} ｜ {data['wuxing_ju']} ｜ 紫微{data['ziwei_branch']} 天府{data['tianfu_branch']}",
        f"四化口径：{data['sihua_school']} ｜ 火铃口径：{data['huoling_mode']}",
        "",
    ]
    for p in data["palaces"]:
        main_str = "、".join(p["main_stars"]) if p["main_stars"] else f"空宫（借对宫{p['borrowed_from_opposite']['branch']}：{'、'.join(p['borrowed_from_opposite']['stars'])}）"
        aux_str = "、".join(p["aux_stars"]) if p["aux_stars"] else "—"
        sh_str = f"  四化:{'、'.join(p['sihua'])}" if p["sihua"] else ""
        shen_str = "  ←身宫" if p["is_shen"] else ""
        lines.append(f"{p['palace']:4s} {p['stem_branch']}  主星:{main_str}  辅星:{aux_str}{sh_str}{shen_str}")
    if data["daxian"]:
        lines.append("")
        lines.append("大限（虚岁，附大限宫干四化）：")
        for d in data["daxian"]:
            sh = " ".join(f"{k}:{v}" for k, v in d["sihua"].items())
            lines.append(f"  {d['age_range']:6s} {d['palace']:4s}({d['stem_branch']})  [{sh}]")
    return "\n".join(lines)


def main() -> None:
    a = argparse.ArgumentParser(description="紫微斗数纯标准库排盘脚本")
    a.add_argument("--year-stem", required=True, choices=ST)
    a.add_argument("--year-branch", choices=BR)
    a.add_argument("--month", type=int, required=True, help="农历有效月 1-12")
    a.add_argument("--day", type=int, required=True, help="农历日 1-30")
    a.add_argument("--hour-branch", required=True, choices=BR)
    a.add_argument("--gender", choices=["男", "女"])
    a.add_argument("--sihua-school", default="tongxing", choices=list(SIHUA_SCHOOLS),
                   help="四化流派：tongxing(默认，庚阳武阴同) / quanshu(庚阳武同相)")
    a.add_argument("--huoling", default="forward", choices=["forward", "yin_yang", "none"],
                   help="火铃安法（须提供年支）：forward全顺(默认) / yin_yang阳顺阴逆 / none不排")
    a.add_argument("--json", action="store_true", help="输出 JSON")
    x = a.parse_args()
    data = compute_ziwei(
        year_stem=x.year_stem,
        month=x.month,
        day=x.day,
        hour_branch=x.hour_branch,
        year_branch=x.year_branch,
        gender=x.gender,
        sihua_school=x.sihua_school,
        huoling=x.huoling,
    )
    if x.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_text(data))


if __name__ == "__main__":
    main()
