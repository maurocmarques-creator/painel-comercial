"""Gera gerot-AAAA-MM.html (GEROT: frete total por unidade, grupo/vendedor, clientes e servicos) a partir de dados/AAAA-MM.
Uso: python atualiza_gerot.py [AAAA-MM] [--saida arquivo.html]. Mesmas regras de atualiza_painel.py. Modelo: modelo_gerot.html"""
import sys, os, re, datetime, calendar
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atualiza_painel import CFG, MESES, carrega, dias_uteis, grupo, num, ROOT, HERE

COR = {"MATRIZ": "#58a6ff", "FILIAL": "#3fb950"}
GRAD = {"MATRIZ": "#1f6feb,#58a6ff", "FILIAL": "#238636,#3fb950"}
R = lambda x: "R$" + num(x, 0)
P1 = lambda x: num(x, 1) + "%"
ALIAS_SERV = {"RS_ECONOMICO_300": "RS_ECON._300", "PERSONALIZADO_L 3/4": "PERS. L 3/4", "SERVICO LOGISTICO": "SERV. LOGISTICO",
              "SUBCONTRATO_EXPRESSO": "SUBCONT. EXPRESSO", "SUBCONTRATO_ECONOMICO": "SUBCONT. ECONOMICO", "LEAL DISTRIBUICAO": "LEAL DISTRIBUICAO"}
CORES_SERV = ["#bc8cff", "#f0883e", "#3fb950", "#ffd700", "#58a6ff", "#56d4ce", "#8b949e", "#8b949e", "#8b949e"]
FAT_RGBA = {"CORPORATIVO": "rgba(188,140,255,0.75)", "OUTROS": "rgba(139,148,158,0.55)", "TIAGO": "rgba(63,185,80,0.75)", "URIEL": "rgba(88,166,255,0.75)", "CAIO": "rgba(86,212,206,0.65)"}
NF_RGBA = {"CORPORATIVO": "rgba(188,140,255,0.65)", "OUTROS": "rgba(139,148,158,0.5)", "TIAGO": "rgba(63,185,80,0.65)", "URIEL": "rgba(88,166,255,0.65)", "CAIO": "rgba(86,212,206,0.6)"}


def inicial(nome):
    return "".join(w[0] for w in nome.split()[:2]).upper()


def chip(acima, outros=False):
    if acima:
        return f'<span style="background:rgba(63,185,80,0.15);color:#3fb950;border:1px solid rgba(63,185,80,0.3);border-radius:20px;padding:3px 12px;font-size:11px;font-weight:700;">{"🚀" if outros else "🏆"} acima</span>'
    return '<span style="background:rgba(240,136,62,0.15);color:#f0883e;border:1px solid rgba(240,136,62,0.3);border-radius:20px;padding:3px 12px;font-size:11px;font-weight:700;">⚠️ abaixo</span>'


