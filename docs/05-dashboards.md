# 05 · Dashboards propios

Archivo: [`dashboards/soc-lab-dashboards.ndjson`](../dashboards/soc-lab-dashboards.ndjson) (21 saved objects: 16 visualizaciones, 1 búsqueda guardada y 3 dashboards). Se genera con [`build_dashboards.py`](../dashboards/build_dashboards.py), o sea que los dashboards son **código versionado**: si cambiás un panel, regenerás el ndjson y lo commiteás.

## Importar

☰ → *Dashboards Management* → *Saved objects* → *Import* → elegí el `.ndjson` → *Automatically overwrite*. Si pide un index pattern, elegí `wazuh-alerts-*`.

## SOCLAB - 1. Overview del SOC

| Panel | Tipo | Consulta / agregación | Para qué sirve |
|---|---|---|---|
| Acerca del lab | Markdown | — | Contexto: IPs y rango de reglas |
| Total de alertas | Métrica | count | Volumen general |
| Alertas críticas | Métrica | `rule.level >= 12` | Lo que un L1 atiende primero |
| Detecciones propias | Métrica | `rule.groups: soclab` | Efectividad de tus reglas |
| Alertas por agente / fuente | Dona | `agent.name` › `decoder.name` | De dónde viene la telemetría |
| Línea de tiempo por severidad | Barras apiladas | date_histogram × rango de `rule.level` (Baja/Media/Alta) | Picos = actividad de ataque |
| Detecciones propias (detalle) | Tabla | `rule.id`, `rule.description`, `rule.level` | Qué regla disparó y cuántas veces |
| Top IPs atacantes | Barras horizontales | `data.srcip` (nivel ≥ 5) | Priorizar origen |
| Fallos de autenticación | Tabla | `data.srcip` × `data.dstuser` | Fuerza bruta y usuarios objetivo |
| Alertas críticas para triage | Búsqueda guardada | `rule.level >= 10` | Cola de trabajo del analista |

## SOCLAB - 2. MITRE ATT&CK

| Panel | Tipo | Agregación |
|---|---|---|
| Tácticas MITRE ATT&CK | Dona | `rule.mitre.tactic` |
| Técnicas detectadas | Tabla | `rule.mitre.id` › `rule.mitre.technique` › `rule.mitre.tactic` |
| Mapa de calor técnicas vs tiempo | Heatmap | date_histogram × `rule.mitre.technique` |
| Progresión del ataque por táctica | Líneas | date_histogram × `rule.mitre.tactic` (solo SOCLAB) |

Después del escenario E10, este dashboard muestra la kill chain completa: reconocimiento → acceso a credenciales → persistencia → ejecución.

## SOCLAB - 3. Red / IDS (Suricata)

| Panel | Tipo | Agregación |
|---|---|---|
| Alertas IDS en el tiempo | Barras | date_histogram × `data.alert.category` |
| Firmas Suricata disparadas | Tabla | `data.alert.signature` › `data.alert.severity` |
| Origen → destino | Tabla | `data.src_ip` › `data.dest_ip` › `data.dest_port` |
| Puertos más atacados | Barras | `data.dest_port` |

## Exportar tus cambios

Si modificás paneles a mano en la UI: *Saved objects* → seleccioná los `SOCLAB -` → *Export* (incluí objetos relacionados) → reemplazá el `.ndjson` del repo.

## Para el portfolio

- Capturá cada dashboard **después** de E10, con el rango de tiempo de la sesión de ataque.
- Guardalas en `images/` y referencialas en el README (`![Overview](images/overview.png)`).
