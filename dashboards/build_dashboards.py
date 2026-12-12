# Dashboards como código: genera soc-lab-dashboards.ndjson
# Uso: python3 build_dashboards.py soc-lab-dashboards.ndjson
import json, sys
IDX="wazuh-alerts-*"
out=[]
def ss(query=""):
    return json.dumps({"query":{"query":query,"language":"kuery"},"filter":[],
                       "indexRefName":"kibanaSavedObjectMeta.searchSourceJSON.index"})
def vis(vid,title,vtype,params,aggs,query="",desc=""):
    vs={"title":title,"type":vtype,"params":params,"aggs":aggs}
    refs=[] if vtype=="markdown" else [{"id":IDX,"name":"kibanaSavedObjectMeta.searchSourceJSON.index","type":"index-pattern"}]
    src=json.dumps({"query":{"query":"","language":"kuery"},"filter":[]}) if vtype=="markdown" else ss(query)
    out.append({"id":vid,"type":"visualization","references":refs,"attributes":{
        "title":title,"visState":json.dumps(vs),"uiStateJSON":"{}","description":desc,"version":1,
        "kibanaSavedObjectMeta":{"searchSourceJSON":src}}})
    return vid
count={"id":"1","enabled":True,"type":"count","schema":"metric","params":{}}
def terms(i,field,schema,size=10,label=None):
    p={"field":field,"size":size,"order":"desc","orderBy":"1","otherBucket":False,"missingBucket":False}
    if label: p["customLabel"]=label
    return {"id":str(i),"enabled":True,"type":"terms","schema":schema,"params":p}
def datehist(i,schema="segment"):
    return {"id":str(i),"enabled":True,"type":"date_histogram","schema":schema,
            "params":{"field":"timestamp","useNormalizedEsInterval":True,"interval":"auto","drop_partials":False,"min_doc_count":1,"extended_bounds":{}}}
def metric_params():
    return {"addTooltip":True,"addLegend":False,"type":"metric","metric":{"percentageMode":False,"useRanges":False,
      "colorSchema":"Green to Red","metricColorMode":"None","colorsRange":[{"from":0,"to":10000}],
      "labels":{"show":True},"invertColors":False,"style":{"bgFill":"#000","bgColor":False,"labelColor":False,"subText":"","fontSize":36}}}
def table_params(per=10):
    return {"perPage":per,"showPartialRows":False,"showMetricsAtAllLevels":False,"showTotal":False,"totalFunc":"sum","percentageCol":""}
def pie_params():
    return {"type":"pie","addTooltip":True,"addLegend":True,"legendPosition":"right","isDonut":True,
            "labels":{"show":False,"values":True,"last_level":True,"truncate":100}}
def xy_params(kind="histogram",mode="stacked",horizontal=False):
    cat_pos,val_pos=("left","bottom") if horizontal else ("bottom","left")
    return {"type":kind,"grid":{"categoryLines":False},
      "categoryAxes":[{"id":"CategoryAxis-1","type":"category","position":cat_pos,"show":True,"style":{},"scale":{"type":"linear"},
                       "labels":{"show":True,"filter":True,"truncate":100,"rotate":0},"title":{}}],
      "valueAxes":[{"id":"ValueAxis-1","name":"LeftAxis-1","type":"value","position":val_pos,"show":True,"style":{},
                    "scale":{"type":"linear","mode":"normal"},"labels":{"show":True,"rotate":0,"filter":False,"truncate":100},
                    "title":{"text":"Alertas"}}],
      "seriesParams":[{"show":True,"type":"histogram" if kind!="line" else "line","mode":mode,"data":{"label":"Alertas","id":"1"},
                       "valueAxis":"ValueAxis-1","drawLinesBetweenPoints":True,"lineWidth":2,"showCircles":True}],
      "addTooltip":True,"addLegend":True,"legendPosition":"right","times":[],"addTimeMarker":False,"labels":{"show":False},
      "thresholdLine":{"show":False,"value":10,"width":1,"style":"full","color":"#E7664C"}}
def heat_params():
    return {"type":"heatmap","addTooltip":True,"addLegend":True,"enableHover":False,"legendPosition":"right","times":[],
            "colorsNumber":5,"colorSchema":"Reds","setColorRange":False,"colorsRange":[],"invertColors":False,"percentageMode":False,
            "valueAxes":[{"show":False,"id":"ValueAxis-1","type":"value","scale":{"type":"linear","defaultYExtents":False},
                          "labels":{"show":False,"rotate":0,"overwriteColor":False,"color":"#555"}}]}

