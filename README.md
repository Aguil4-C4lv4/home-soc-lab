# 🛡️ Home SOC Lab — Wazuh + Máquinas vulnerables + Dashboards propios

> Laboratorio de Security Operations Center 100 % virtualizado y a **costo $0**, para practicar detección, investigación y respuesta a incidentes con telemetría real generada por ataques controlados.

![status](https://img.shields.io/badge/status-en%20construcción-yellow) ![cost](https://img.shields.io/badge/costo-%240-brightgreen) ![siem](https://img.shields.io/badge/SIEM-Wazuh%204.x-blue) ![docker](https://img.shields.io/badge/deploy-Docker%20en%20Kali-2496ED) ![mitre](https://img.shields.io/badge/MITRE-ATT%26CK-red)

## 🎯 Objetivos

- Desplegar un SIEM/XDR open source (Wazuh: manager + indexer + dashboard) en una red aislada.
- Monitorear endpoints Linux y Windows vulnerables con agentes, Sysmon y auditd.
- Ejecutar ataques controlados (solo dentro del lab) y **detectarlos** con reglas propias mapeadas a **MITRE ATT&CK**.
- Construir **dashboards propios** exportables (`.ndjson`) para triage y visibilidad.
- Documentar todo como lo haría un analista SOC: escenario → telemetría → detección → respuesta.

## 🏗️ Arquitectura

Todo corre **dentro de una sola VM Kali** en VirtualBox. El SIEM y las víctimas son contenedores Docker; Kali es a la vez el atacante y el sensor (agente Wazuh, auditd y Suricata).

```
┌─────────────────────────── VM Kali (VirtualBox, 12 GB / 6 vCPU) ───────────────────────────┐
│                                                                                              │
│  Atacante: nmap · hydra · sqlmap · nikto · msfconsole                                       │
│  Sensores: wazuh-agent · auditd (ve procesos de los contenedores) · Suricata (br-soclab)    │
│                                │ 1514/tcp                                                    │
│  ┌──────── Wazuh single-node (Docker) ────────┐                                              │
│  │ manager  ─►  indexer (OpenSearch)  ─►  dashboard https://localhost                      │
│  └────────────────────────────────────────────┘                                              │
│                                                                                              │
│  Red Docker "soclab_net" 172.30.0.0/24 · internal (SIN internet) · bridge br-soclab          │
│   ├─ dvwa            172.30.0.20   SQLi, XSS, command injection, LFI, upload                │
│   ├─ victim-ssh      172.30.0.30   OpenSSH con contraseñas débiles                           │
│   └─ metasploitable2 172.30.0.40   vsftpd 2.3.4, Samba, distcc… (detección por red)          │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

Por qué Docker y no VMs anidadas, y por qué Wazuh en vez de Security Onion: [docs/01-arquitectura.md](docs/01-arquitectura.md).

## 🧰 Stack (todo gratuito)

| Componente | Herramienta | Rol |
|---|---|---|
| Hipervisor | VirtualBox 7.2 | Una VM Kali |
| Contenedores | Docker + Compose | SIEM y víctimas |
| SIEM / XDR | Wazuh 4.x single-node (manager + indexer basado en OpenSearch + dashboard) | Recolección, correlación, alertas, dashboards |
| IDS de red | Suricata + ET Open + firmas propias | Detección de escaneos y exploits |
| Telemetría de host | auditd + FIM de Wazuh | Ejecuciones dentro de las víctimas, web shells |
| Víctimas | DVWA · victim-ssh (Debian) · Metasploitable 2 | Objetivos deliberadamente vulnerables |
| Fase 2 opcional | Windows 11 Evaluation + Sysmon + Atomic Red Team | Endpoint Windows |

## 📂 Estructura del repo

```
home-soc-lab/
├── README.md
├── docs/
│   ├── 01-arquitectura.md        # hardware, Wazuh vs Security Onion, red, flujo de telemetría
│   ├── 02-instalacion.md         # VM Kali, instalador, verificación, troubleshooting
│   ├── 03-escenarios-ataque.md   # 10 runbooks de ataque (solo dentro del lab)
│   ├── 04-detecciones.md         # matriz reglas ↔ MITRE + pruebas con wazuh-logtest
│   ├── 05-dashboards.md          # qué muestra cada panel
│   ├── 06-respuesta.md           # active response, playbook, plantilla de reporte
│   └── 07-extension-windows.md   # fase 2: Windows + Sysmon + Atomic Red Team
├── lab/
│   ├── docker-compose.yml        # víctimas en red aislada
│   └── victim-ssh/Dockerfile
├── configs/
│   ├── wazuh/manager/local_rules.xml       # 21 reglas propias (100100-100199)
│   ├── wazuh/manager/ossec-manager-snippets.conf
│   ├── wazuh/agents/agent-kali.conf        # localfile: apache, auth, audit, suricata
│   ├── linux/audit-soclab.rules
│   ├── suricata/soclab.rules               # firmas propias sid 9000001+
│   └── windows/install-sysmon.ps1
├── dashboards/
│   ├── soc-lab-dashboards.ndjson           # 3 dashboards, importables
│   └── build_dashboards.py                 # dashboards como código
├── scripts/
│   ├── setup-kali.sh                       # instalador todo-en-uno
│   └── healthcheck.sh
└── images/                                 # capturas para el portfolio
```

## 🚀 Quick start

```bash
git clone https://github.com/<tu-usuario>/home-soc-lab.git && cd home-soc-lab
export WAZUH_VERSION=4.14.1          # última 4.x de wazuh-docker
sudo -E ./scripts/setup-kali.sh
sudo /opt/home-soc-lab/scripts/healthcheck.sh
```

Después: `https://localhost` → importar `dashboards/soc-lab-dashboards.ndjson` → correr los escenarios de [docs/03-escenarios-ataque.md](docs/03-escenarios-ataque.md).

## 🗺️ Cobertura MITRE ATT&CK

| Táctica | Técnica | Escenario | Regla |
|---|---|---|---|
| Discovery | T1046 Network Service Discovery | nmap SYN scan | 100131 / 100134 |
| Credential Access | T1110.001 Password Guessing | hydra SSH | 100101 / 100102 |
| Initial Access | T1078 Valid Accounts | login exitoso tras fuerza bruta | 100103 |
| Initial Access | T1190 Exploit Public-Facing App | SQLi en DVWA | 100110 |
| Execution | T1059.004 Unix Shell | Command injection en DVWA | 100120 |
| Initial Access | T1190 | backdoor vsftpd 2.3.4 (Metasploitable) | 100133 |
| Reconnaissance | T1595.002 Vulnerability Scanning | nikto / sqlmap | 100113 |
| Persistence | T1505.003 Web Shell | web shell + reverse shell | 554 (FIM) / 100122 |
| Persistence | T1136.001 Local Account | `useradd` en víctima Linux | 100121 |
| _Fase 2_ Execution | T1059.001 PowerShell | PowerShell `-EncodedCommand` | 100150 |
| _Fase 2_ Credential Access | T1003.001 LSASS Memory | acceso a lsass (Atomic) | 100151 |
| _Fase 2_ Persistence | T1053.005 Scheduled Task | `schtasks /create` | 100152 |
| _Fase 2_ Persistence | T1547.001 Run Keys | clave `Run` en registro | 100153 |
| _Fase 2_ Defense Evasion | T1070.001 Clear Windows Event Logs | `wevtutil cl Security` | 100160 |

Matriz completa y procedimiento de test en [docs/04-detecciones.md](docs/04-detecciones.md).

## ⚠️ Ética y alcance

Todo ataque descripto acá se ejecuta **exclusivamente** contra máquinas propias dentro de una red virtual aislada sin salida a internet. Usar estas técnicas contra sistemas de terceros sin autorización escrita es ilegal (en Argentina, entre otros, arts. 153 bis y 183 del Código Penal, Ley 26.388).

## 📸 Resultados

_Agregá acá capturas de tus dashboards y alertas (`images/`)._

## 📄 Licencia

MIT
