#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
(( EUID == 0 )) || { echo "Запустите: sudo bash start.sh" >&2; exit 1; }
compose=(docker compose)
if ! docker compose version >/dev/null 2>&1; then compose=(docker-compose); fi
systemctl enable --now docker
"${compose[@]}" config -q
install -Dm644 exporter.py /usr/local/lib/lab-ebpf/exporter.py
install -m644 lab-ebpf.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable lab-ebpf.service
systemctl restart lab-ebpf.service
"${compose[@]}" up -d
