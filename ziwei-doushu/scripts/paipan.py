#!/usr/bin/env python3
"""紫微斗数排盘（命身宫/五行局/十四主星/常用辅星/生年四化/大限）。
输入农历年月日时；闰月与子时换日口径由调用方先定，month 传有效月份。
用法: paipan.py --year-stem 乙 --year-branch 巳 --month 4 --day 11 --hour-branch 丑 --gender 女
"""
import argparse

BR = list("子丑寅卯辰巳午未申酉戌亥")
ST = list("甲乙丙丁戊己庚辛壬癸")
PALACES = ["命宫","兄弟","夫妻","子女","财帛","疾厄","迁移","交友","官禄","田宅","福德","父母"]
# 五行局: 年干组 -> 命宫地支(子..亥) -> (五行,局数)  (五虎遁+纳音合并表)
JU = {
 "甲己": "水水火火木木土土金金火火", "乙庚": "火火土土金金木木水水土土",
 "丙辛": "土土木木水水金金火火木木", "丁壬": "木木金金火火水水土土金金",
 "戊癸": "金金水水土土火火木木水水",
}
JU_NUM = {"水":2,"木":3,"金":4,"土":5,"火":6}
TIGER = {"甲":"丙","己":"丙","乙":"戊","庚":"戊","丙":"庚","辛":"庚","丁":"壬","壬":"壬","戊":"甲","癸":"甲"}
SIHUA = {  # 禄/权/科/忌 (通行表; 庚年太阴化科等流派差异见 SKILL.md)
 "甲":"廉贞 破军 武曲 太阳","乙":"天机 天梁 紫微 太阴","丙":"天同 天机 文昌 廉贞",
 "丁":"太阴 天同 天机 巨门","戊":"贪狼 太阴 右弼 天机","己":"武曲 贪狼 天梁 文曲",
 "庚":"太阳 武曲 太阴 天同","辛":"巨门 太阳 文曲 文昌","壬":"天梁 紫微 左辅 武曲",
 "癸":"破军 巨门 太阴 贪狼"}
LUCUN = dict(zip(ST, "寅卯巳午巳午申酉亥子"))
KUIYUE = {"甲":("丑","未"),"戊":("丑","未"),"庚":("丑","未"),"乙":("子","申"),"己":("子","申"),
          "丙":("亥","酉"),"丁":("亥","酉"),"壬":("卯","巳"),"癸":("卯","巳"),"辛":("午","寅")}
TIANMA = {**dict.fromkeys("寅午戌","申"), **dict.fromkeys("申子辰","寅"),
          **dict.fromkeys("巳酉丑","亥"), **dict.fromkeys("亥卯未","巳")}

def ziwei_pos(ju, day):
    c = (-day) % ju
    q = (day + c) // ju
    pos = 2 + (q - 1) + (-c if c % 2 else c)   # 寅起数商数; 补数奇退偶进
    return pos % 12

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--year-stem", required=True, choices=ST)
    a.add_argument("--year-branch", choices=BR)
    a.add_argument("--month", type=int, required=True)   # 农历有效月 1-12
    a.add_argument("--day", type=int, required=True)     # 农历日 1-30
    a.add_argument("--hour-branch", required=True, choices=BR)
    a.add_argument("--gender", choices=["男","女"])
    x = a.parse_args()
    assert 1 <= x.month <= 12 and 1 <= x.day <= 30
    h = BR.index(x.hour_branch)
    month_palace = (2 + x.month - 1) % 12
    ming = (month_palace - h) % 12
    shen = (month_palace + h) % 12
    group = next(k for k in JU if x.year_stem in k)
    wuxing = JU[group][ming]; ju = JU_NUM[wuxing]
    yin_stem = ST[(ST.index(TIGER[x.year_stem]) + (ming - 2) % 12) % 10]
    zw = ziwei_pos(ju, x.day)
    tf = (4 - zw) % 12  # 天府: 寅申轴镜像, 非对宫
    stars = {}
    for name, off in [("紫微",0),("天机",-1),("太阳",-3),("武曲",-4),("天同",-5),("廉贞",-8)]:
        stars.setdefault((zw + off) % 12, []).append(name)
    for name, off in [("天府",0),("太阴",1),("贪狼",2),("巨门",3),("天相",4),("天梁",5),("七杀",6),("破军",10)]:
        stars.setdefault((tf + off) % 12, []).append(name)
    aux = {}
    def put(name, idx): aux.setdefault(idx % 12, []).append(name)
    put("左辅", 4 + x.month - 1); put("右弼", 10 - (x.month - 1))
    put("文昌", 10 - h); put("文曲", 4 + h); put("地空", 11 - h); put("地劫", 11 + h)
    lu = BR.index(LUCUN[x.year_stem]); put("禄存", lu); put("擎羊", lu + 1); put("陀罗", lu - 1)
    kui, yue = KUIYUE[x.year_stem]; put("天魁", BR.index(kui)); put("天钺", BR.index(yue))
    if x.year_branch: put("天马", BR.index(TIANMA[x.year_branch]))
    sihua = dict(zip(["化禄","化权","化科","化忌"], SIHUA[x.year_stem].split()))
    print(f"命宫 {BR[ming]}（{yin_stem}{BR[ming]}） 身宫 {BR[shen]} {wuxing}{ju}局 紫微{BR[zw]} 天府{BR[tf]}")
    for i, palace in enumerate(PALACES):
        b = (ming - i) % 12
        stem = ST[(ST.index(TIGER[x.year_stem]) + (b - 2) % 12) % 10]
        marks = [f"{s}{k}" for k, s in sihua.items() if s in stars.get(b, []) + aux.get(b, [])]
        print(f"{palace:4s} {stem}{BR[b]}  主星:{'、'.join(stars.get(b,['—']))}  辅星:{'、'.join(aux.get(b,['—']))}"
              + (f"  四化:{'、'.join(marks)}" if marks else "") + ("  ←身宫" if b == shen else ""))
    if x.gender:
        yang_year = ST.index(x.year_stem) % 2 == 0
        forward = yang_year == (x.gender == "男")  # 阳男阴女顺行
        seq = [PALACES[(-( (1 if forward else -1) * i)) % 12] for i in range(12)]
        print("大限（虚岁）:", " → ".join(f"{ju+10*i}-{ju+10*i+9} {p}" for i, p in enumerate(seq)))

if __name__ == "__main__":
    main()
