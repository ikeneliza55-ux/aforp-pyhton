"""Génération de rapports Markdown et HTML avec Jinja2 (lab 2.5)."""

from datetime import datetime

from jinja2 import Environment

MARKDOWN = """# Rapport d'exploitation CloudNova — {{ generated }}

## Inventaire ({{ servers | length }} serveurs)

| Environnement | Serveur | Rôle | Hôte | Ports |
| --- | --- | --- | --- | --- |
{% for s in servers %}| {{ s.env }} | {{ s.name }} | {{ s.role }} | {{ s.host }} | {{ s.ports | join(', ') }} |
{% endfor %}
"""

HTML = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<title>Rapport CloudNova</title><style>
body{font-family:sans-serif;margin:2rem;color:#1b2a4a}h1{color:#1d3a6e}
table{border-collapse:collapse}td,th{border:1px solid #ccd;padding:.3rem .6rem}
th{background:#1d3a6e;color:#fff}</style></head><body>
<h1>Rapport d'exploitation CloudNova</h1><p>Généré le {{ generated }}</p>
<table><tr><th>Environnement</th><th>Serveur</th><th>Rôle</th><th>Hôte</th><th>Ports</th></tr>
{% for s in servers %}<tr><td>{{ s.env }}</td><td>{{ s.name }}</td><td>{{ s.role }}</td>
<td>{{ s.host }}</td><td>{{ s.ports | join(', ') }}</td></tr>{% endfor %}</table>
</body></html>"""


def render(servers: list[dict], fmt: str = "md") -> str:
    """Produit le rapport d'inventaire au format Markdown ou HTML (lab 2.5).

    Au jour 3, un paramètre health ajoutera l'état des services (option --with-health).

    Paramètres :
        servers : serveurs renvoyés par servers_of(), avec la clé « env ».
        fmt : « md » pour Markdown (défaut) ou « html ».

    Renvoie :
        Le texte du rapport.

    Exemple :
        >>> servers = [{"env": "prod", "name": "web-prod", "role": "web",
        ...             "host": "127.0.0.1", "ports": [8081]}]
        >>> "| prod | web-prod | web | 127.0.0.1 | 8081 |" in render(servers)
        True
        >>> pirate = [{**servers[0], "name": "<b>pirate</b>"}]
        >>> "&lt;b&gt;pirate&lt;/b&gt;" in render(pirate, fmt="html")
        True
    """
    env = Environment(autoescape=fmt == "html")
    template = env.from_string(HTML if fmt == "html" else MARKDOWN)
    return template.render(servers=servers, generated=datetime.now().strftime("%d/%m/%Y %H:%M"))