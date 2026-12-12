# 06 · Respuesta a incidentes

## Active Response (bloqueo automático)

Wazuh puede ejecutar `firewall-drop` en el agente cuando dispara una regla. En este lab **el atacante y el agente son la misma máquina (Kali)**, así que bloquear 172.30.0.1 cortaría tu propio acceso a las víctimas. Por eso el bloque viene comentado en [`ossec-manager-snippets.conf`](../configs/wazuh/manager/ossec-manager-snippets.conf).

Cómo probarlo igual: atacá desde un contenedor (`docker run --rm -it --network soclab_net kalilinux/kali-rolling`) y aplicá la respuesta sobre la regla 100101. Documentá el antes y el después.

## Playbook L1: fuerza bruta SSH con login exitoso (100103)

1. **Triage (5 min):** confirmar IP origen, cuenta comprometida, hora del primer fallo y del éxito.
2. **Alcance:** buscar en Discover `data.srcip: <IP>` ± 1 h. ¿Hubo `sudo` (5402)? ¿`useradd` (100121)? ¿Conexiones nuevas en Suricata?
3. **Contención:** deshabilitar la cuenta (`usermod -L admin`), matar la sesión (`pkill -u admin`), bloquear la IP.
4. **Erradicación:** borrar cuentas creadas por el atacante, rotar credenciales, revisar `~/.ssh/authorized_keys`.
5. **Recuperación y lecciones:** exigir llaves SSH, `fail2ban`/active response, MFA.

## Plantilla de reporte de incidente

```markdown
# INC-2026-XXX · <título corto>

| Campo | Valor |
|---|---|
| Fecha/hora detección | |
| Detectado por | Regla Wazuh <id> / analista |
| Severidad | Baja / Media / Alta / Crítica |
| Activos afectados | |
| Estado | Abierto / Contenido / Cerrado |

## Resumen ejecutivo
(3-4 líneas para alguien no técnico)

## Línea de tiempo
| Hora | Fuente | Evento | MITRE |
|---|---|---|---|

## Indicadores de compromiso (IoC)
- IPs:
- Usuarios:
- Archivos / hashes:

## Acciones de contención y erradicación

## Causa raíz

## Recomendaciones
```

Guardá cada reporte que hagas en `docs/incidentes/` del repo: demuestra que sabés comunicar, no solo configurar.
