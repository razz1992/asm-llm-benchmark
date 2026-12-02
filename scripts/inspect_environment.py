#!/usr/bin/env python3
"""
Environment inspection utility for the LLM assembly vs llama.cpp benchmark.

Run this inside a Kaggle CPU notebook (or another Linux environment):
    python inspect_environment.py

This script only inspects the machine. It does not install packages, modify
system settings, download models, or execute benchmark workloads.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


TOOLS = (
    "nasm",
    "gcc",
    "clang",
    "ld",
    "as",
    "make",
    "git",
    "python3",
    "qemu-system-x86_64",
    "perf",
    "numactl",
    "lscpu",
    "taskset",
    "time",
)


def run_command(command: list[str]) -> dict[str, Any]:
    """Run a read-only diagnostic command and capture its result."""
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return {
            "returncode": completed.returncode,
            "stdout": completed.stdout.strip(),
            "stderr": completed.stderr.strip(),
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"error": str(exc)}


def read_cpu_flags() -> list[str]:
    """Read CPU feature flags exposed by Linux, when available."""
    cpuinfo = Path("/proc/cpuinfo")
    if not cpuinfo.exists():
        return []

    try:
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith(("flags", "features")) and ":" in line:
                return line.split(":", 1)[1].strip().split()
    except OSError:
        pass
    return []


def memory_info() -> dict[str, float | None]:
    """Return memory totals in GiB using /proc/meminfo when available."""
    values: dict[str, float | None] = {
        "total_gib": None,
        "available_gib": None,
    }
    meminfo = Path("/proc/meminfo")
    if not meminfo.exists():
        return values

    try:
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            key, _, rest = line.partition(":")
            if key in ("MemTotal", "MemAvailable"):
                kib = int(rest.strip().split()[0])
                field = "total_gib" if key == "MemTotal" else "available_gib"
                values[field] = round(kib / (1024 ** 2), 2)
    except (OSError, ValueError, IndexError):
        pass
    return values


def kaggle_environment() -> dict[str, Any]:
    """Collect non-secret Kaggle runtime indicators."""
    indicators = (
        "KAGGLE_KERNEL_RUN_TYPE",
        "KAGGLE_KERNEL_INTEGRER",
        "KAGGLE_DATA_PROXY_TOKEN",
        "KAGGLE_URL_BASE",
    )
    # Deliberately report only presence for potentially sensitive variables.
    return {
        name: {
            "present": bool(os.environ.get(name)),
            "value": (
                os.environ.get(name)
                if name in ("KAGGLE_KERNEL_RUN_TYPE", "KAGGLE_URL_BASE")
                else None
            ),
        }
        for name in indicators
    }


def main() -> int:
    flags = read_cpu_flags()
    required_features = ("avx", "avx2", "fma", "f16c")

    report: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "runtime": {
            "os": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": sys.version,
            "python_executable": sys.executable,
            "working_directory": str(Path.cwd()),
        },
        "cpu": {
            "processor": platform.processor() or None,
            "logical_cpu_count": os.cpu_count(),
            "flags_available": bool(flags),
            "required_features": {
                feature: feature in flags for feature in required_features
            },
            "all_flags": flags,
            "lscpu": run_command(["lscpu"]) if shutil.which("lscpu") else None,
        },
        "memory": memory_info(),
        "tools": {
            tool: shutil.which(tool)
            for tool in TOOLS
        },
        "kaggle_environment": kaggle_environment(),
        "notes": [
            "This is an environment inventory, not a performance benchmark.",
            "CPU feature flags are those exposed to this runtime.",
            "Tool availability does not guarantee permission to use the tool.",
            "KVM, perf counters, and bare-metal boot access require separate checks.",
        ],
    }

    print(json.dumps(report, indent=2))

    output_path = Path("environment_report.json")
    try:
        output_path.write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"\nSaved diagnostic report: {output_path.resolve()}")
    except OSError as exc:
        print(f"\nCould not save report: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
