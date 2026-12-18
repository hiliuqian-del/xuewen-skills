#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Xuewen Skills 仓库质检脚本（纯标准库）。

检查项：
1. 11 个技能目录均存在 SKILL.md，且 YAML frontmatter 的 name == 目录名。
2. description 为非空单行字段（兼容 DSH publish-skills.ps1 / Claude Code / Antigravity）。
3. SKILL.md 中所有相对链接（./references/*, ./scripts/*, ../<skill>/SKILL.md）均指向真实文件。
4. 每个技能目录下 references/ 与 scripts/ 中的文件均被对应 SKILL.md 显式索引（无孤立文档）。
5. 所有 scripts/*.py 语法编译通过，且包含 Windows stdout UTF-8 防乱码配置。
"""
from __future__ import annotations

import pathlib
import py_compile
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPECTED_SKILLS = [
    "bazi", "guiguzi", "houhei", "kanyu", "liuyao",
    "meihua", "qimen", "sunzi-bingfa", "xinlixue", "zhouyi", "ziwei-doushu",
]
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_frontmatter(text: str) -> dict[str, str] | None:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return None
    end = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end < 0:
        return None
    fm: dict[str, str] = {}
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z][\w-]*)\s*:\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm


def main() -> int:
    errors: list[str] = []
    checked_scripts = 0

    for name in EXPECTED_SKILLS:
        sdir = ROOT / name
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"[{name}] 缺少 SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8")
        fm = parse_frontmatter(text)
        if not fm:
            errors.append(f"[{name}] frontmatter 解析失败")
        else:
            if fm.get("name") != name:
                errors.append(f"[{name}] frontmatter name={fm.get('name')!r} 与目录名不一致")
            desc = fm.get("description", "")
            if not desc or desc in (">-", "|", ">", "|-"):
                errors.append(f"[{name}] description 必须为非空单行文本（兼容 DSH 技能解析器）")

        linked_rel_paths: set[pathlib.Path] = set()
        for raw_target in LINK_RE.findall(text):
            if raw_target.startswith(("http://", "https://", "#")):
                continue
            target_path = (sdir / raw_target).resolve()
            if not target_path.exists():
                errors.append(f"[{name}] 断链: {raw_target}")
            else:
                linked_rel_paths.add(target_path)

        for sub in ("references", "scripts"):
            sub_dir = sdir / sub
            if not sub_dir.is_dir():
                continue
            for f in sorted(sub_dir.iterdir()):
                if f.is_file() and f.name != "__pycache__":
                    if f.resolve() not in linked_rel_paths:
                        errors.append(f"[{name}] SKILL.md 未索引文件: {sub}/{f.name}")
                    if sub == "scripts" and f.suffix == ".py":
                        checked_scripts += 1
                        try:
                            py_compile.compile(str(f), doraise=True)
                        except py_compile.PyCompileError as exc:
                            errors.append(f"[{name}] 脚本编译失败 {f.name}: {exc}")
                        src = f.read_text(encoding="utf-8")
                        if "reconfigure" not in src:
                            errors.append(f"[{name}] 脚本 {f.name} 缺少 Windows stdout UTF-8 reconfigure")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors):")
        for e in errors:
            print(" -", e)
        return 1

    print(f"VALIDATION OK: {len(EXPECTED_SKILLS)} skills, {checked_scripts} scripts verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
