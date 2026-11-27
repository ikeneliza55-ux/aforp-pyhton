"""Exécution de commandes à distance en SSH avec paramiko (lab 3.5)."""

import os
from concurrent.futures import ThreadPoolExecutor


def run_remote(
    host: str,
    command: str,
    port: int = 22,
    user: str = "ops",
    password: str | None = None,
    timeout: float = 5.0,
) -> dict:
    """Exécute une commande sur un serveur en SSH ; renvoie son code retour et ses sorties (lab 3.5)."""
    import paramiko

    pwd = password if password is not None else os.environ.get("OPS_SSH_PASSWORD", "")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            host,
            port=port,
            username=user,
            password=pwd,
            timeout=timeout,
            allow_agent=False,
            look_for_keys=False,
        )
        _, stdout, stderr = client.exec_command(command, timeout=timeout)
        out = stdout.read().decode("utf-8", errors="replace").strip()
        err = stderr.read().decode("utf-8", errors="replace").strip()
        code = stdout.channel.recv_exit_status()
        return {"host": f"{host}:{port}", "ok": code == 0, "code": code, "stdout": out, "stderr": err}
    except (paramiko.SSHException, OSError) as exc:
        return {"host": f"{host}:{port}", "ok": False, "code": None, "stdout": "", "stderr": str(exc)}
    finally:
        client.close()


def run_on_servers(servers: list[dict], command: str, workers: int = 5) -> list[dict]:
    """Exécute la même commande, en parallèle, sur tous les serveurs SSH de la liste (lab 3.5)."""
    targets: list[dict] = [s for s in servers if "ssh_port" in s]

    def one(server: dict) -> dict:
        return {
            "name": server["name"],
            **run_remote(server["host"], command, port=server["ssh_port"]),
        }

    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(one, targets))