# ---------- Overview ----------
md=("### 🛡️ Home SOC Lab\n"
    "Wazuh + DVWA + victim-ssh + Metasploitable2 + Suricata, todo en Kali.\n\n"
    "**Red del lab:** 172.30.0.0/24 (sin internet)\n\n"
    "- DVWA `172.30.0.20`\n- victim-ssh `172.30.0.30`\n- Metasploitable2 `172.30.0.40`\n\n"
    "Reglas propias: `rule.groups: soclab` (IDs 100100-100199)")
o=[]
o.append(vis("soclab-md-intro","SOCLAB - Acerca del lab","markdown",{"fontSize":12,"openLinksInNewTab":False,"markdown":md},[]))
o.append(vis("soclab-metric-total","SOCLAB - Total de alertas","metric",metric_params(),[dict(count,params={"customLabel":"Alertas totales"})]))
o.append(vis("soclab-metric-high","SOCLAB - Alertas críticas (nivel >= 12)","metric",metric_params(),[dict(count,params={"customLabel":"Críticas (>=12)"})],"rule.level >= 12"))
o.append(vis("soclab-metric-custom","SOCLAB - Detecciones propias","metric",metric_params(),[dict(count,params={"customLabel":"Detecciones SOCLAB"})],"rule.groups: soclab"))
o.append(vis("soclab-timeline-severity","SOCLAB - Línea de tiempo por severidad","histogram",xy_params(),[count,datehist(2),
    {"id":"3","enabled":True,"type":"range","schema":"group","params":{"field":"rule.level","ranges":[
        {"from":0,"to":7,"label":"Baja (0-6)"},{"from":7,"to":12,"label":"Media (7-11)"},{"from":12,"to":16,"label":"Alta (12-15)"}]}}]))
o.append(vis("soclab-table-detections","SOCLAB - Detecciones propias (detalle)","table",table_params(10),
    [count,terms(2,"rule.id","bucket",20,"Regla"),terms(3,"rule.description","bucket",1,"Descripción"),terms(4,"rule.level","bucket",1,"Nivel")],"rule.groups: soclab"))
o.append(vis("soclab-bar-attackers","SOCLAB - Top IPs atacantes (logs)","horizontal_bar",xy_params("histogram","normal",True),
    [count,terms(2,"data.srcip","segment",10,"IP origen")],"rule.level >= 5"))
o.append(vis("soclab-pie-agents","SOCLAB - Alertas por agente / fuente","pie",pie_params(),
    [count,terms(2,"agent.name","segment",10),terms(3,"decoder.name","segment",8)]))
o.append(vis("soclab-table-auth","SOCLAB - Fallos de autenticación","table",table_params(10),
    [count,terms(2,"data.srcip","bucket",10,"IP origen"),terms(3,"data.dstuser","bucket",10,"Usuario")],
    "rule.groups: authentication_failed or rule.groups: authentication_failures"))

# ---------- MITRE ----------
m=[]
m.append(vis("soclab-pie-tactics","SOCLAB - Tácticas MITRE ATT&CK","pie",pie_params(),[count,terms(2,"rule.mitre.tactic","segment",14)],"rule.mitre.id: *"))
m.append(vis("soclab-table-techniques","SOCLAB - Técnicas MITRE detectadas","table",table_params(15),
    [count,terms(2,"rule.mitre.id","bucket",30,"ID"),terms(3,"rule.mitre.technique","bucket",1,"Técnica"),terms(4,"rule.mitre.tactic","bucket",3,"Táctica")],"rule.mitre.id: *"))
m.append(vis("soclab-heatmap-techniques","SOCLAB - Mapa de calor técnicas vs tiempo","heatmap",heat_params(),
    [count,datehist(2),terms(3,"rule.mitre.technique","group",12)],"rule.mitre.id: *"))
m.append(vis("soclab-line-killchain","SOCLAB - Progresión del ataque por táctica","line",xy_params("line","normal"),
    [count,datehist(2),terms(3,"rule.mitre.tactic","group",8)],"rule.groups: soclab"))

