#!/usr/bin/env python3
"""环境自检：跑之前先确认 Python / Pillow / numpy / 控制台编码都没问题。

用法：
  python doctor.py
"""
import platform
import sys

MIN_PY = (3, 10)
OK = "✅"
BAD = "❌"
WARN = "⚠️ "


def main():
    rows = []
    problems = 0

    v = sys.version_info
    good = v[:2] >= MIN_PY
    rows.append((good, "Python", f"{v.major}.{v.minor}.{v.micro}"))
    if not good:
        problems += 1

    for mod in ("PIL", "numpy"):
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", "?")
            if mod == "PIL":
                ver = getattr(m, "__version__", "?")
            rows.append((True, mod, ver))
        except Exception as e:  # noqa: BLE001
            rows.append((False, mod, f"未安装（{e}）"))
            problems += 1

    enc = (sys.stdout.encoding or "").lower()
    enc_ok = "utf" in enc
    rows.append((enc_ok, "控制台编码", sys.stdout.encoding or "未知"))
    if not enc_ok:
        rows.append((True, "  ↳ 修法", 'Windows 先跑 $env:PYTHONIOENCODING="utf-8"'))

    rows.append((True, "系统", platform.platform()))

    for ok, k, val in rows:
        print(f"{OK if ok else BAD} {k}: {val}")

    print()
    if problems:
        print(f"{BAD} 有 {problems} 项不满足，先解决再跑流水线。")
        if any(k == "numpy" and not ok for ok, k, _ in rows):
            print("   pip install -r requirements.txt")
        sys.exit(1)

    print(f"{OK} 环境可用。下一步：")
    print("   1) python scripts/sticker.py prompts <pack_dir> --breakdown")
    print("   2) 把图放进 <pack_dir>/sheets/ 和 <pack_dir>/assets_raw/")
    print("   3) python scripts/sticker.py build <pack_dir>")
    print("   4) python scripts/sticker.py check <pack_dir>")


if __name__ == "__main__":
    main()
