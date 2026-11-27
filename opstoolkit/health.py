"""Supervision réseau : sockets, HTTP et parallélisme (labs 3.3 et 3.4)."""

import socket
import time
from concurrent.futures import ThreadPoolExecutor

import requests


def port_check(host: str, port: int, timeout: float = 2.0) -> tuple[bool, int | None]:
    """Teste une connexion TCP vers host:port et mesure son temps d'établissement (lab 3.3)."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            elapsed_ms = round((time.perf_counter() - start) * 1000)
            return True, elapsed_ms
    except OSError:
        return False, None


def http_check(url: str, timeout: float = 2.0) -> tuple[bool, int | None]:
    """Teste un service au niveau applicatif : la requête GET aboutit-elle avec le code 200 ? (lab 3.3)."""
    try:
        response = requests.get(url, timeout=timeout)
    except requests.RequestException:
        return False, None
    return response.status_code == 200, response.status_code


def check_job(job: tuple[str, str, int], timeout: float = 2.0) -> dict:
    """Teste un port d'un serveur et met le résultat en forme (lab 3.3)."""
    name, host, port = job
    ok, ms = port_check(host, port, timeout=timeout)
    return {"name": name, "host": host, "port": port, "ok": ok, "ms": ms}


def check_targets(servers: list[dict], workers: int = 10, timeout: float = 2.0) -> list[dict]:
    """Teste tous les ports de tous les serveurs (lab 3.3), en parallèle (lab 3.4)."""
    jobs: list[tuple[str, str, int]] = [
        (s["name"], s["host"], port)
        for s in servers
        for port in s.get("ports", [])
    ]
    if workers <= 1:
        return [check_job(job, timeout) for job in jobs]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda job: check_job(job, timeout), jobs))