# ---------- IDS ----------
n=[]
n.append(vis("soclab-table-signatures","SOCLAB - Firmas Suricata disparadas","table",table_params(15),
    [count,terms(2,"data.alert.signature","bucket",25,"Firma"),terms(3,"data.alert.severity","bucket",3,"Severidad")],"decoder.name: json and data.event_type: alert"))
n.append(vis("soclab-table-flows","SOCLAB - Origen → destino (IDS)","table",table_params(10),
    [count,terms(2,"data.src_ip","bucket",10,"Origen"),terms(3,"data.dest_ip","bucket",10,"Destino"),terms(4,"data.dest_port","bucket",10,"Puerto")],"data.event_type: alert"))
n.append(vis("soclab-bar-ports","SOCLAB - Puertos más atacados","histogram",xy_params(),
    [count,terms(2,"data.dest_port","segment",15,"Puerto destino")],"data.event_type: alert"))
n.append(vis("soclab-timeline-ids","SOCLAB - Alertas IDS en el tiempo","histogram",xy_params(),
    [count,datehist(2),terms(3,"data.alert.category","group",6)],"data.event_type: alert"))

# ---------- Saved search ----------
out.append({"id":"soclab-search-critical","type":"search","references":[{"id":IDX,"name":"kibanaSavedObjectMeta.searchSourceJSON.index","type":"index-pattern"}],
  "attributes":{"title":"SOCLAB - Alertas críticas para triage","description":"Nivel >= 10, más recientes primero",
    "hits":0,"columns":["agent.name","rule.id","rule.level","rule.description","rule.mitre.id","data.srcip"],
    "sort":[["timestamp","desc"]],"version":1,
    "kibanaSavedObjectMeta":{"searchSourceJSON":ss("rule.level >= 10")}}})

def dashboard(did,title,desc,layout,query=""):
    panels=[];refs=[]
    for i,(vid,x,y,w,h) in enumerate(layout):
        panels.append({"version":"2.13.0","gridData":{"x":x,"y":y,"w":w,"h":h,"i":str(i+1)},"panelIndex":str(i+1),
                       "embeddableConfig":{},"panelRefName":f"panel_{i}"})
        refs.append({"id":vid,"name":f"panel_{i}","type":"search" if vid.startswith("soclab-search") else "visualization"})
    out.append({"id":did,"type":"dashboard","references":refs,"attributes":{
        "title":title,"description":desc,"hits":0,"panelsJSON":json.dumps(panels),
        "optionsJSON":json.dumps({"hidePanelTitles":False,"useMargins":True}),"version":1,
        "timeRestore":True,"timeFrom":"now-24h","timeTo":"now","refreshInterval":{"pause":False,"value":30000},
        "kibanaSavedObjectMeta":{"searchSourceJSON":json.dumps({"query":{"query":query,"language":"kuery"},"filter":[]})}}})

dashboard("soclab-dash-overview","SOCLAB - 1. Overview del SOC","Estado general del lab: volumen, severidad, detecciones propias y atacantes",[
  ("soclab-md-intro",0,0,12,12),("soclab-metric-total",12,0,12,6),("soclab-metric-high",24,0,12,6),("soclab-metric-custom",36,0,12,6),
  ("soclab-pie-agents",12,6,36,6),
  ("soclab-timeline-severity",0,12,48,14),
  ("soclab-table-detections",0,26,30,16),("soclab-bar-attackers",30,26,18,16),
  ("soclab-table-auth",0,42,24,14),("soclab-search-critical",24,42,24,14)])
dashboard("soclab-dash-mitre","SOCLAB - 2. MITRE ATT&CK","Cobertura y progresión del ataque según MITRE ATT&CK",[
  ("soclab-pie-tactics",0,0,18,16),("soclab-table-techniques",18,0,30,16),
  ("soclab-heatmap-techniques",0,16,48,16),("soclab-line-killchain",0,32,48,14)])
dashboard("soclab-dash-ids","SOCLAB - 3. Red / IDS (Suricata)","Detecciones de red sobre br-soclab",[
  ("soclab-timeline-ids",0,0,48,12),("soclab-table-signatures",0,12,28,16),("soclab-table-flows",28,12,20,16),
  ("soclab-bar-ports",0,28,48,12)])

with open(sys.argv[1],"w",encoding="utf-8") as f:
    for o_ in out: f.write(json.dumps(o_,ensure_ascii=False)+"\n")
print(len(out),"objetos")
