"""Point d'entrée en ligne de commande d'OpsToolkit (lab 1.4, enrichi chaque jour).

Codes retour : 0 tout va bien, 1 au moins une cible KO, 2 erreur d'usage ou de configuration.
"""

import argparse
import json
import logging
import os
from pathlib import Path

from opstoolkit import __version__
from opstoolkit.health import check_targets
from opstoolkit.inventory import InventoryError, load_inventory, servers_of
from opstoolkit.logs import analyze
from opstoolkit.report import render
from opstoolkit.sshrun import run_on_servers
from opstoolkit.sysinfo import clean_old_files, collect

log = logging.getLogger("opstoolkit")


def cmd_inventory(args: argparse.Namespace) -> int:
    servers = servers_of(load_inventory(args.inventory), args.env)
    print(f"{'ENV':<9}{'NOM':<13}{'RÔLE':<9}{'HÔTE':<12}PORTS")
    for s in servers:
        ports = ",".join(map(str, s["ports"]))
        print(f"{s['env']:<9}{s['name']:<13}{s['role']:<9}{s['host']:<12}{ports}")
    return 0


def cmd_logs(args: argparse.Namespace) -> int:
    report = analyze(args.file, args.top)
    text = json.dumps(report, indent=2, ensure_ascii=False)
    print(text)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        log.info("Rapport écrit dans %s", args.output)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    servers = servers_of(load_inventory(args.inventory), args.env)
    health = check_targets(servers) if args.with_health else None
    content = render(servers, health, args.format)
    Path(args.output).write_text(content, encoding="utf-8")
    print(f"Rapport écrit dans {args.output}")
    return 0


def cmd_sysinfo(args: argparse.Namespace) -> int:
    if args.clean:
        folder = Path(args.clean)
        if not folder.is_dir():
            log.error("Dossier introuvable : %s", folder)
            return 2
        files = clean_old_files(folder, days=args.days, dry_run=not args.force)
        action = "supprimé(s)" if args.force else "à supprimer (dry-run)"
        print(f"{len(files)} fichier(s) {action}")
        return 0
    info = collect(args.alert)
    print(json.dumps(info, indent=2, ensure_ascii=False))
    return 1 if info["disk"]["alert"] else 0


def cmd_health(args: argparse.Namespace) -> int:
    servers = servers_of(load_inventory(args.inventory), args.env)
    results = check_targets(servers, workers=args.workers, timeout=args.timeout)
    for r in results:
        state = "OK" if r["ok"] else "KO"
        ms = f"{r['ms']} ms" if r["ms"] is not None else "-"
        print(f"[{state}] {r['name']:<13}{r['host']}:{r['port']:<6} {ms}")
    return 1 if any(not r["ok"] for r in results) else 0


def cmd_ssh(args: argparse.Namespace) -> int:
    if not os.environ.get("OPS_SSH_PASSWORD"):
        log.error("OPS_SSH_PASSWORD n'est pas définie : export OPS_SSH_PASSWORD=...")
        return 2
    servers = servers_of(load_inventory(args.inventory), args.env)
    results = run_on_servers(servers, args.command)
    if not results:
        log.warning("Aucun serveur avec ssh_port dans l'environnement %s", args.env)
    for r in results:
        print(f"--- {r['name']} ({r['host']}) code={r['code']}")
        print(r["stdout"] or r["stderr"])
    failed = [r["name"] for r in results if not r["ok"]]
    return 1 if failed or not results else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="opstoolkit",
        description="Boîte à outils d'exploitation CloudNova",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="logs détaillés (DEBUG)")
    parser.add_argument(
        "-i",
        "--inventory",
        default="data/inventory.yaml",
        help="fichier d'inventaire YAML",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("inventory", help="afficher l'inventaire")
    p.add_argument("--env", help="dev, recette ou prod (défaut : tous)")
    p.set_defaults(func=cmd_inventory)

    p = sub.add_parser("logs", help="analyser un log Nginx")
    p.add_argument("file", help="fichier de log Nginx")
    p.add_argument("--top", type=int, default=5, help="taille des classements (défaut : 5)")
    p.add_argument("-o", "--output", help="écrire le rapport JSON dans ce fichier")
    p.set_defaults(func=cmd_logs)

    p = sub.add_parser("report", help="générer un rapport Markdown ou HTML")
    p.add_argument("--env", help="dev, recette ou prod (défaut : tous)")
    p.add_argument("--format", choices=["md", "html"], default="md", help="format (défaut : md)")
    p.add_argument("-o", "--output", default="rapport.md", help="fichier du rapport (défaut : rapport.md)")
    p.add_argument("--with-health", action="store_true", help="inclure l'état des services")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("sysinfo", help="état du poste ou nettoyage de logs")
    p.add_argument("--alert", type=int, default=80, help="seuil d'alerte disque en %%")
    p.add_argument("--clean", metavar="DOSSIER", help="nettoyer les .log anciens de ce dossier")
    p.add_argument("--days", type=int, default=7, help="âge minimal en jours (défaut : 7)")
    p.add_argument("--force", action="store_true", help="supprimer réellement (sinon dry-run)")
    p.set_defaults(func=cmd_sysinfo)

    p = sub.add_parser("health", help="tester les ports de l'inventaire")
    p.add_argument("--env", help="dev, recette ou prod (défaut : tous)")
    p.add_argument("--timeout", type=float, default=2.0, help="timeout en secondes")
    p.add_argument("--workers", type=int, default=10, help="nombre de threads")
    p.set_defaults(func=cmd_health)

    p = sub.add_parser("ssh", help="exécuter une commande sur les serveurs SSH")
    p.add_argument("command", help="commande à exécuter")
    p.add_argument("--env", default="prod", help="environnement (défaut : prod)")
    p.set_defaults(func=cmd_ssh)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )
    logging.getLogger("paramiko").setLevel(logging.WARNING)
    try:
        return args.func(args)
    except (InventoryError, FileNotFoundError) as exc:
        log.error("%s", exc)
        return 2