#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""★Task514 换代 sweep（留档重放）—— BuildTag 代际锚顺延（Task513 → Task514）。

本轮 = 主页/下载页横屏灵动岛安全区修复：
  ① ZL2HomeViewController 双栏横向约束（左右停靠）改挂 safeAreaLayoutGuide；
  ② ZL2DownloadViewController 左轨 leading / 内容区 trailing 改挂 safe 边缘，
     避让横屏侧边灵动岛/刘海；portrait 与既有布局零回归。

换代日期取 2026-12-17（全形字面量含日期 = 各代门残留扫描天然按代隔离）。
BuildTag 与 git log max Task 严格等号。

历代门翻转向仅限 BuildTag/PROVENANCE 代：
  ① 全形 `Task513 · 2026-12-17` → `Task514 · 2026-12-17`
  ② 前缀形态 `ame415_buildTag = @"Task513 · ` → `@"Task514 · `
  ③ selftest 翻代 mutation 锚 `replace('Task513 · '` → `replace('Task514 · '`
  ④ 双引号前缀形态 `replace("Task513 · ", "Task512 · ")` → `replace("Task514 · ", "Task513 · ")`
禁扫面：worklog.md / worklog-archive.md、历代 *_anchor_sweep.py、
libMobileGL.PROVENANCE.md（Task514 代条目追加落盘非 sweep）、
task514_anchor_sweep.py（本轮本体）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FILES_TAG = [
    "Natives/BuildTag.h",
    "scripts/ame468_selfcheck.py",
    "scripts/task451_selfcheck.py", "scripts/task452_selfcheck.py",
    "scripts/task457_selfcheck.py", "scripts/task461_selfcheck.py",
    "scripts/task462_selfcheck.py", "scripts/task464_selfcheck.py",
    "scripts/task465_selfcheck.py", "scripts/task466_selfcheck.py",
    "scripts/task467_selfcheck.py", "scripts/task471_selfcheck.py",
    "scripts/task473_selfcheck.py", "scripts/task475_selfcheck.py",
    "scripts/task476_selfcheck.py", "scripts/task477_selfcheck.py",
    "scripts/task478_selfcheck.py", "scripts/task479_selfcheck.py",
    "scripts/task480_selfcheck.py", "scripts/task482_selfcheck.py",
    "scripts/task484_selfcheck.py", "scripts/task485_selfcheck.py",
    "scripts/task486_selfcheck.py", "scripts/task487_selfcheck.py",
    "scripts/task488_selfcheck.py", "scripts/task489_selfcheck.py",
    "scripts/task490_selfcheck.py", "scripts/task491_selfcheck.py",
    "scripts/task492_selfcheck.py", "scripts/task493_selfcheck.py",
    "scripts/task494_selfcheck.py", "scripts/task498_mobilegl_builtin_swap.py",
    "scripts/task498_selfcheck.py",
    "scripts/task500_selfcheck.py",
    "scripts/task501_selfcheck.py",
    "scripts/task502_selfcheck.py",
    "scripts/task503_selfcheck.py",
    "scripts/task504_selfcheck.py",
    "scripts/task506_selfcheck.py",
    "scripts/task507_selfcheck.py",
    "scripts/task508_selfcheck.py",
    "scripts/task509_selfcheck.py",
    "scripts/task510_selfcheck.py",
    "scripts/task511_selfcheck.py",
    "scripts/task512_selfcheck.py",
]
PAIRS_TAG = [
    ("Task513 · 2026-12-17", "Task514 · 2026-12-17"),
    ('ame415_buildTag = @"Task513 · ', 'ame415_buildTag = @"Task514 · '),
    ("replace('Task513 · '", "replace('Task514 · '"),
    ('replace("Task513 · ", "Task512 · ")', 'replace("Task514 · ", "Task513 · ")'),
]


def sweep(paths, pairs):
    for rel in paths:
        p = ROOT / rel
        if not p.exists():
            print(f"  MISSING {rel}")
            continue
        t = p.read_text(encoding="utf-8")
        orig = t
        for old, new in pairs:
            t = t.replace(old, new)
        if t != orig:
            p.write_text(t, encoding="utf-8")
            print(f"  swept {rel}")
        else:
            print(f"  no-op {rel}")


def main():
    print("── BuildTag 代际锚顺延（Task513 → Task514）──")
    sweep(FILES_TAG, PAIRS_TAG)
    resid = []
    for rel in FILES_TAG:
        p = ROOT / rel
        if p.exists() and "Task513 · 2026-12-17" in p.read_text(encoding="utf-8"):
            resid.append(rel)
    if resid:
        print(f"  [FAIL] 旧代残留: {resid}")
        return 1
    print("  residual-zero OK（全形旧代残留 = 0）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
