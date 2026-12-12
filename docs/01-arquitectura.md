# 01 · Arquitectura y decisiones de diseño

## Hardware de referencia (el que usé)

| Recurso | Host (Windows 11) | Asignado a la VM Kali |
|---|---|---|
| CPU | AMD Ryzen, 8 núcleos / 16 hilos | **6 vCPU** |
| RAM | ~28 GB | **12 GB** (mínimo viable: 10 GB) |
| Disco | 330 GB libres | **100 GB** VDI dinámico |
| Hipervisor | VirtualBox 7.2.x | — |

### Presupuesto de RAM dentro de Kali

| Componente | RAM aprox. |
|---|---|
| Kali (escritorio XFCE + herramientas) | 1.5 GB |
| Wazuh indexer (heap 1 GB por defecto) | 2 – 2.5 GB |
| Wazuh manager | 0.8 – 1 GB |
| Wazuh dashboard | 0.5 – 0.8 GB |
| Suricata (ET Open cargado) | 0.5 – 0.8 GB |
| DVWA + victim-ssh | 0.4 GB |
| Metasploitable2 | 0.3 – 0.7 GB |
| **Total** | **≈ 7 – 8 GB** → con 12 GB queda margen para sqlmap, Burp, navegador |

> Si te quedás corto, subí el heap del indexer a 2 GB editando `OPENSEARCH_JAVA_OPTS=-Xms2g -Xmx2g` en `wazuh-docker/single-node/docker-compose.yml` **solo** si le diste 14 GB+ a Kali.

## ¿Por qué todo dentro de Kali y con Docker?

El requisito era tener todo en la VM Kali de VirtualBox. En este host VirtualBox corre sobre la capa de Hyper-V de Windows (los logs dicen `AMD-V is not available`, `fall back to NEM`), así que **no hay virtualización anidada**: no se pueden levantar VMs dentro de Kali. Los contenedores sí funcionan perfecto, porque comparten el kernel de Kali.

Ventaja extra para un SOC: como los contenedores comparten el kernel, **auditd en Kali ve cada proceso que se ejecuta dentro de las víctimas**, y Suricata puede escuchar el bridge de Docker y ver todo el tráfico de ataque.

> Tip de rendimiento (opcional): si no usás WSL2/Docker Desktop en Windows, desactivar Hyper-V (`bcdedit /set hypervisorlaunchtype off` y reiniciar) le devuelve a VirtualBox AMD-V nativo y las VMs van bastante más rápido. Si usás WSL2, dejalo como está.

## ¿Wazuh o Security Onion?

| Criterio | **Wazuh 4.x** ✅ | Security Onion 2.4 |
|---|---|---|
| RAM mínima razonable | ~4 GB (single-node Docker) | 16 GB solo para él (24 GB recomendado) |
| Corre en Docker dentro de Kali | Sí, oficial (`wazuh-docker`) | No; es una distro completa (VM o bare metal) |
| Enfoque | HIDS/XDR: logs, FIM, vulnerabilidades, SCA, active response | NSM: Zeek, Suricata, PCAP completo, hunting |
| Stack de búsqueda | Wazuh indexer (fork de OpenSearch, compatible con la API de Elastic) + Wazuh dashboard | Elasticsearch + Kibana |
| Reglas | XML propio + MITRE ATT&CK integrado | Sigma, Suricata, YARA |
| Valor en el CV | Muy pedido en SOC L1/L2 de LATAM y MSSPs | Muy valorado para threat hunting |

**Decisión:** Wazuh, porque entra en el hardware y en una sola VM. La parte de red de Security Onion la cubrimos con **Suricata** enviando `eve.json` a Wazuh. Así el lab tiene detección de host *y* de red. Un proyecto futuro del portfolio puede ser "Security Onion + PCAP hunting" en una VM aparte.

> Sobre "Elastic": el Wazuh indexer es un fork de OpenSearch (que a su vez viene de Elasticsearch 7.10). Las consultas DQL/KQL, los saved objects y las visualizaciones funcionan igual que en Kibana. Wazuh también puede enviar alertas a un Elastic Stack real con Filebeat, pero eso duplica el consumo de RAM y no suma para este lab.

## Diseño de red

```
┌──────────────────────── Windows 11 (host) ────────────────────────┐
│                                                                    │
│  ┌──────────────────── VM Kali (VirtualBox) ─────────────────────┐ │
│  │  eth0: NAT de VirtualBox (solo para apt/docker pull)          │ │
│  │                                                               │ │
│  │  Servicios en Kali:                                           │ │
│  │   • wazuh-agent "kali-soclab"  → 127.0.0.1:1514               │ │
│  │   • auditd (ve procesos de todos los contenedores)            │ │
│  │   • Suricata  af-packet en br-soclab                          │ │
│  │   • Herramientas de ataque: nmap, hydra, sqlmap, msfconsole   │ │
│  │                                                               │ │
│  │  Docker red default (con internet)                            │ │
│  │   └ wazuh.manager / wazuh.indexer / wazuh.dashboard           │ │
│  │       publicados en 443, 1514, 1515, 55000 de Kali            │ │
│  │                                                               │ │
│  │  Docker red "soclab_net" 172.30.0.0/24  internal: true        │ │
│  │  bridge: br-soclab   gateway (Kali): 172.30.0.1               │ │
│  │   ├ dvwa             172.30.0.20  (Apache/PHP/MySQL)          │ │
│  │   ├ victim-ssh       172.30.0.30  (OpenSSH, claves débiles)   │ │
│  │   └ metasploitable2  172.30.0.40  (vsftpd, samba, distcc…)    │ │
│  └───────────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### Reglas de aislamiento

1. `soclab_net` es `internal: true`: Docker no le da NAT ni ruta a internet. Una víctima comprometida no puede salir.
2. La VM Kali usa **NAT** de VirtualBox (no "Adaptador puente"): la LAN de tu casa no ve los servicios vulnerables.
3. Las víctimas no publican puertos (`ports:`) en Kali. Solo se alcanzan desde Kali por IP interna.
4. Antes de atacar podés incluso desconectar el cable virtual de eth0 (Dispositivos → Red → desconectar), el lab sigue funcionando.

## Flujo de telemetría

```
 ataque (Kali) ──► víctima (contenedor)
                    │  logs en volumen ./lab/logs/*  ─┐
                    │  procesos ──► auditd (kernel) ──┤
 tráfico en br-soclab ──► Suricata eve.json ──────────┤
                                                       ▼
                                          wazuh-agent (Kali)
                                                       │ 1514/tcp
                                                       ▼
                                 wazuh.manager: decoders + reglas (local_rules.xml)
                                                       │ alertas
                                                       ▼
                                 wazuh.indexer (índice wazuh-alerts-4.x-*)
                                                       ▼
                                 wazuh.dashboard: dashboards SOCLAB
```
