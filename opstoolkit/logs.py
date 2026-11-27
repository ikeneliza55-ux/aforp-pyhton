"""Journalisation et analyse des logs applicatifs (lab 2.1) et Nginx (lab 2.4)."""

import logging
import re
from collections import Counter
from pathlib import Path

log = logging.getLogger(__name__)

# ==============================================================================
# Lab 2.1 — Analyse des journaux applicatifs (.log)
# ==============================================================================


def scan_logs(folder: Path) -> list[dict]:
    """Analyse les journaux d'un dossier : taille et nombre de lignes par niveau (lab 2.1).

    Seuls les fichiers .log sont retenus, sous-dossiers compris : notes.txt est donc ignoré.
    Une ligne compte pour un seul niveau, le premier trouvé.

    Paramètres :
        folder : dossier à analyser, par exemple Path("data/app-logs").

    Renvoie :
        Une liste triée par chemin. Chaque élément est un dictionnaire {"file": chemin relatif
        au dossier, "size_kb": taille en Ko arrondie à 0,1, "INFO": n, "WARNING": n, "ERROR": n}.
    """
    results = []
    for path in sorted(folder.rglob("*.log")):
        levels = {"INFO": 0, "WARNING": 0, "ERROR": 0}
        with path.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                for level in levels:
                    if f" {level} " in line:
                        levels[level] += 1
                        break
        size_kb = round(path.stat().st_size / 1024, 1)
        results.append({
            "file": path.relative_to(folder).as_posix(),
            "size_kb": size_kb,
            **levels,
        })
    return results


# ==============================================================================
# Lab 2.4 — Analyseur de logs Nginx
# ==============================================================================

PATTERN = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<date>[^\]]+)\] "(?P<method>[A-Z]+) (?P<url>\S+) [^"]*" '
    r"(?P<status>\d{3}) (?P<size>\d+|-)"
)


def parse_line(line: str) -> dict | None:
    """Découpe une ligne de log Nginx en champs (lab 2.4).

    Paramètres :
        line : une ligne du fichier access.log.

    Renvoie :
        Un dictionnaire {"ip", "date", "method", "url", "status", "size"}, avec status et size
        en entiers, ou None si la ligne ne suit pas le format attendu.
    """
    match = PATTERN.match(line)
    if match is None:
        return None
    entry = match.groupdict()
    entry["status"] = int(entry["status"])
    entry["size"] = 0 if entry["size"] == "-" else int(entry["size"])
    return entry


def analyze(path: str | Path, top: int = 5) -> dict:
    """Analyse un fichier de log Nginx et renvoie un rapport sérialisable en JSON (lab 2.4).

    Paramètres :
        path : chemin du fichier de log, par exemple « data/access.log ».
        top : nombre d'éléments de chaque classement (option --top, 5 par défaut).

    Renvoie :
        Un dictionnaire {"file", "total_requests", "invalid_lines", "top_ips", "status_families",
        "top_5xx_urls"}.
    """
    total = invalid = 0
    ips, families, errors_5xx = Counter(), Counter(), Counter()
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            entry = parse_line(line)
            if entry is None:
                invalid += 1
                continue
            total += 1
            ips[entry["ip"]] += 1
            families[f"{entry['status'] // 100}xx"] += 1
            if entry["status"] >= 500:
                errors_5xx[entry["url"]] += 1
    return {
        "file": str(path),
        "total_requests": total,
        "invalid_lines": invalid,
        "top_ips": ips.most_common(top),
        "status_families": dict(sorted(families.items())),
        "top_5xx_urls": errors_5xx.most_common(top),
    }