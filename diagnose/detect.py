#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 短片自動化 — 硬體唯讀偵測

設計原則
  1. 唯讀：不安裝、不修改、不寫入系統設定
  2. 只用 Python 標準函式庫，不需要 pip install
  3. 偵測不到就說「無法確認」，絕不猜測

用法
  python diagnose/detect.py          # 輸出 Markdown 體檢報告
  python diagnose/detect.py --json   # 同時輸出機器可讀 JSON
"""

from __future__ import annotations

import base64
import ctypes
import json
import os
import platform
import shutil
import subprocess
import sys

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")


# ══════════════════════════════════════════════════════════
# 執行工具
# ══════════════════════════════════════════════════════════

def run(cmd: str, timeout: int = 25) -> str:
    """執行外部命令，失敗一律回傳空字串（不讓偵測中斷）。"""
    try:
        r = subprocess.run(
            cmd, shell=True, capture_output=True, text=True,
            timeout=timeout, encoding="utf-8", errors="ignore",
        )
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def powershell(script: str, timeout: int = 25) -> str:
    """用 EncodedCommand 執行 PowerShell，避開引號與跳脫問題。"""
    if not IS_WIN:
        return ""
    # 強制 UTF-8 輸出，否則繁體中文系統會回傳亂碼
    script = "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;" + script
    enc = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return run(
        f'powershell -NoProfile -ExecutionPolicy Bypass -EncodedCommand {enc}',
        timeout=timeout,
    )


def ps_json(script: str) -> list[dict]:
    """PowerShell 輸出 JSON 並轉為 list[dict]（單一物件也統一成 list）。"""
    raw = powershell(script + " | ConvertTo-Json -Compress -Depth 3")
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except Exception:
        return []
    if isinstance(data, dict):
        return [data]
    if isinstance(data, list):
        return [d for d in data if isinstance(d, dict)]
    return []


# ══════════════════════════════════════════════════════════
# 硬體偵測
# ══════════════════════════════════════════════════════════

def detect_os() -> dict:
    if IS_WIN:
        rows = ps_json("Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber")
        if rows:
            r = rows[0]
            return {
                "name": f'{r.get("Caption", "Windows")} ({r.get("Version", "?")})',
                "build": str(r.get("BuildNumber", "")),
            }
    return {"name": platform.platform(), "build": ""}


def detect_cpu() -> dict:
    if IS_WIN:
        rows = ps_json(
            "Get-CimInstance Win32_Processor | "
            "Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed"
        )
        if rows:
            r = rows[0]
            return {
                "name": (r.get("Name") or "?").strip(),
                "cores": r.get("NumberOfCores"),
                "threads": r.get("NumberOfLogicalProcessors"),
                "mhz": r.get("MaxClockSpeed"),
            }
    if IS_MAC:
        name = run("sysctl -n machdep.cpu.brand_string") or "Apple Silicon"
        cores = run("sysctl -n hw.ncpu")
        return {"name": name, "cores": cores or "?", "threads": cores or "?", "mhz": None}
    if IS_LINUX:
        out = run("lscpu")
        name = ""
        for line in out.splitlines():
            if line.startswith("Model name"):
                name = line.split(":", 1)[1].strip()
        ncpu = os.cpu_count() or 0
        return {"name": name or "?", "cores": ncpu, "threads": ncpu, "mhz": None}
    return {"name": "?", "cores": None, "threads": None, "mhz": None}


def detect_ram_gb() -> float | None:
    if IS_WIN:
        rows = ps_json("Get-CimInstance Win32_ComputerSystem | Select-Object TotalPhysicalMemory")
        if rows and rows[0].get("TotalPhysicalMemory"):
            try:
                return round(int(rows[0]["TotalPhysicalMemory"]) / (1024 ** 3), 1)
            except Exception:
                pass
    if IS_MAC:
        out = run("sysctl -n hw.memsize")
        if out.isdigit():
            return round(int(out) / (1024 ** 3), 1)
    if IS_LINUX:
        try:
            with open("/proc/meminfo", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("MemTotal"):
                        kb = int(line.split()[1])
                        return round(kb / (1024 ** 2), 1)
        except Exception:
            pass
    return None


def detect_gpus() -> list[dict]:
    """回傳 [{name, vram_gb, vram_known, source}]"""
    gpus: list[dict] = []

    # ── 1. nvidia-smi：NVIDIA 顯卡最準確的來源
    out = run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits")
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2 and parts[0]:
            try:
                vram = round(float(parts[1]) / 1024, 1)
            except Exception:
                vram = None
            gpus.append({
                "name": parts[0],
                "vram_gb": vram,
                "vram_known": vram is not None,
                "source": "nvidia-smi",
            })
    if gpus:
        return gpus

    if IS_WIN:
        # ── 2. 登錄檔 qwMemorySize：可正確取得 >4GB 的顯卡記憶體
        raw = powershell(
            r"""$key='HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
