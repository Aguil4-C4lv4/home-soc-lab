#!/usr/bin/env bash
# Verifica que cada pieza del Home SOC Lab esté viva y generando telemetría.
LAB_DIR="${LAB_DIR:-/opt/home-soc-lab}"
ok(){ echo -e "  \033[32m✔\033[0m $*"; }; bad(){ echo -e "  \033[31m✘\033[0m $*"; }
chk(){ if eval "$2" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi; }

echo "== Contenedores"
for c in wazuh.manager wazuh.indexer wazuh.dashboard dvwa victim-ssh metasploitable2; do
  chk "$c corriendo" "docker ps --format '{{.Names}}' | grep -q '$c'"
done
echo "== Red del lab"
chk "bridge br-soclab existe" "ip link show br-soclab"
chk "DVWA responde (172.30.0.20:80)" "curl -s -m 3 -o /dev/null http://172.30.0.20/login.php"
chk "SSH víctima abierto (172.30.0.30:22)" "timeout 3 bash -c '</dev/tcp/172.30.0.30/22'"
chk "Contenedores SIN internet" "! docker exec victim-ssh timeout 3 bash -c '</dev/tcp/1.1.1.1/53'"
echo "== Sensores en Kali"
chk "wazuh-agent activo" "systemctl is-active --quiet wazuh-agent"
chk "agente conectado al manager" "grep -q \"status='connected'\" /var/ossec/var/run/wazuh-agentd.state"
chk "auditd con reglas soclab" "auditctl -l | grep -q soclab_www_exec"
chk "Suricata activo" "systemctl is-active --quiet suricata"
chk "eve.json se escribe" "test -s /var/log/suricata/eve.json"
echo "== Logs de víctimas"
chk "DVWA access.log" "test -f $LAB_DIR/lab/logs/dvwa/access.log"
chk "victim-ssh auth.log" "test -f $LAB_DIR/lab/logs/victim-ssh/auth.log"
echo "== SIEM"
chk "Dashboard https://localhost" "curl -sk -m 5 -o /dev/null https://localhost"
chk "Reglas SOCLAB cargadas" "docker exec \$(docker ps -qf name=wazuh.manager) grep -q 100101 /var/ossec/etc/rules/local_rules.xml"
