#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Xuewen Skills 确定性排盘脚本回归测试（纯标准库 unittest）。"""
from __future__ import annotations

import datetime as dt
import importlib.util
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_module(mod_name: str, rel_path: str):
    path = ROOT / rel_path
    spec = importlib.util.spec_from_file_location(mod_name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bazi_mod = load_module("bazi_paipan", "bazi/scripts/paipan.py")
ziwei_mod = load_module("ziwei_paipan", "ziwei-doushu/scripts/paipan.py")
zhouyi_mod = load_module("zhouyi_qigua", "zhouyi/scripts/qigua.py")
liuyao_mod = load_module("liuyao_paipan", "liuyao/scripts/paipan.py")
meihua_mod = load_module("meihua_qigua", "meihua/scripts/qigua.py")
qimen_mod = load_module("qimen_paipan", "qimen/scripts/paipan.py")
kanyu_mod = load_module("kanyu_paipan", "kanyu/scripts/paipan.py")


class TestBazi(unittest.TestCase):
    def test_known_dates(self):
        r1 = bazi_mod.compute_bazi(dt.datetime(1990, 9, 9, 10, 0), gender="男")
        self.assertEqual([p["ganzhi"] for p in r1["pillars"]], ["庚午", "乙酉", "丁丑", "乙巳"])
        self.assertEqual(r1["dayun"]["direction"], "顺排")

        r2 = bazi_mod.compute_bazi(dt.datetime(2026, 12, 18, 15, 50), gender="女")
        self.assertEqual([p["ganzhi"] for p in r2["pillars"]], ["丙午", "庚子", "丙寅", "丙申"])
        self.assertEqual(r2["dayun"]["direction"], "逆排")

    def test_zi_modes(self):
        t = dt.datetime(2026, 12, 18, 23, 30)
        z_chu = bazi_mod.compute_bazi(t, zi_mode="zi_chu")
        z_wan = bazi_mod.compute_bazi(t, zi_mode="zaowan_zi")
        z_zheng = bazi_mod.compute_bazi(t, zi_mode="zi_zheng")
        # 2026-12-18 为丙寅日，2026-12-19 为丁卯日
        self.assertEqual(z_chu["pillars"][2]["ganzhi"], "丁卯")
        self.assertEqual(z_chu["pillars"][3]["ganzhi"], "庚子")
        self.assertEqual(z_wan["pillars"][2]["ganzhi"], "丙寅")
        self.assertEqual(z_wan["pillars"][3]["ganzhi"], "庚子")
        self.assertEqual(z_zheng["pillars"][2]["ganzhi"], "丙寅")
        self.assertEqual(z_zheng["pillars"][3]["ganzhi"], "戊子")

    def test_boundary_warning(self):
        r = bazi_mod.compute_bazi(dt.datetime(2026, 2, 4, 4, 1))
        self.assertIsNotNone(r["boundary_warning"])

    def test_tiaohou_full_120_coverage_and_output(self):
        tbl = bazi_mod.load_tiaohou_table()
        self.assertEqual(len(tbl), 120)
        for st in bazi_mod.STEMS:
            for br in bazi_mod.BRANCHES:
                self.assertIn((st, br), tbl)
        r = bazi_mod.compute_bazi(dt.datetime(1990, 9, 9, 10, 0), gender="男")
        self.assertIsNotNone(r["tiaohou_ref"])
        self.assertEqual(r["tiaohou_ref"]["stem"], "丁")
        rep = bazi_mod.format_report(r)
        self.assertIn("调候原典直查", rep)
        self.assertIn("《穷通宝鉴》", rep)


class TestZiwei(unittest.TestCase):
    def test_ziwei_pos_against_reference_table(self):
        md = (ROOT / "ziwei-doushu/references/paipan.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\|(\d+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|([^|]+)\|$", md, re.M)
        self.assertEqual(len(rows), 30)
        ju_list = [2, 3, 4, 5, 6]
        for day_s, *branches in rows:
            day = int(day_s)
            for ju, expected_br in zip(ju_list, branches):
                got_br = ziwei_mod.BR[ziwei_mod.ziwei_pos(ju, day)]
                self.assertEqual(got_br, expected_br.strip(), f"day={day} ju={ju}")

    def test_known_chart_and_schools(self):
        r = ziwei_mod.compute_ziwei("乙", 4, 11, "丑", year_branch="巳", gender="女")
        self.assertEqual(r["ming"], "庚辰")
        self.assertEqual(r["shen_branch"], "午")
        self.assertEqual(r["wuxing_ju"], "金4局")
        self.assertEqual(r["ziwei_branch"], "卯")
        self.assertEqual(r["tianfu_branch"], "丑")
        self.assertEqual(r["sihua_year"]["化科"], "紫微")
        self.assertTrue(any("火星" in p["aux_stars"] for p in r["palaces"]))

        r_qs = ziwei_mod.compute_ziwei("庚", 4, 11, "丑", sihua_school="quanshu")
        self.assertEqual(r_qs["sihua_year"]["化科"], "天同")
        self.assertEqual(r_qs["sihua_year"]["化忌"], "天相")


class TestZhouyi(unittest.TestCase):
    def test_coin_jiji_to_sui(self):
        # 7,8,9,6,7,8 -> 1,0,1,0,1,0 (坎上离下 既济), 动3/4 -> 变 随(兑上震下)
        bits = [1, 0, 1, 0, 1, 0]
        r = zhouyi_mod.analyze(bits, [3, 4], "金钱卦")
        self.assertEqual(r["ben_gua"]["name"], "既济")
        self.assertEqual(r["bian_gua"]["name"], "随")
        self.assertEqual(r["hu_gua"]["name"], "未济")
        self.assertEqual(r["cuo_gua"]["name"], "未济")
        self.assertEqual(r["zong_gua"]["name"], "未济")

    def test_daxiang_and_yuanzhu_64_coverage(self):
        dx = zhouyi_mod.load_daxiang_table()
        yz = zhouyi_mod.load_yuanzhu_table()
        self.assertEqual(len(dx), 64)
        self.assertEqual(len(yz), 64)
        for i in range(1, 65):
            self.assertIn(i, dx)
            self.assertIn(i, yz)
        r = zhouyi_mod.analyze([1, 0, 1, 0, 1, 0], [3, 4], "test")
        self.assertIn("水在火上", r["ben_gua"]["daxiang"]["text"])
        self.assertIn("泽中有雷", r["bian_gua"]["daxiang"]["text"])
        rep = zhouyi_mod.format_report(r)
        self.assertIn("原典直查", rep)
        self.assertIn("《大象》", rep)


class TestLiuyao(unittest.TestCase):
    def test_all_64_palace_coverage(self):
        self.assertEqual(len(liuyao_mod.PALACE_META), 64)
        self.assertEqual(len(liuyao_mod.PAIR_TO_HEX), 64)

    def test_jiji_najia_and_bian_liuqin(self):
        bits = (1, 0, 1, 0, 1, 0)
        r = liuyao_mod.compute_liuyao(bits, [3, 4], month_branch="子", day_stem="丙", day_branch="寅")
        self.assertEqual(r["hexagram"], "既济")
        self.assertEqual(r["shi"], 3)
        self.assertEqual(r["ying"], 6)
        self.assertEqual(r["missing_liuqin"], ["妻财"])
        line3 = next(l for l in r["lines"] if l["pos"] == 3)
        self.assertEqual(line3["fushen"]["liuqin"], "妻财")
        # 随卦三爻为庚辰土，相对坎宫(水)必须为官鬼（土克水）
        self.assertTrue(line3["bian"]["text"].startswith("官鬼 庚辰土"))
        self.assertIn("回头克", line3["bian"]["notes"])


class TestMeihua(unittest.TestCase):
    def test_tiyong_split(self):
        # 乾上坤下 否 (0,0,0,1,1,1), 动第2爻 -> 体=上乾(金), 用=下坤(土), 土生金=用卦生体
        r = meihua_mod.analyze([0, 0, 0, 1, 1, 1], 2, "test", "秋")
        self.assertEqual(r["ti"]["name"], "乾")
        self.assertEqual(r["yong"]["name"], "坤")
        self.assertIn("用卦生体", r["relations"]["ben_ti_yong"])
        self.assertIn("当旺", r["ti_season"])


class TestQimen(unittest.TestCase):
    def test_known_chart_and_invariants(self):
        info = qimen_mod.derive_pillars_and_ju(dt.datetime(2026, 12, 18, 15, 50))
        self.assertEqual(info["dun"], "阴")
        self.assertEqual(info["ju"], 4)
        r = qimen_mod.compute_qimen(
            info["day_stem"], info["day_branch"],
            info["hour_stem"], info["hour_branch"],
            info["dun"], info["ju"],
        )
        self.assertEqual(r["zhifu_palace"], 6)
        self.assertEqual(r["zhishi_palace"], 8)
        outer = [r["palaces"][p] for p in qimen_mod.RING]
        self.assertEqual(len({c["star"] for c in outer}), 8)
        self.assertEqual(len({c["door"] for c in outer}), 8)
        self.assertEqual(len({c["shen"] for c in outer}), 8)

    def test_wubuyu(self):
        r = qimen_mod.compute_qimen("甲", "子", "庚", "午", "阳", 1)
        self.assertIn("五不遇时", r["global_flags"])

    def test_keying_full_81_coverage_and_star_qi(self):
        tbl = qimen_mod.load_keying_table()
        self.assertEqual(len(tbl), 81)
        stems9 = list("戊己庚辛壬癸乙丙丁")
        for h in stems9:
            for e in stems9:
                self.assertIn((h, e), tbl)
        self.assertEqual(qimen_mod.star_month_qi("天蓬", "寅"), "旺")
        self.assertEqual(qimen_mod.star_month_qi("天蓬", "亥"), "相")
        self.assertEqual(qimen_mod.star_month_qi("天蓬", "午"), "休")
        self.assertEqual(qimen_mod.star_month_qi("天蓬", "辰"), "囚")
        self.assertEqual(qimen_mod.star_month_qi("天蓬", "申"), "废")
        r = qimen_mod.compute_qimen("丙", "寅", "丙", "申", "阴", 4, month_branch="子")
        rep = qimen_mod.format_report(r)
        self.assertIn("克应原典直查", rep)
        for p in qimen_mod.RING:
            self.assertTrue(len(r["palaces"][p]["keying"]) >= 1)
            self.assertIn(r["palaces"][p]["star_qi"], ("旺", "相", "休", "囚", "废"))


class TestKanyu(unittest.TestCase):
    def test_bazhai_symmetry_and_minggua(self):
        for g1, row in kanyu_mod.BAZHAI_TABLE.items():
            self.assertEqual(len(set(row.values())), 8)
            for g2, star in row.items():
                self.assertEqual(star, kanyu_mod.BAZHAI_TABLE[g2][g1])

        self.assertEqual(kanyu_mod.personal_minggua(1990, "男")["gua"], "坎")
        self.assertEqual(kanyu_mod.personal_minggua(1990, "女")["gua"], "艮")
        self.assertEqual(kanyu_mod.personal_minggua(2000, "男")["gua"], "离")
        self.assertEqual(kanyu_mod.personal_minggua(2000, "女")["gua"], "乾")

    def test_xuankong_patterns(self):
        r_zuo = kanyu_mod.compute_xuankong(9, "子", None)
        self.assertIn("双星会坐", r_zuo["pattern"])
        r_xiang = kanyu_mod.compute_xuankong(9, "午", None)
        self.assertIn("双星会向", r_xiang["pattern"])
        r_wang = kanyu_mod.compute_xuankong(8, "乾", None)
        self.assertIn("旺山旺向", r_wang["pattern"])
        r_shang = kanyu_mod.compute_xuankong(8, "艮", None)
        self.assertIn("上山下水", r_shang["pattern"])


if __name__ == "__main__":
    unittest.main()
