import argparse
import json
import logging
import socket
import sys
import time
import requests
import yaml

log = logging.getLogger("watchdog")


def load_targets(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = yaml.safe_load(f)
    except Exception as err:
        raise ValueError(f"Impossible de lire {path}: {err}")

    if not isinstance(content, dict) or "targets" not in content:
        raise ValueError("Cle 'targets' manquante dans le fichier")

    targets = content["targets"]
    if not isinstance(targets, list):
        raise ValueError("'targets' doit etre une liste")

    for item in targets:
        if not isinstance(item, dict):
            raise ValueError("Entree invalide dans 'targets'")
        for field in ("name", "host", "port"):
            if field not in item or item[field] is None or item[field] == "":
                raise ValueError(f"Champ obligatoire manquant: {field}")

    return targets


def check_port(host, port, timeout=2.0):
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            elapsed = int((time.perf_counter() - start) * 1000)
            return True, elapsed
    except OSError:
        return False, None


def check_http(url, timeout=2.0):
    try:
        res = requests.get(url, timeout=timeout)
        return res.status_code == 200
    except requests.RequestException:
        return False


def check_target(target):
    name = target["name"]
    host = target["host"]
    port = target["port"]
    url = target.get("health_url")

    port_ok, ms = check_port(host, port, timeout=2.0)
    if not port_ok:
        return {"name": name, "ok": False, "ms": None}

    if url:
        ok = check_http(url, timeout=2.0)
        return {"name": name, "ok": ok, "ms": ms}

    return {"name": name, "ok": True, "ms": ms}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verification simple des cibles")
    parser.add_argument("targets_file")
    parser.add_argument("-o", "--output", default="watchdog-report.json")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )

    try:
        targets = load_targets(args.targets_file)
    except ValueError as err:
        log.error("%s", err)
        return 2

    results = []
    any_down = False

    for target in targets:
        status = check_target(target)
        results.append(status)
        if status["ok"]:
            log.info("%s: OK", status["name"])
        else:
            log.info("%s: KO", status["name"])
            any_down = True

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    return 1 if any_down else 0


if __name__ == "__main__":
    sys.exit(main())