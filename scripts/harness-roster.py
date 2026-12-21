#!/usr/bin/env python3
"""harness-roster.py — 트레이스(훅 기록)에서 편성표를 만든다. chief §6 보고의 편성표는 이 출력을 쓴다(자기신고 금지).
용법: python3 ~/ju-harness-public/scripts/harness-roster.py [--all|--global]   (현재 디렉터리 최근 세션 · --all 그 디렉터리 전체 세션 · --global 모든 디렉터리 합산)"""
import os, sys, runpy
lib = os.path.join(os.environ.get("JU_HARNESS_DIR") or os.path.expanduser("~/ju-harness-public"), "libs", "ju_enforce.py")
if not os.path.exists(lib):
    lib = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "libs", "ju_enforce.py")
sys.argv = [lib, "roster"] + sys.argv[1:]
runpy.run_path(lib, run_name="__main__")
