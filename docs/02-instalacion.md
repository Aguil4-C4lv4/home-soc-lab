# 02 · Instalación paso a paso

Tiempo estimado: 1.5 – 3 horas (la mayor parte es descarga de imágenes).

## Paso 1 · Crear (o ajustar) la VM Kali en VirtualBox

1. Descargá la imagen **pre-armada para VirtualBox** desde kali.org/get-kali → *Virtual Machines* → VirtualBox (archivo `.7z` con `.vbox` + `.vdi`). Descomprimila en `C:\Users\<vos>\VirtualBox VMs\kali-soclab\` y abrí el `.vbox` (Máquina → Añadir). Usuario/clave por defecto: `kali` / `kali` (cambiala con `passwd`).
2. Con la VM **apagada**, ajustá recursos. Desde PowerShell en Windows:

```powershell
cd "C:\Program Files\Oracle\VirtualBox"
.\VBoxManage.exe modifyvm "kali-soclab" --memory 12288 --cpus 6 --vram 64
.\VBoxManage.exe modifyvm "kali-soclab" --nic1 nat          # NO usar bridged
.\VBoxManage.exe modifyvm "kali-soclab" --clipboard-mode bidirectional
# Agrandar el disco a 100 GB (si el VDI es más chico)
.\VBoxManage.exe modifymedium disk "C:\Users\<vos>\VirtualBox VMs\kali-soclab\<disco>.vdi" --resize 102400
```

3. Si agrandaste el disco, dentro de Kali: `sudo apt install -y cloud-guest-utils && sudo growpart /dev/sda 1 && sudo resize2fs /dev/sda1` (revisá con `lsblk` cuál es tu partición raíz).
4. Actualizá: `sudo apt update && sudo apt full-upgrade -y && sudo reboot`.
5. Tomá un **snapshot** "kali-limpia" (Máquina → Tomar instantánea). Es tu botón de deshacer.

## Paso 2 · Clonar el repo y ejecutar el instalador

```bash
git clone https://github.com/<tu-usuario>/home-soc-lab.git
cd home-soc-lab
# Revisá la última versión 4.x de wazuh-docker y exportala si cambió:
git ls-remote --tags https://github.com/wazuh/wazuh-docker | grep -o 'v4\.[0-9]*\.[0-9]*$' | sort -V | tail -1
export WAZUH_VERSION=4.14.1        # ← poné la que salió arriba (sin la "v")
sudo -E ./scripts/setup-kali.sh
```

El script hace, en orden (podés leerlo en `scripts/setup-kali.sh`):

| # | Qué hace |
|---|---|
| 1 | Instala Docker, auditd, Suricata, nmap, hydra, sqlmap |
| 2 | `vm.max_map_count=262144` (requisito del indexer) |
| 3 | Copia el repo a `/opt/home-soc-lab` |
| 4 | Clona `wazuh-docker`, genera certificados y levanta el stack single-node |
| 5 | Levanta las víctimas (`lab/docker-compose.yml`) en la red aislada |
| 6 | Instala el agente Wazuh en Kali (misma versión que el manager) y le agrega los `localfile` |
| 7 | Carga reglas auditd y configura Suricata en `br-soclab` con ET Open + firmas SOCLAB |
| 8 | Copia `local_rules.xml` al manager y lo reinicia |

## Paso 3 · Primer acceso y verificación

1. Esperá 1–2 minutos a que el indexer arranque. Abrí Firefox en Kali → `https://localhost` → aceptá el certificado autofirmado.
2. Login: `admin` / `SecretPassword`.
3. **Cambiá la contraseña por defecto** siguiendo la guía oficial "Changing the default password of Wazuh users" para Docker (documentation.wazuh.com → Deployment options → Docker → Wazuh Docker utilities). Es parte del ejercicio: un SOC con credenciales por defecto es un hallazgo.
4. Corré el healthcheck:

```bash
sudo /opt/home-soc-lab/scripts/healthcheck.sh
```

Todo debería salir en verde. En el dashboard: **Agents** → `kali-soclab` en estado *Active*.

5. Configurá DVWA: abrí `http://172.30.0.20/setup.php` → *Create / Reset Database* → login `admin` / `password` → *DVWA Security* → **Low**.

## Paso 4 · Importar los dashboards

1. ☰ → **Dashboards Management** → **Saved objects** → **Import**.
2. Elegí `dashboards/soc-lab-dashboards.ndjson`, opción *Check for existing objects → Automatically overwrite*.
3. Si te pregunta por un index pattern faltante, seleccioná `wazuh-alerts-*`.
4. ☰ → **Dashboards** → buscá "SOCLAB". Tenés tres: *Overview*, *MITRE ATT&CK* y *Red / IDS*.

Detalle de cada panel en [05-dashboards.md](05-dashboards.md).

## Paso 5 · Snapshot

Con todo verde, apagá la VM y tomá un snapshot "soclab-listo". Antes de cada sesión de ataques volvé a este punto si algo quedó roto.

## Operación diaria

```bash
# Encender
cd /opt/home-soc-lab/wazuh-docker/single-node && docker compose up -d
cd /opt/home-soc-lab/lab && docker compose --profile legacy up -d
# Apagar (libera RAM)
cd /opt/home-soc-lab/lab && docker compose --profile legacy down
cd /opt/home-soc-lab/wazuh-docker/single-node && docker compose down
```

## Troubleshooting

| Síntoma | Causa probable | Solución |
|---|---|---|
| Dashboard: "Wazuh dashboard server is not ready yet" | El indexer sigue arrancando o le falta RAM | Esperar 2 min; `docker logs single-node-wazuh.indexer-1 \| tail`; revisar `free -h` |
| Indexer se reinicia en loop con `max virtual memory areas` | Falta `vm.max_map_count` | `sudo sysctl -w vm.max_map_count=262144` |
| Agente `Never connected` | Versión del agente > manager, o manager caído | `sudo tail /var/ossec/logs/ossec.log`; reinstalar agente con la misma versión |
| No llegan alertas de DVWA | La imagen manda los logs a stdout en vez de archivo | `ls lab/logs/dvwa`; si está vacío, ver nota abajo |
| Suricata no arranca | `br-soclab` no existía todavía | Levantar primero `lab/docker-compose.yml`, luego `sudo systemctl restart suricata` |
| Kali no llega a 172.30.0.x | Algunas versiones de Docker no asignan IP al host en redes `internal` | Quitar `internal: true` y bloquear salida con `sudo iptables -I DOCKER-USER -s 172.30.0.0/24 ! -d 172.30.0.0/24 -j DROP` |

**Nota DVWA sin archivos de log:** si `lab/logs/dvwa/` queda vacío, enviá el stdout del contenedor a un archivo que el agente ya lee:

```bash
nohup docker logs -f dvwa >> /opt/home-soc-lab/lab/logs/dvwa/access.log 2>&1 &
```
