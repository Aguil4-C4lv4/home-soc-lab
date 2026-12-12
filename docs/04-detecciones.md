# 04 · Detecciones y mapeo MITRE ATT&CK

Todas las reglas propias están en [`configs/wazuh/manager/local_rules.xml`](../configs/wazuh/manager/local_rules.xml), en el rango **100100–100199** y con el grupo `soclab` (así las filtrás con `rule.groups: soclab`).

## Matriz de detección

| ID | Nivel | Fuente | Lógica | MITRE | Escenario |
|---|---|---|---|---|---|
| 100101 | 12 | auth.log | 8+ `5760` (password fallida) misma IP en 60 s | T1110.001 | E2 |
| 100102 | 10 | auth.log | 8+ `5710` (usuario inexistente) misma IP en 60 s | T1110.001, T1087 | E2 |
| 100103 | 15 | auth.log | Login exitoso desde una IP que disparó 100101/100102 en los últimos 5 min | T1110.001, T1078 | E2 |
| 100121 | 10 | auth.log | Hereda `5902` (useradd) | T1136.001 | E3 |
| 100110 | 12 | access.log | URI con `UNION SELECT`, `sleep(`, `benchmark(`, `' OR`, `information_schema` | T1190 | E5 |
| 100112 | 10 | access.log | URI con `<script`, `javascript:`, `onerror=` | T1190, T1059.007 | E6 |
| 100114 | 11 | access.log | `../` repetido, `/etc/passwd`, `php://filter`, `file://` | T1190, T1083 | E6 |
| 100113 | 8 | access.log | User-Agent de sqlmap, nikto, gobuster, ffuf… | T1595.002 | E4, E5 |
| 100120 | 12 | auditd | `execve` con `euid=33` (www-data) | T1059.004, T1505.003 | E7, E8 |
| 100122 | 14 | auditd | Lo anterior y el ejecutable es nc/socat/python/perl/php | T1059.004, T1505.003, T1071 | E8 |
| 100130 | 9 | Suricata | Cualquier firma `SOCLAB*` | — | — |
| 100131 | 8 | Suricata | Firma 9000005: 60+ SYN en 10 s desde la misma IP | T1046 | E1 |
| 100132 | 12 | Suricata | Firmas 9000001/2: SQLi en URI, command injection en el body | T1190 | E5, E7 |
| 100133 | 14 | Suricata | Firmas 9000003/4: backdoor vsftpd 2.3.4 | T1190, T1059.004 | E9 |
| 100134 | 7 | Suricata | Cualquier firma ET Open `ET SCAN*` | T1046 | E1 |
| 100150 | 12 | Sysmon 1 | `powershell.exe -enc <base64>` | T1059.001, T1027 | Fase 2 |
| 100151 | 14 | Sysmon 10 | Acceso a `lsass.exe` desde un proceso no habitual | T1003.001 | Fase 2 |
| 100152 | 10 | Sysmon 1 | `schtasks.exe /create` | T1053.005 | Fase 2 |
| 100153 | 10 | Sysmon 13 | Escritura en `…\CurrentVersion\Run` | T1547.001 | Fase 2 |
| 100160 | 12 | Security | Event ID 1102 (log borrado) | T1070.001 | Fase 2 |
| 100161 | 12 | Security | 8+ `60122` (logon fallido) misma IP en 60 s | T1110.001 | Fase 2 |

Las detecciones nativas de Wazuh que también vas a ver: `5710/5760` (SSH), `5402` (sudo), `5902` (useradd), `31101/31151` (web 4xx / múltiples errores), `554` (FIM, archivo agregado) y `86601` (alertas Suricata genéricas).

## Cómo probar una regla sin atacar: `wazuh-logtest`

```bash
docker exec -it single-node-wazuh.manager-1 /var/ossec/bin/wazuh-logtest
```

Pegá cada línea y fijate en *Phase 3* qué `id` y `level` devuelve.

**SSH (pegala 8 veces seguidas; logtest mantiene el estado de la sesión):**
```
Dec 10 14:02:11 victim-ssh sshd[123]: Failed password for admin from 172.30.0.1 port 51234 ssh2
```
Esperado: las primeras devuelven `5760`, la octava `100101`.

**SQLi:**
```
172.30.0.1 - - [10/Dec/2026:14:05:00 +0000] "GET /vulnerabilities/sqli/?id=1%27+UNION+SELECT+user%2Cpassword+FROM+users%23&Submit=Submit HTTP/1.1" 200 1500 "-" "Mozilla/5.0"
```
Esperado: `100110`.

**Usuario nuevo:**
```
Dec 10 14:10:00 victim-ssh useradd[456]: new user: name=backup-svc, UID=1003, GID=1003, home=/home/backup-svc, shell=/bin/bash, from=/dev/pts/0
```
Esperado: `100121`.

**auditd (www-data ejecuta `nc`):**
```
type=SYSCALL msg=audit(1765375200.123:456): arch=c000003e syscall=59 success=yes exit=0 a0=55d0 a1=55d1 a2=55d2 a3=0 items=2 ppid=100 pid=200 auid=4294967295 uid=33 gid=33 euid=33 suid=33 fsuid=33 egid=33 sgid=33 fsgid=33 tty=(none) ses=4294967295 comm="nc" exe="/usr/bin/nc" key="soclab_www_exec"
```
Esperado: `100122`.

**Suricata (eve.json):**
```
{"timestamp":"2026-12-10T14:20:00.000000+0000","event_type":"alert","src_ip":"172.30.0.1","src_port":40000,"dest_ip":"172.30.0.40","dest_port":6200,"proto":"TCP","alert":{"action":"allowed","gid":1,"signature_id":9000004,"rev":1,"signature":"SOCLAB conexion al puerto backdoor 6200 de vsftpd","category":"A Network Trojan was detected","severity":1}}
```
Esperado: `100133`.

> Si una regla no dispara, el 90 % de las veces es: (a) el decoder no extrajo el campo (mirá *Phase 2*), o (b) una regla nativa más profunda ganó. Ajustá `if_sid`/`if_group` y volvé a probar. Documentar estos ajustes en el README es oro para el portfolio.

## Falsos positivos y tuning

| Regla | Falso positivo típico | Ajuste |
|---|---|---|
| 100120 | Cron o scripts legítimos del sitio que corren como www-data | Excluir por `audit.exe` con una regla hija nivel 0 |
| 100113 | Monitoreo interno que usa curl/nmap | Lista blanca por `srcip` con `<srcip>!x.x.x.x</srcip>` |
| 100151 | Antivirus/EDR que leen LSASS | Ya se excluyen MsMpEng, svchost, wmiprvse, csrss, wininit; sumar el tuyo |
| 100131 | Escáneres de vulnerabilidades autorizados | `suppress` en Suricata por IP origen |

## Ideas para seguir sumando detecciones

- **Sigma → Wazuh:** escribí la regla en Sigma (formato estándar) y traducila; subí ambas versiones al repo.
- **Vulnerability Detection** del agente de Kali y **SCA** (CIS benchmark) para el lado de "hardening".
- **Integración con VirusTotal** (API gratuita) para hashes de archivos detectados por FIM.