Get-ChildItem $key -ErrorAction SilentlyContinue | ForEach-Object {
  $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
  if ($p.DriverDesc) {
    $m = $p.'HardwareInformation.qwMemorySize'
    Write-Output ($p.DriverDesc + '|' + $m)
  }
}"""
        )
        for line in raw.splitlines():
            if "|" not in line:
                continue
            name, _, msize = line.partition("|")
            name = name.strip()
            vram = None
            try:
                if msize.strip().isdigit():
                    vram = round(int(msize.strip()) / (1024 ** 3), 1)
            except Exception:
                pass
            gpus.append({
                "name": name,
                "vram_gb": vram,
                "vram_known": vram is not None,
                "source": "registry",
            })

    # ── 3. CIM AdapterRAM：最後手段（uint32，>4GB 會被裁切）
    if IS_WIN and not gpus:
        rows = ps_json("Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM")
        for r in rows:
            name = (r.get("Name") or "?").strip()
            vram, known = None, False
            try:
                raw_mem = int(r.get("AdapterRAM") or 0)
                if raw_mem > 0:
                    vram = round(raw_mem / (1024 ** 3), 1)
                    # uint32 上限 ≈ 4GB，等於上限代表實際更大、數值不可信
                    if raw_mem >= 4_000_000_000:
                        known = False
                    else:
                        known = True
            except Exception:
                pass
            gpus.append({
                "name": name,
                "vram_gb": vram,
                "vram_known": known,
                "source": "cim",
            })

    if IS_MAC:
        out = run("system_profiler SPDisplaysDataType")
        for line in out.splitlines():
            s = line.strip()
            if s.startswith("Chipset Model:"):
                gpus.append({
                    "name": s.split(":", 1)[1].strip(),
                    "vram_gb": None, "vram_known": False, "source": "system_profiler",
                })
        if not gpus:
            gpus.append({
                "name": "Apple Silicon（統一記憶體）",
                "vram_gb": None, "vram_known": False, "source": "assumed",
            })

    if IS_LINUX and not gpus:
        out = run("lspci | grep -i -E 'vga|3d|display'")
        for line in out.splitlines():
            if ":" in line:
                gpus.append({
                    "name": line.split(":", 2)[-1].strip(),
                    "vram_gb": None, "vram_known": False, "source": "lspci",
                })

    return gpus or [{
        "name": "未偵測到獨立顯示卡",
        "vram_gb": None, "vram_known": False, "source": "none",
    }]


def detect_disks() -> list[dict]:
    disks = []
    if IS_WIN:
        for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            root = f"{letter}:\\"
            if not os.path.exists(root):
                continue
            try:
                u = shutil.disk_usage(root)
            except Exception:
                continue
            disks.append({
                "mount": f"{letter}:",
                "free_gb": round(u.free / (1024 ** 3), 1),
                "total_gb": round(u.total / (1024 ** 3), 1),
            })
    else:
        try:
            u = shutil.disk_usage("/")
            disks.append({
                "mount": "/",
                "free_gb": round(u.free / (1024 ** 3), 1),
                "total_gb": round(u.total / (1024 ** 3), 1),
            })
        except Exception:
            pass
    return disks


def detect_tools() -> dict:
    def ver(cmd: str) -> str:
        out = run(cmd, timeout=15)
        return out.splitlines()[0].strip() if out else ""

    return {
        "python": sys.version.split()[0],
        "node": ver("node --version"),
        "git": ver("git --version"),
        "ffmpeg": ver("ffmpeg -version"),
        "nvidia_smi": bool(shutil.which("nvidia-smi")),
    }


def is_admin() -> bool:
    if not IS_WIN:
        try:
            return os.geteuid() == 0
        except Exception:
            return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


# ══════════════════════════════════════════════════════════
# 分級與推薦
# ══════════════════════════════════════════════════════════

TIER_NAMES = {
    "Tier 0": "全雲端",
    "Tier 1": "混合（雲端生成、本機後製）",
    "Tier 2": "部分本機",
    "Tier 3": "大部分本機",
    "Tier 4": "全本機",
}


def best_vram(gpus: list[dict]) -> tuple[float | None, bool]:
    """回傳 (最大可信 VRAM, 是否有無法確認的顯卡)"""
    known = [g["vram_gb"] for g in gpus if g.get("vram_known") and g.get("vram_gb")]
    unknown = any(not g.get("vram_known") for g in gpus)
    if known:
        return max(known), unknown
    return None, True


def classify(gpus: list[dict], ram_gb: float | None, tools: dict) -> tuple[str, str, list[str]]:
    vram, has_unknown = best_vram(gpus)
    notes: list[str] = []

    has_nvidia = tools.get("nvidia_smi", False)

    if has_unknown and vram is None:
        notes.append(
            "顯卡記憶體無法確認（可能是內顯，或 4GB 以上被系統裁切）。"
            "請開「工作管理員 → 效能 → GPU」查看「專屬 GPU 記憶體」，再回報。"
        )

    if vram is None:
        if ram_gb and ram_gb >= 16:
            return "Tier 1", "未偵測到可用獨顯，記憶體 ≥16GB，以本機做後製、雲端做生成。", notes
        return "Tier 0", "未偵測到可用獨顯且記憶體不足 16GB，全流程走雲端。", notes

    if vram >= 24 and (ram_gb or 0) >= 64:
        return "Tier 4", f"顯卡記憶體 {vram}GB ≥24GB 且記憶體 {ram_gb}GB ≥64GB，可全本機執行。", notes
    if vram >= 16 and (ram_gb or 0) >= 32:
        return "Tier 3", f"顯卡記憶體 {vram}GB ≥16GB 且記憶體 {ram_gb}GB ≥32GB，大部分本機。", notes
    if vram >= 8:
        return "Tier 2", f"顯卡記憶體 {vram}GB ≥8GB，可本機做配音與首幀，影片仍需雲端。", notes
    if ram_gb and ram_gb >= 16:
        return (
            "Tier 1",
            f"顯卡記憶體僅 {vram}GB（<8GB），無法執行生成模型；"
            f"記憶體 {ram_gb}GB 可用於後製與品檢，生成全走雲端。",
            notes,
        )
    return "Tier 0", f"顯卡記憶體僅 {vram}GB 且記憶體不足 16GB，全流程走雲端。", notes


def build_recommendation(tier: str) -> dict:
    if tier in ("Tier 0", "Tier 1"):
        return {
            "gen": "100% 雲端 GPU（本機只做後製與品檢）",
            "tts": "雲端", "image": "雲端", "video": "雲端",
            "post": "本機", "upload": "本機",
            "video_model": "Wan 2.2（免費、Apache-2.0）",
            "cost": "免費路線 $0（在雲端免費額度內）",
        }
    if tier == "Tier 2":
        return {
            "gen": "配音＋首幀本機；影片雲端",
            "tts": "本機", "image": "本機", "video": "雲端",
            "post": "本機", "upload": "本機",
            "video_model": "Wan 2.2（免費、Apache-2.0）",
            "cost": "接近 $0（雲端用量大幅降低）",
        }
    return {
        "gen": "大部分或全部本機",
        "tts": "本機", "image": "本機", "video": "本機（必要時雲端）",
        "post": "本機", "upload": "本機",
        "video_model": "Wan 2.2（免費、Apache-2.0）",
        "cost": "$0（僅電費）",
    }


def find_blockers(disks: list[dict], tools: dict, gpus: list[dict]) -> list[str]:
    blockers = []

    if disks:
        main = max(disks, key=lambda d: d["total_gb"])
        if main["free_gb"] < 50:
            blockers.append(
                f'{main["mount"]} 僅剩 {main["free_gb"]}GB 可用（建議 ≥50GB）'
                " → 接外接硬碟或清理空間"
            )

    if not tools.get("ffmpeg"):
        blockers.append("ffmpeg 未安裝 → 後製與品檢會失敗（Windows：winget install Gyan.FFmpeg）")
    if not tools.get("git"):
        blockers.append("git 未安裝 → 無法取得流程腳本")

    names = " ".join(g.get("name", "") for g in gpus).lower()
    if any(k in names for k in ("gt 2", "gt 4", "gt 6", "gt 7", "gt 1")):
        blockers.append(
            "此顯卡年代較早，不支援現代推論框架（CUDA 版本過舊）"
            " → 不要嘗試本機生成，全部走雲端"
        )

    return blockers


# ══════════════════════════════════════════════════════════
# 輸出
# ══════════════════════════════════════════════════════════

def render(env: dict) -> str:
    gpus, tier, reason = env["gpus"], env["tier"], env["tier_reason"]
    rec, blockers = env["recommendation"], env["blockers"]
    tools = env["tools"]

    gpu_lines = []
    for g in gpus:
        if g.get("vram_known") and g.get("vram_gb"):
            gpu_lines.append(f'{g["name"]}（{g["vram_gb"]} GB）')
        else:
            gpu_lines.append(f'{g["name"]}（記憶體無法確認）')
    gpu_text = "；".join(gpu_lines) if gpu_lines else "未偵測到"

    disk_lines = "\n".join(
        f'  {d["mount"]} {d["free_gb"]} GB 可用 / {d["total_gb"]} GB 總量'
        for d in env["disks"]
    ) or "  無法讀取"

    blocker_text = "\n".join(f"  {i}. {b}" for i, b in enumerate(blockers, 1)) if blockers else "  無"
    note_text = "\n".join(f"  - {n}" for n in env["notes"]) if env["notes"] else "  - 無"

    L = []
    L.append("=== AI 短片自動化 體檢報告 ===")
    L.append("")
    L.append("【機器】")
    L.append(f'作業系統：{env["os"]["name"]}')
    cpu = env["cpu"]
    L.append(f'CPU：{cpu["name"]}（{cpu["cores"]} 核 / {cpu["threads"]} 緒）')
    L.append(f'記憶體：{env["ram_gb"] if env["ram_gb"] else "無法確認"} GB')
    L.append(f"顯示卡：{gpu_text}")
    L.append("磁碟：")
    L.append(disk_lines)
    L.append("")
    L.append("【環境】")
    L.append(f'Python：{tools["python"]}')
    L.append(f'Node：{tools["node"] or "未安裝"}')
    L.append(f'git：{tools["git"] or "未安裝"}')
    L.append(f'ffmpeg：{tools["ffmpeg"] or "未安裝"}')
    L.append(f'管理員權限：{"是" if env["admin"] else "否"}')
    L.append("")
    L.append("-" * 60)
    L.append(f'【分級判定】{tier} — {TIER_NAMES[tier]}')
    L.append(f"理由：{reason}")
    L.append("")
    L.append("【建議方案】")
    L.append(f'生成位置：{rec["gen"]}')
    L.append(f'  配音　　 → {rec["tts"]}')
    L.append(f'  首幀生圖 → {rec["image"]}')
    L.append(f'  影片生成 → {rec["video"]}')
    L.append(f'  後製品檢 → {rec["post"]}')
    L.append(f'  上傳　　 → {rec["upload"]}')
    L.append("")
    L.append(f'影片模型：{rec["video_model"]}')
    L.append(f'預估成本：{rec["cost"]}')
    L.append("")
    L.append("-" * 60)
    L.append("【必須先解決】")
    L.append(blocker_text)
    L.append("")
    L.append("【注意事項】")
    L.append(note_text)
    L.append("")
    L.append("-" * 60)
    L.append("【下一步】")
    L.append(f'  {env["next_step"]}')
    return "\n".join(L)


def decide_next_step(blockers: list[str], tier: str) -> str:
    if blockers:
        return "先解決上述「必須先解決」項目，解決後再重新執行本偵測。"
    if tier in ("Tier 0", "Tier 1"):
        return "依 profiles/tier0-cloud-only.md 建立工作環境（不會安裝生成模型）。"
    return f"依 profiles/{tier.lower().replace(' ', '')}-*.md 建立本機環境。"


def main() -> None:
    # Windows 主控台常為 cp950，強制以 UTF-8 輸出避免崩潰
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    os_info = detect_os()
    cpu = detect_cpu()
    ram_gb = detect_ram_gb()
    gpus = detect_gpus()
    disks = detect_disks()
    tools = detect_tools()
    admin = is_admin()

    tier, reason, notes = classify(gpus, ram_gb, tools)
    rec = build_recommendation(tier)
    blockers = find_blockers(disks, tools, gpus)
    next_step = decide_next_step(blockers, tier)

    env = {
        "os": os_info, "cpu": cpu, "ram_gb": ram_gb, "gpus": gpus,
        "disks": disks, "tools": tools, "admin": admin,
        "tier": tier, "tier_reason": reason, "notes": notes,
        "recommendation": rec, "blockers": blockers, "next_step": next_step,
    }

    print(render(env))

    if "--json" in sys.argv:
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(env, f, ensure_ascii=False, indent=2)
        print(f"\n[已寫出] {out_path}")


if __name__ == "__main__":
    main()
