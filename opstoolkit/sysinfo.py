"""Pilotage du système : subprocess, shutil, pathlib (labs 3.1 et 3.2)."""

import logging
import platform
import shutil
import socket
import subprocess
import time
from pathlib import Path

log = logging.getLogger(__name__)


def run(cmd: list[str], timeout: float = 10) -> tuple[int, str]:
    """Exécute une commande système SANS shell ; renvoie son code retour et sa sortie standard (lab 3.1)."""
    try:
        result = subprocess.run(
            cmd,
            shell=False,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError:
        return 127, ""
    except subprocess.TimeoutExpired:
        return 124, ""
    if result.returncode != 0:
        log.warning("%s a échoué (code %d) : %s", cmd[0], result.returncode, result.stderr.strip())
    return result.returncode, result.stdout


def disk_usage(path: str = "/", alert_pct: int = 80) -> dict:
    """Mesure l'occupation d'un disque, sans lancer df (lab 3.1)."""
    usage = shutil.disk_usage(path)
    total = usage.total
    used = usage.used
    pct = round((used / total) * 100, 1) if total else 0.0
    return {
        "path": path,
        "total_gb": round(total / 1e9, 1),
        "used_pct": pct,
        "alert": pct >= alert_pct,
    }


def top_memory(n: int = 5) -> list[dict]:
    """Liste les n processus qui occupent le plus de mémoire, avec ps (lab 3.1, Linux uniquement)."""
    code, out = run(["ps", "-e", "-o", "pid,%mem,comm", "--sort=-%mem"])
    if code != 0:
        return []
    procs = []
    lines = out.splitlines()[1 : n + 1]
    for line in lines:
        parts = line.strip().split(None, 2)
        if len(parts) < 3:
            continue
        pid_str, mem_str, comm = parts
        procs.append({"pid": int(pid_str), "command": comm, "mem_pct": float(mem_str)})
    return procs


def collect(alert_pct: int = 80) -> dict:
    """Rassemble l'état du poste dans un dictionnaire sérialisable en JSON (lab 3.1)."""
    code, uptime = run(["uptime", "-p"])
    return {
        "hostname": socket.gethostname(),
        "system": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "uptime": uptime.strip() if code == 0 else None,
        "disk": disk_usage("/", alert_pct),
        "top_memory": top_memory(),
    }


def clean_old_files(
    folder: str | Path,
    pattern: str = "*.log",
    days: int = 7,
    dry_run: bool = True,
) -> list[Path]:
    """Liste, et en mode réel supprime, les fichiers plus vieux que `days` jours (lab 3.2)."""
    base = Path(folder)
    limit = time.time() - days * 86400
    old = sorted(
        p for p in base.glob(pattern)
        if p.is_file() and p.stat().st_mtime < limit
    )
    for p in old:
        if dry_run:
            log.info("[dry-run] supprimerait %s", p)
        else:
            p.unlink(missing_ok=True)
            log.info("supprimé %s", p)
    return old