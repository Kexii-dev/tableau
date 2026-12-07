# Exemple de déploiement sur un serveur

Modèle d'installation de tableau sur un serveur Linux (Debian, Ubuntu) : PostgreSQL dans Docker, l'API et l'éditeur
sous systemd, et un tunnel Cloudflare pour l'accès public sans ouvrir de port. Les noms (`tableau.exemple.ch`,
utilisateur `tableau`, `/opt/tableau`) sont à adapter.

## Ce qui tourne

| Élément | Où | Démarrage |
|---|---|---|
| PostgreSQL 17 (Docker, `127.0.0.1:55434`) | `/opt/tableau/compose.yaml` (copie de [`compose.yaml`](compose.yaml)) | `restart: unless-stopped` |
| API et éditeur (`127.0.0.1:3090`) | `/opt/tableau/app` (clone du dépôt), [`tableau-api.service`](tableau-api.service) | systemd, `Restart=always` |
| Tunnel Cloudflare (facultatif) | `/etc/cloudflared/tableau.yml` ([modèle](tableau.yml.modele)), [`cloudflared-tableau.service`](cloudflared-tableau.service) | systemd |

PostgreSQL et l'API n'écoutent que sur 127.0.0.1 ; seul SSH est ouvert (pare-feu). Sans tunnel, un mandataire
inverse (Caddy, nginx) sur la même machine fait l'affaire ; s'il tourne sur une autre machine, voir
`FORWARDED_ALLOW_IPS` dans le [README](../../README.md).

## Secrets (jamais dans le dépôt)

- `/etc/tableau/db.env` (root, 600) : `POSTGRES_PASSWORD`.
- `/etc/tableau/api.env` (root, 640, groupe `tableau`) : `TABLEAU_DB_URL`.
- `/etc/cloudflared/*.json` (root, 600) : identifiants du tunnel.

## Installer

```bash
sudo useradd --system --create-home --home-dir /opt/tableau tableau
sudo -u tableau git clone https://github.com/Kexii-dev/tableau /opt/tableau/app
cd /opt/tableau/app && sudo -u tableau uv sync --frozen --all-extras
sudo docker compose -f /opt/tableau/compose.yaml up -d --wait
sudo -u tableau sh -c 'set -a; . /etc/tableau/api.env; set +a; uv run --frozen --no-sync tableau db migrer'
sudo systemctl enable --now tableau-api
```

Premier compte : `tableau utilisateur ajouter <identifiant> --role administrateur`, puis
`tableau utilisateur mot-de-passe <identifiant>`.

## Mettre à jour

```bash
cd /opt/tableau/app && sudo -u tableau git pull --ff-only && sudo -u tableau uv sync --frozen --all-extras
sudo -u tableau sh -c 'set -a; . /etc/tableau/api.env; set +a; uv run --frozen --no-sync tableau db migrer'
sudo systemctl restart tableau-api
```

## Journaux

```bash
journalctl -u tableau-api -u cloudflared-tableau -n 100 --no-pager
```
