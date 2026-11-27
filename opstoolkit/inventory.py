"""Inventaire du parc : structures (lab 1.2), CSV (lab 2.2) et YAML (lab 2.3)."""

import csv
import logging
from collections import Counter
from pathlib import Path

import yaml

log = logging.getLogger(__name__)

THRESHOLD = 90
REQUIRED_KEYS = {"name", "host", "role", "ports"}


def read_servers_csv(path: str | Path) -> list[dict]:
    """Lit un CSV de serveurs ; les lignes invalides sont ignorées et journalisées (lab 2.2).

    Colonnes attendues : name, ip, role, os, cpu, ram_gb, up. Dans un CSV, tout est texte :
    cpu et ram_gb sont convertis en entiers, up en booléen.

    Paramètres :
        path : chemin du fichier CSV, par exemple « data/servers.csv ».

    Renvoie :
        La liste des serveurs valides, un dictionnaire par serveur.

    Lève :
        FileNotFoundError : le fichier n'existe pas ; main() en fait un message clair.

    Résultat attendu : 50 serveurs pour data/servers.csv. Pour data/servers_piege.csv, trois
    avertissements : « Ligne 5 ignorée », « Ligne 10 ignorée » et « Ligne 15 ignorée ».
    """
    servers = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lineno = reader.line_num
            try:
                servers.append({
                    "name": row["name"],
                    "ip": row["ip"],
                    "role": row["role"],
                    "os": row["os"],
                    "cpu": int(row["cpu"]),
                    "ram_gb": int(row["ram_gb"]),
                    "up": row["up"].strip().lower() == "true",
                })
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                log.warning("Ligne %d ignorée : %r (%s)", lineno, row, exc)
    return servers


def stats_by_role(servers: list[dict]) -> dict[str, dict]:
    """Calcule, pour chaque rôle, le nombre de serveurs, le CPU moyen et la RAM totale (lab 2.2).

    Paramètres :
        servers : liste des serveurs, avec les clés « role », « cpu » et « ram_gb ».

    Renvoie :
        Un dictionnaire trié par rôle : {rôle: {"count": n, "cpu_avg": moyenne arrondie à 0,1,
        "ram_gb": total}}.

    Exemple :
        >>> servers = [{"role": "web", "cpu": 40, "ram_gb": 16},
        ...            {"role": "web", "cpu": 51, "ram_gb": 32},
        ...            {"role": "db", "cpu": 70, "ram_gb": 64}]
        >>> list(stats_by_role(servers))
        ['db', 'web']
        >>> stats_by_role(servers)["web"]
        {'count': 2, 'cpu_avg': 45.5, 'ram_gb': 48}
    """
    stats: dict[str, dict] = {}
    for s in servers:
        st = stats.setdefault(s["role"], {"count": 0, "cpu_total": 0, "ram_gb": 0})
        st["count"] += 1
        st["cpu_total"] += s["cpu"]
        st["ram_gb"] += s["ram_gb"]
    result = {}
    for role, st in sorted(stats.items()):
        cpu_avg = round(st["cpu_total"] / st["count"], 1)
        result[role] = {"count": st["count"], "cpu_avg": cpu_avg, "ram_gb": st["ram_gb"]}
    return result


class InventoryError(Exception):
    """Erreur levée lorsqu'un inventaire YAML est absent, invalide ou incomplet."""


def load_inventory(path: str | Path) -> dict:
    """Charge l'inventaire YAML et vérifie sa structure (lab 2.3).

    Paramètres :
        path : chemin du fichier YAML ; la ligne de commande passe « data/inventory.yaml » par défaut.

    Renvoie :
        Le contenu du fichier : {"environments": {nom: {"servers": [serveur, …]}, …}}.

    Lève :
        InventoryError : fichier introuvable, YAML invalide (une tabulation suffit), clé
        « environments » absente, environnement vide, ou serveur sans name, host, role ou ports.
        Exemple de message : « prod, serveur n°2 : champs manquants ['ports'] ».
    """
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except FileNotFoundError as exc:
        raise InventoryError(f"Inventaire introuvable : {path}") from exc
    except yaml.YAMLError as exc:
        raise InventoryError(f"YAML invalide : {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("environments"), dict):
        raise InventoryError("Clé 'environments' absente ou vide")

    for env, content in data["environments"].items():
        if not isinstance(content, dict):
            raise InventoryError(f"Environnement {env} vide ou mal formé")
        for i, server in enumerate(content.get("servers") or [], start=1):
            missing = REQUIRED_KEYS - server.keys()
            if missing:
                raise InventoryError(f"{env}, serveur n°{i} : champs manquants {sorted(missing)}")

    return data


def servers_of(inventory: dict, env: str | None = None) -> list[dict]:
    """Renvoie la liste à plat des serveurs, éventuellement filtrée par environnement (lab 2.3).

    Chaque serveur renvoyé est une copie qui porte en plus la clé « env » ; l'inventaire
    lui-même n'est pas modifié.

    Paramètres :
        inventory : inventaire chargé par load_inventory().
        env : nom d'un environnement (dev, recette, prod), ou None pour tous.

    Renvoie :
        La liste des serveurs, chacun avec la clé « env » en plus.

    Lève :
        InventoryError : l'environnement demandé n'existe pas.

    Exemple :
        >>> inv = {"environments": {"dev": {"servers": [{"name": "web-dev"}]},
        ...                         "prod": {"servers": [{"name": "db-prod"}]}}}
        >>> servers_of(inv, "prod")
        [{'name': 'db-prod', 'env': 'prod'}]
        >>> len(servers_of(inv))
        2
        >>> try:
        ...     servers_of(inv, "staging")
        ... except InventoryError as exc:
        ...     print(exc)
        Environnement inconnu : staging (disponibles : dev, prod)
    """
    envs = inventory["environments"]
    if env is not None and env not in envs:
        raise InventoryError(f"Environnement inconnu : {env} (disponibles : {', '.join(envs)})")

    selected = [env] if env else list(envs)
    result = []
    for e in selected:
        for s in envs[e].get("servers") or []:
            result.append({**s, "env": e})
    return result