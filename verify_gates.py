# -*- coding: utf-8 -*-
"""verify_gates.py — per-AC verification gates (pytest-subset mode).

每条 AC 跑一个聚焦 pytest 子集，报告真实 pytest summary 行；exit 0 仅当全过。
GATES 表按本单验收标准填（AC 描述 -> 测试节点名列表）。
"""
from __future__ import annotations

import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PY = sys.executable
GATES = [
    (
        "AC1: alembic upgrade head / downgrade -1 均成功，alembic check 无新增操作",
        [
            "tests/test_migrations.py::test_upgrade_head_creates_all_four_tables",
            "tests/test_migrations.py::test_alembic_check_reports_no_new_operations",
            "tests/test_migrations.py::test_downgrade_removes_all_four_tables",
        ],
    ),
    (
        "AC2: 8 种 block_type 各有一条校验通过、一条校验失败的测试用例",
        ["tests/test_blocks.py::test_valid_payload_passes", "tests/test_blocks.py::test_invalid_payload_fails"],
    ),
    (
        "AC3: alt_text 为空的媒体记录写入被拒绝（测试通过）",
        [
            "tests/test_constraints.py::test_media_alt_text_null_rejected",
            "tests/test_constraints.py::test_media_alt_text_empty_string_rejected",
            "tests/test_constraints.py::test_media_alt_text_valid_passes_and_caption_optional",
        ],
    ),
    (
        "AC4: 某页面软删除后，可用相同 slug 重新创建页面（测试通过）",
        [
            "tests/test_constraints.py::test_duplicate_live_slug_rejected",
            "tests/test_constraints.py::test_same_slug_different_site_passes",
            "tests/test_constraints.py::test_same_slug_reusable_after_soft_delete",
        ],
    ),
]


def main() -> None:
    ok_all = True
    for name, tests in GATES:
        nodeids = list(tests)
        r = subprocess.run([PY, "-m", "pytest", "-q", "--tb=short", *nodeids],
                           capture_output=True, text=True)
        lines = (r.stdout or "").strip().splitlines()
        summary = lines[-1] if lines else "(no output)"
        ok = r.returncode == 0
        ok_all = ok_all and ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}\n       {summary}")
    print("=" * 60)
    print("ALL GATES:", "PASS" if ok_all else "FAIL")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