def patch_chart(html, cid, fn):
    i = html.index(f"getElementById('{cid}')")
    j = html.find("new Chart(", i)
    j = html.index("</script>", i) if j < 0 else j
    return html[:i] + fn(html[i:j]) + html[j:]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    saida = sys.argv[sys.argv.index("--saida") + 1] if "--saida" in sys.argv else None
    if saida:
        args = [a for a in args if a != saida]
    mes = args[0] if args else (datetime.date.today() - datetime.timedelta(days=1)).strftime("%Y-%m")
    ano, m = int(mes[:4]), int(mes[5:])
    d = carrega(mes)
    d["SERVICO"] = d["SERVICO"].fillna("SEM SERVICO")
    ate = d.dia.max().date()
    FER = CFG["feriados"]
    fer = set(FER)
    total_du = len(dias_uteis(ano, m, fer))
    metas = CFG["metas"]
    meta_tot = sum(metas.values())

    def prox(x):
        x = x.date()
        while x.weekday() >= 5 or x.isoformat() in fer:
            x += datetime.timedelta(days=1)
        return x
    d["du"] = d.dia.map(prox)
    dias = sorted(d.du.unique())
    k = len(dias)
    ideal = k / total_du * 100
    dd = lambda x: x.strftime("%d/%m/%Y")
    rot = [x.strftime("%d/%m") for x in dias]
    fer_txt = " · ".join(f"{datetime.date.fromisoformat(f).strftime('%d/%m')} {FER[f]}" for f in sorted(fer) if f.startswith(mes))
    fer_curto = fer_txt.split(" (")[0]
    un = {}
    for u in metas:
        s = d[d.U == u]
        f = s["FRETE TOTAL"].sum()
        acum = s.groupby("du")["FRETE TOTAL"].sum().reindex(dias).fillna(0).cumsum()
        un[u] = dict(n=len(s), f=f, p=f / metas[u] * 100, acum=[round(x) for x in acum], ideal=[round(metas[u] * (i + 1) / total_du) for i in range(k)])
    f_tot = un["MATRIZ"]["f"] + un["FILIAL"]["f"]
    n_tot = un["MATRIZ"]["n"] + un["FILIAL"]["n"]
    ok = lambda p: p >= ideal
    cor = lambda p: "#3fb950" if ok(p) else "#d29922"

    html = open(os.path.join(HERE, "modelo_gerot.html"), encoding="utf-8").read()

    def unit_card(u, nome, sub):
        x = un[u]
        sup = x["p"] - ideal
        bg = "rgba(63,185,80,0.1)" if ok(x["p"]) else "rgba(210,153,34,0.1)"
        return f'''    <div class="unit-card {u.lower()}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:4px;">
        <div><div style="font-size:18px;font-weight:700;color:{COR[u]};">{nome}</div><div style="font-size:11px;color:var(--muted);">{sub}</div></div>
        <div style="font-size:28px;font-weight:900;padding:6px 16px;border-radius:10px;background:{bg};color:{cor(x["p"])};">{num(x["p"], 2)}% {"✅" if ok(x["p"]) else "⚠️"}</div>
      </div>
      <div class="unit-metrics">
        <div class="unit-metric"><div class="m-label">Frete Total</div><div class="m-value" style="color:{cor(x["p"])};">{R(x["f"])}</div></div>
        <div class="unit-metric"><div class="m-label">Meta {MESES[m][:3]}</div><div class="m-value" style="color:#8b949e;">{R(metas[u])}</div></div>
        <div class="unit-metric"><div class="m-label">Falta</div><div class="m-value" style="color:#8b949e;">{R(max(metas[u] - x["f"], 0))}</div></div>
        <div class="unit-metric"><div class="m-label">NFs</div><div class="m-value" style="color:{cor(x["p"])};">{num(x["n"], 0)}</div></div>
      </div>
      <div style="position:relative;margin-top:16px;">
        <div class="progress-track"><div class="progress-fill" style="width:{min(x["p"], 100):.2f}%;background:linear-gradient(90deg,{GRAD[u]});"></div></div>
        <div style="position:absolute;left:{ideal:.2f}%;top:0;height:8px;width:2px;background:rgba(255,255,255,0.4);border-radius:1px;"></div>
        <div style="display:flex;justify-content:space-between;margin-top:5px;font-size:10px;color:#8b949e;"><span>0%</span><span style="color:{cor(x["p"])};">Ritmo ideal: {P1(ideal)} · {"Superávit" if sup >= 0 else "Déficit"}: {"+" if sup >= 0 else ""}{num(sup)}%</span><span>100%</span></div>
      </div>
    </div>
'''
    p_tot = f_tot / meta_tot * 100
    topo = f'''<div class="header">
  <div style="display:flex;align-items:center;gap:16px;">
    <div class="gerot-badge">GEROT</div>
    <div>
      <div style="font-size:20px;font-weight:700;">Gerenciamento de Resultados Operacionais</div>
      <div style="font-size:13px;color:#8b949e;margin-top:2px;">PortoEx Logística — MATRIZ + FILIAL SP · Frete Total (col. 120){" · " + fer_txt if fer_txt else ""}</div>
    </div>
  </div>
  <div style="text-align:right;">
    <div style="font-size:22px;font-weight:700;color:var(--blue);">{MESES[m][:3].upper()} {ano}</div>
    <div style="font-size:12px;color:#8b949e;">Atualizado: {dd(datetime.date.today())} (dados até {dd(ate)[:5]})</div>
    <div class="badge-partial">{k} de {total_du} dias úteis ({P1(ideal)})</div>
  </div>
</div>

<div class="container">

  <!-- 01 UNIDADES -->
  <div class="section-title"><span class="dot" style="background:#58a6ff;"></span>01 · Frete Total por Unidade</div>

  <div class="unit-cards">
{unit_card("MATRIZ", "MATRIZ", "AZ PortoEx + PEX Logística")}
{unit_card("FILIAL", "FILIAL SP", "AZ Filial + PTX Transporte")}  </div>

  <div style="background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px 24px;margin-bottom:20px;display:flex;gap:32px;align-items:center;flex-wrap:wrap;">
    <div style="font-size:13px;color:var(--muted);">📊 Consolidado Total</div>
    <div style="font-size:22px;font-weight:800;">{R(f_tot)} <span style="font-size:14px;color:#8b949e;font-weight:400;">/ {R(meta_tot)}</span></div>
    <div style="font-size:18px;font-weight:700;color:{cor(p_tot)};">{P1(p_tot)} da meta total</div>
    <div style="flex:1;min-width:200px;">
      <div style="height:8px;background:#21262d;border-radius:4px;position:relative;">
        <div style="width:{min(p_tot, 100):.2f}%;height:100%;background:linear-gradient(90deg,#238636,#3fb950);border-radius:4px;"></div>
        <div style="position:absolute;left:{ideal:.2f}%;top:0;height:8px;width:2px;background:rgba(255,255,255,0.4);"></div>
      </div>
      <div style="font-size:10px;color:#8b949e;margin-top:4px;">Ideal: {P1(ideal)} · R${num(f_tot / n_tot, 2)} ticket médio · {num(n_tot, 0)} NFs · {num(n_tot / k)} NFs/dia</div>
    </div>
  </div>

  <div class="chart-card" style="margin-bottom:20px;">
    <h3>Frete Total Acumulado vs Ritmo Ideal — {total_du} dias úteis em {MESES[m]}{" (" + fer_curto + ")" if fer_curto else ""}</h3>
    <div style="height:240px;"><canvas id="chartEvolucao"></canvas></div>
  </div>

  '''
    # grupos / vendedores
    d["G"] = d.VENDEDOR.map(grupo)
    d["V"] = d.VENDEDOR.fillna("SEM VENDEDOR")
    grupos = {}
    for g, c in CFG["grupos"].items():
        s = d[d.G == g]
        f = s["FRETE TOTAL"].sum()
        meta = meta_tot * c["share"]
        grupos[g] = dict(c=c, n=len(s), f=f, meta=meta, p=f / meta * 100, s=s)
    ordem = sorted(grupos, key=lambda g: -grupos[g]["p"])
    rank = {g: i + 1 for i, g in enumerate(ordem)}
    cards = ""
    for gi, (g, x) in enumerate(grupos.items()):
        c = x["c"]
        out = g == "OUTROS"
        nome_extra = f"{c['rotulo'] if g == 'CORPORATIVO' else 'VANSUL · CA · HOPPE'} · {num(x['n'], 0)} NFs" if g in ("CORPORATIVO", "OUTROS") else f"{num(x['n'], 0)} NFs"
        sup = x["p"] - ideal
        marca = "" if out else f'\n        <div style="position:absolute;left:{ideal:.2f}%;top:-5px;height:24px;width:2px;background:rgba(255,255,255,0.4);border-radius:1px;"></div>'
        fim = "meta superada!" if (out and x["p"] >= 100) else f'{"superávit" if sup >= 0 else "déficit"}: {"+" if sup >= 0 else ""}{num(sup)}%'
        borda = "" if gi == len(grupos) - 1 else "border-bottom:1px solid rgba(48,54,61,0.5);"
        cards += f'''    <div style="padding:18px 24px 16px;{borda}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
        <div>
          <span style="font-size:16px;font-weight:800;letter-spacing:0.5px;color:{c["cor"]};">{g}</span>
          <span style="font-size:10px;color:var(--muted);margin-left:10px;">{nome_extra}</span>
          <div style="margin-top:3px;"><span style="font-size:12px;color:#8b949e;">{R(x["f"])}</span> <span style="font-size:10px;color:var(--muted);">/ meta {R(x["meta"])} ({c["share"] * 100:.0f}%)</span></div>
        </div>
        <span style="font-size:40px;font-weight:900;color:{cor(x["p"])};line-height:1;">{num(x["p"], 1 if x["p"] >= 100 else 2)}%</span>
      </div>
      <div style="position:relative;height:14px;background:#0d1117;border-radius:7px;margin-bottom:10px;">
        <div style="width:{min(x["p"], 100):.2f}%;height:100%;background:linear-gradient(90deg,{c["grad"][0]},{c["grad"][1]});border-radius:7px;"></div>{marca}
      </div>
      <div style="display:flex;align-items:center;gap:10px;">
        {chip(ok(x["p"]), out)}
        <span style="font-size:11px;color:var(--muted);">meta individual: {c["share"] * 100:.0f}% da meta mensal · {fim}</span>
      </div>
    </div>

'''
    vend = f'''<!-- 02 VENDEDORES -->
  <div class="section-title"><span class="dot" style="background:#bc8cff;"></span>02 · Meta Individual por Grupo / Vendedor — Ideal: {P1(ideal)} ({k}/{total_du} dias)</div>

  <div style="background:var(--card);border:1px solid var(--border);border-radius:16px;overflow:hidden;margin-bottom:20px;">

    <div style="padding:13px 24px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;background:rgba(255,255,255,0.02);">
      <span style="font-size:11px;color:var(--muted);">Realizado acumulado 01/{m:02d} a {dd(ate)} · comparado à meta individual</span>
      <span style="font-size:11px;color:var(--muted);display:flex;align-items:center;gap:6px;">
        <span style="display:inline-block;width:16px;height:2px;background:rgba(255,255,255,0.35);"></span>
        linha | = ideal ({P1(ideal)})
      </span>
    </div>

{cards}  </div>

  <div class="charts-2col">
    <div class="chart-card"><h3>Frete Total por Grupo (R$)</h3><div style="height:280px;"><canvas id="chartVendFat"></canvas></div></div>
    <div class="chart-card"><h3>Volume de NFs por Grupo</h3><div style="height:280px;"><canvas id="chartVendNF"></canvas></div></div>
  </div>

'''
    # tabela
    ordrot = {1: "#ffd700", 2: "#c0c0c0", 3: "#cd7f32"}
    linhas = ""
    for g, x in grupos.items():
        c = x["c"]
        out = g == "OUTROS"
        r = rank[g]
        rk = f'<strong style="color:{ordrot[r]};">{r}º</strong>' if r in ordrot else f'<span style="color:#8b949e;">{r}º</span>'
        fundo = {"CORPORATIVO": "rgba(188,140,255,0.07)", "OUTROS": "rgba(139,148,158,0.05)"}.get(g, "")
        tipo = {"CORPORATIVO": ("tag-corp", "Grupo (65%)"), "OUTROS": ("tag-outros", "Outros (2%)")}.get(g, ("tag-ind", f"Individual ({c['share'] * 100:.0f}%)"))
        tag = f'<span class="tag {tipo[0]}"' + ('' if g != "CAIO" else ' style="background:rgba(86,212,206,0.15);color:#56d4ce;"') + f'>{tipo[1]}</span>'
        if g == "CORPORATIVO":
            nome = f'<div class="vend-row-name"><div class="avatar" style="background:rgba(188,140,255,0.2);color:#bc8cff;">👥</div><strong style="color:#bc8cff;font-size:14px;">CORPORATIVO</strong></div>\n            <div style="font-size:10px;color:var(--muted);margin-left:44px;margin-top:2px;">{c["rotulo"]}</div>'
        elif out:
            nome = '<div class="vend-row-name"><div class="avatar" style="background:rgba(139,148,158,0.15);color:#8b949e;font-size:16px;font-weight:900;">+</div><strong style="color:#8b949e;">OUTROS</strong></div>'
        else:
            nome = f'<div class="vend-row-name"><div class="avatar" style="background:{c["cor"]}26;color:{c["cor"]};">{g[:2]}</div>{g}</div>'
        sup = x["p"] - ideal
        sub = "Meta superada 🚀" if (out and x["p"] >= 100) else f'{"Superávit" if sup >= 0 else "Déficit"}: {"+" if sup >= 0 else ""}{num(sup)}%'
        marca = "" if out else f'\n              <div style="position:absolute;left:{ideal:.2f}%;top:0;height:6px;width:2px;background:rgba(255,255,255,0.35);"></div>'
        prog = (f'<div class="bar-track"><div class="bar-fill" style="width:{min(x["p"], 100):.2f}%;background:{c["cor"]};"></div></div>\n            <div style="font-size:9px;color:{"#3fb950" if out else "#8b949e"};margin-top:3px;">{sub}</div>' if out else
                f'<div style="position:relative;">\n              <div class="bar-track"><div class="bar-fill" style="width:{min(x["p"], 100):.2f}%;background:{c["cor"]};"></div></div>{marca}\n            </div>\n            <div style="font-size:9px;color:#8b949e;margin-top:3px;">{sub}</div>')
        linhas += f'''        <tr style="{"background:" + fundo + ";" if fundo else ""}">
          <td style="text-align:center;">{rk}</td>
          <td>{nome}</td>
          <td>{tag}</td>
          <td class="text-right"><strong>{num(x["n"], 0)}</strong></td>
          <td class="text-right" style="color:{c["cor"]};font-weight:700;">{R(x["f"])}</td>
          <td class="text-right" style="color:#8b949e;">{R(x["meta"])}</td>
          <td class="text-right"><strong style="color:{cor(x["p"])};font-size:14px;">{num(x["p"], 1 if x["p"] >= 100 else 2)}% {"🚀" if out and x["p"] >= 100 else ("✅" if ok(x["p"]) else "⚠️")}</strong></td>
          <td>
            {prog}
          </td>
        </tr>
'''
        if out:
            sv = x["s"].groupby("V").agg(n=("MD", "count"), f=("FRETE TOTAL", "sum")).sort_values("f", ascending=False)
            top, resto = sv.head(5), sv.iloc[5:]
            subs = [(nm, int(r.n), r.f) for nm, r in top.iterrows()]
            if len(resto):
                subs.append(("DEMAIS", int(resto.n.sum()), resto.f.sum()))
            for nm, n, f in subs:
                av = "—" if nm in ("SEM VENDEDOR", "DEMAIS") else inicial(nm)
                linhas += f'''        <tr style="background:rgba(139,148,158,0.02);">
          <td style="text-align:center;color:#8b949e;font-size:12px;">↳</td>
          <td style="padding-left:28px;"><div class="vend-row-name"><div class="avatar" style="background:rgba(139,148,158,0.1);color:#8b949e;width:28px;height:28px;font-size:10px;">{av}</div><span style="font-size:12px;">{nm}</span></div></td>
          <td><span class="tag tag-outros">Outros</span></td>
          <td class="text-right" style="color:var(--muted);font-size:12px;">{num(n, 0)}</td>
          <td class="text-right" style="color:#8b949e;font-size:12px;font-weight:600;">{R(f)}</td>
          <td class="text-right" style="color:var(--muted);font-size:11px;">—</td>
          <td class="text-right" style="font-size:11px;color:var(--muted);">{P1(f / x["f"] * 100)} do grupo</td>
          <td><div class="bar-track"><div class="bar-fill" style="width:{f / x["f"] * 100:.1f}%;background:#8b949e;"></div></div></td>
        </tr>
'''
    tabela = f'''  <div class="vend-table-wrap">
    <h3>Metas Individuais por Grupo / Vendedor — % da Meta · {MESES[m]} {ano}</h3>
    <table>
      <thead>
        <tr><th>#</th><th>Vendedor / Grupo</th><th>Tipo</th><th class="text-right">NFs</th><th class="text-right">Frete Total (R$)</th><th class="text-right">Meta (R$)</th><th class="text-right">% da Meta</th><th style="width:150px;">Progresso vs Ideal ({P1(ideal)})</th></tr>
      </thead>
      <tbody>
{linhas}      </tbody>
    </table>
  </div>

  '''
    # clientes
    def cliente_card(u, titulo):
        s = d[d.U == u]
        x = s.groupby("CLIENTE")["FRETE TOTAL"].sum().sort_values(ascending=False).head(10)
        top = x.iloc[0]
        rows = ""
        for i, (nome, f) in enumerate(x.items(), 1):
            ap = next((v for kk, v in CFG["apelidos_clientes"].items() if nome == kk or nome.startswith(kk[:30])), nome if len(nome) <= 34 else nome[:34].rstrip())
            cl = {1: "r1", 2: "r2", 3: "r3"}.get(i, "rn")
            corb = COR[u] if i in (1, 3) else ("#f0883e" if i == 2 else "#8b949e")
            nm = f"<strong>{ap}</strong>" if i == 1 else ap
            rows += f'      <div class="cliente-row"><div class="cliente-rank {cl}">{i}</div><div style="flex:1;"><div class="cliente-name">{nm}</div><div class="c-bar"><div class="c-bar-fill" style="width:{f / top * 100:.1f}%;background:{corb};"></div></div></div><div class="cliente-val" style="color:{corb};">{R(f)}</div></div>\n'
        return f'''    <div class="cliente-card">
      <h3 style="color:{COR[u]};">🏆 {titulo} — Top 10 por Frete Total</h3>
{rows}    </div>
'''
    clientes = f'''<!-- 03 TOP CLIENTES -->
  <div class="section-title"><span class="dot" style="background:#ffd700;"></span>03 · Top Clientes por Frete Total</div>

  <div class="clientes-grid">
{cliente_card("MATRIZ", "MATRIZ")}{cliente_card("FILIAL", "FILIAL SP")}  </div>

  '''
    # servicos / tabelas
    sf = d.groupby("SERVICO").agg(f=("FRETE TOTAL", "sum"), n=("MD", "count")).sort_values("f", ascending=False)
    sf9 = sf.head(9)
    rows = ""
    for i, (nm, r) in enumerate(sf9.iterrows()):
        cc = CORES_SERV[i]
        nom = f'<div class="serv-name" style="font-weight:600;">{nm}</div>' if i == 0 else f'<div class="serv-name">{nm}</div>'
        rows += f'      <div class="serv-row"><div style="flex:1;">{nom}<div class="s-bar"><div class="s-bar-fill" style="width:{r.f / sf9.f.iloc[0] * 100:.1f}%;background:{cc};"></div></div></div><span style="font-size:11px;color:#8b949e;white-space:nowrap;">{int(r.n)} NFs</span><span style="font-size:12px;font-weight:600;color:{cc};white-space:nowrap;margin-left:8px;">{R(r.f)}</span></div>\n'
    tb = d["TABELA"].dropna().value_counts()
    pills = "".join(f'        <div class="tabela-pill">{nm} <span class="pill-count">{n}</span></div>\n' for nm, n in tb.head(12).items())
    servicos = f'''<!-- 04 SERVIÇOS -->
  <div class="section-title"><span class="dot" style="background:#56d4ce;"></span>04 · Análise por Serviço / Tabela</div>

  <div class="charts-2col">
    <div class="chart-card"><h3>Frete Total por Serviço (R$)</h3><div style="height:280px;"><canvas id="chartServFat"></canvas></div></div>
    <div class="chart-card"><h3>Volume de NFs por Serviço</h3><div style="height:280px;"><canvas id="chartServNF"></canvas></div></div>
  </div>

  <div class="charts-2col" style="margin-top:20px;">
    <div class="chart-card">
      <h3>Detalhamento de Serviços — Frete Total</h3>
{rows}    </div>
    <div class="chart-card">
      <h3>Tabelas Comerciais Ativas</h3>
      <div style="display:flex;flex-wrap:wrap;">
{pills}      </div>
      <div style="margin-top:14px;padding:12px;background:rgba(86,212,206,0.05);border:1px solid rgba(86,212,206,0.1);border-radius:8px;font-size:11px;color:#8b949e;line-height:1.6;">
        <strong style="color:#56d4ce;">📋 Resumo:</strong> {len(tb)} tabelas ativas · Maior volume: <strong style="color:#e6edf3;">{tb.index[0]}</strong> ({tb.iloc[0]} NFs) · {tb.index[1]} com {tb.iloc[1]} NFs · {sf9.index[0]} lidera em frete total ({R(sf9.f.iloc[0])}).
      </div>
    </div>
  </div>

</div>

<div class="footer">
  GEROT Gerencial PortoEx · {MESES[m]} {ano} · 01/{m:02d} a {dd(ate)} · {k} de {total_du} dias úteis{" (" + fer_curto + ")" if fer_curto else ""} · Frete Total col.120 · Gerado em {dd(datetime.date.today())}
</div>

'''
    i = html.index('<div class="header">')
    j = html.index("<script>")
    html = html[:i] + topo + vend + tabela + clientes + servicos + html[j:]

    # graficos
    def evo(seg):
        seg = re.sub(r"labels:\['\d\d/\d\d'(?:,'\d\d/\d\d')*\]", "labels:[" + ",".join(f"'{x}'" for x in rot) + "]", seg)
        for nome, vals in [("MATRIZ Realizado", un["MATRIZ"]["acum"]), ("MATRIZ Ideal", un["MATRIZ"]["ideal"]), ("FILIAL Realizado", un["FILIAL"]["acum"]), ("FILIAL Ideal", un["FILIAL"]["ideal"])]:
            seg = re.sub(r"(label:'" + nome + r"',data:)\[[^\]]*\]", lambda mo: mo.group(1) + "[" + ", ".join(map(str, vals)) + "]", seg, count=1)
        return seg
    html = patch_chart(html, "chartEvolucao", evo)

    def barras(cid, chave, rgba, campo):
        ordg = sorted(grupos, key=lambda g: -grupos[g][chave])

        def fn(seg):
            seg = re.sub(r"labels:\[[^\]]*\]", "labels:[" + ",".join(f"'{g}'" for g in ordg) + "]", seg, count=1)
            seg = re.sub(r"data:\[[^\]]*\]", "data:[" + ", ".join(str(round(grupos[g][campo])) for g in ordg) + "]", seg, count=1)
            return re.sub(r"backgroundColor:\[[^\]]*\]", "backgroundColor:[" + ",".join(f"'{rgba[g]}'" for g in ordg) + "]", seg, count=1)
        return fn
    html = patch_chart(html, "chartVendFat", barras("chartVendFat", "f", FAT_RGBA, "f"))
    html = patch_chart(html, "chartVendNF", barras("chartVendNF", "n", NF_RGBA, "n"))

    def serv_fat(seg):
        seg = re.sub(r"labels:\[[^\]]*\]", "labels:[" + ",".join(f"'{ALIAS_SERV.get(n, n)}'" for n in sf9.index) + "]", seg, count=1)
        return re.sub(r"data:\[[^\]]*\]", "data:[" + ", ".join(str(round(v)) for v in sf9.f) + "]", seg, count=1)
    html = patch_chart(html, "chartServFat", serv_fat)
    sn = d.groupby("SERVICO")["MD"].count().sort_values(ascending=False).head(9)

    def serv_nf(seg):
        seg = re.sub(r"labels:\[[^\]]*\]", "labels:[" + ",".join(f"'{ALIAS_SERV.get(n, n)}'" for n in sn.index) + "]", seg, count=1)
        return re.sub(r"data:\[[^\]]*\]", "data:[" + ", ".join(map(str, sn)) + "]", seg, count=1)
    html = patch_chart(html, "chartServNF", serv_nf)

    out = saida or os.path.join(ROOT, f"gerot-{mes}.html")
    open(out, "w", encoding="utf-8", newline="\n").write(html)
    print("gerado:", out, "| ate", dd(ate), "| MATRIZ", num(un["MATRIZ"]["p"], 2) + "%", "FILIAL", num(un["FILIAL"]["p"], 2) + "%", "| NFs", n_tot)


if __name__ == "__main__":
    main()
