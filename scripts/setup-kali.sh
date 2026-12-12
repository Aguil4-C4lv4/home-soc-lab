#!/usr/bin/env bash
# =============================================================================
# Home SOC Lab - instalación todo-en-Kali (Docker)
# Uso:  sudo ./scripts/setup-kali.sh            (desde la raíz del repo)
# Probado para: Kali Rolling 2025.x/2026.x en VirtualBox, 12 GB RAM, 6 vCPU
# =============================================================================
set -euo pipefail

WAZUH_VERSION="${WAZUH_VERSION:-4.14.1}"   # mirá la última 4.x: https://github.com/wazuh/wazuh-docker/releases
LAB_DIR="/opt/home-soc-lab"
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REAL_USER="${SUDO_USER:-kali}"

[[ $EUID -eq 0 ]] || { echo "Ejecutá con sudo"; exit 1; }

log(){ echo -e "\n\033[1;34m[SOCLAB]\033[0m $*"; }

log "1/8 Paquetes base, Docker, auditd y Suricata"
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  docker.io docker-compose git curl jq gnupg apt-transport-https \
  auditd suricata suricata-update nmap hydra sqlmap
# docker compose v2 (plugin). En Kali: paquete docker-compose (v2) o docker-compose-plugin
docker compose version >/dev/null 2>&1 || apt-get install -y docker-compose-plugin || true
systemctl enable --now docker
usermod -aG docker "$REAL_USER"

log "2/8 Kernel: vm.max_map_count para el Wazuh indexer"
sysctl -w vm.max_map_count=262144
echo 'vm.max_map_count=262144' > /etc/sysctl.d/99-wazuh.conf

log "3/8 Copiando el repo a $LAB_DIR"
mkdir -p "$LAB_DIR"
rsync -a --exclude .git "$REPO_DIR"/ "$LAB_DIR"/
mkdir -p "$LAB_DIR"/lab/logs/{dvwa,victim-ssh} "$LAB_DIR"/lab/webroot-watch
chmod 777 "$LAB_DIR"/lab/webroot-watch   # DVWA (www-data) debe poder escribir uploads

log "4/8 Wazuh single-node $WAZUH_VERSION (manager + indexer + dashboard)"
if [[ ! -d "$LAB_DIR/wazuh-docker" ]]; then
  git clone --depth 1 -b "v$WAZUH_VERSION" https://github.com/wazuh/wazuh-docker.git "$LAB_DIR/wazuh-docker"
fi
cd "$LAB_DIR/wazuh-docker/single-node"
docker compose -f generate-indexer-certs.yml run --rm generator
docker compose up -d
WAZUH_MANAGER_CT="$(docker compose ps -q wazuh.manager)"

log "5/8 Víctimas (DVWA + victim-ssh + Metasploitable2)"
cd "$LAB_DIR/lab"
docker compose --profile legacy up -d --build

log "6/8 Agente Wazuh en Kali (apunta al manager publicado en 127.0.0.1)"
if [[ ! -f /usr/share/keyrings/wazuh.gpg ]]; then
  curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH | gpg --no-default-keyring \
    --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import
  chmod 644 /usr/share/keyrings/wazuh.gpg
  echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" \
    > /etc/apt/sources.list.d/wazuh.list
  apt-get update
fi
WAZUH_MANAGER="127.0.0.1" WAZUH_AGENT_NAME="kali-soclab" \
  apt-get install -y "wazuh-agent=${WAZUH_VERSION}-1"
apt-mark hold wazuh-agent   # que no se actualice por encima del manager
# Wazuh admite varios bloques <ossec_config>: agregamos el nuestro al final
grep -q 'Home SOC Lab' /var/ossec/etc/ossec.conf || \
  { echo; echo '<!-- Home SOC Lab -->'; sed '1,/^-->/d' "$LAB_DIR/configs/wazuh/agents/agent-kali.conf"; } >> /var/ossec/etc/ossec.conf
systemctl daemon-reload && systemctl enable --now wazuh-agent && systemctl restart wazuh-agent

log "7/8 auditd y Suricata"
cp "$LAB_DIR/configs/linux/audit-soclab.rules" /etc/audit/rules.d/
systemctl enable --now auditd && augenrules --load
suricata-update || true
cp "$LAB_DIR/configs/suricata/soclab.rules" /var/lib/suricata/rules/soclab.rules
SURI=/etc/suricata/suricata.yaml
sed -i 's|^default-rule-path:.*|default-rule-path: /var/lib/suricata/rules|' "$SURI"
sed -i 's|^\(\s*HOME_NET:\).*|\1 "[172.30.0.0/24]"|' "$SURI"
grep -q 'soclab.rules' "$SURI" || sed -i '/^rule-files:/a\  - soclab.rules' "$SURI"
# Interfaz de captura = bridge de la red del lab
sed -i '0,/- interface: /s/- interface: .*/- interface: br-soclab/' "$SURI"
mkdir -p /etc/systemd/system/suricata.service.d
cat > /etc/systemd/system/suricata.service.d/soclab.conf <<UNIT
[Unit]
After=docker.service
Wants=docker.service
[Service]
Restart=on-failure
RestartSec=15
ExecStart=
ExecStart=/usr/bin/suricata -c /etc/suricata/suricata.yaml --af-packet=br-soclab -k none --pidfile /run/suricata.pid
UNIT
systemctl daemon-reload && systemctl enable --now suricata && systemctl restart suricata

log "8/8 Reglas propias en el manager"
docker cp "$LAB_DIR/configs/wazuh/manager/local_rules.xml" "$WAZUH_MANAGER_CT":/var/ossec/etc/rules/local_rules.xml
docker exec "$WAZUH_MANAGER_CT" chown wazuh:wazuh /var/ossec/etc/rules/local_rules.xml
docker exec "$WAZUH_MANAGER_CT" /var/ossec/bin/wazuh-control restart

cat <<MSG

==========================================================================
 Listo. Dashboard: https://localhost  (usuario admin / SecretPassword)
 ¡Cambiá la contraseña por defecto! (ver docs/02-instalacion.md)
 Víctimas: DVWA 172.30.0.20 | victim-ssh 172.30.0.30 | Metasploitable2 172.30.0.40
 Verificá todo con: sudo $LAB_DIR/scripts/healthcheck.sh
 Cerrá sesión y volvé a entrar para usar docker sin sudo.
==========================================================================
MSG
