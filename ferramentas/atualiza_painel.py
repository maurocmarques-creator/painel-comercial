"""Gera painel-meta-AAAA-MM.html a partir dos Excel de emissoes em dados/AAAA-MM/ (baixa_emissoes.py).
Uso: python atualiza_painel.py [AAAA-MM] [--saida arquivo.html]   (padrao: mes de "ontem")
Regras: MATRIZ = azportoex(MATRIZ) + pexlogistica ; FILIAL SP = azportoex(FILIAL SP) + ptxtransporte.
Fim de semana soma no proximo dia util. Meta = frete / meta mensal da unidade. Modelo: modelo_painel_meta.html"""
import sys, os, re, json, glob, datetime, calendar
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = json.load(open(os.path.join(HERE, "config_painel.json"), encoding="utf-8"))
MESES = ["", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
COR = {"MATRIZ": "#58a6ff", "FILIAL": "#3fb950"}


def num(x, c=1):  # 1234.5 -> 1.234,5
    return f"{x:,.{c}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, c=2):
    return num(x, c) + "%"


def carrega(mes):
    fr = []
    ultimos = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "dados", mes, "*_emissoes_*.xlsx"))):  # so o arquivo mais recente de cada sistema
        ultimos[os.path.basename(f).split("_")[0]] = f
    for f in ultimos.values():
        d = pd.read_excel(f)
        d = d.loc[:, ~d.columns.duplicated()]
        d["SIS"] = os.path.basename(f).split("_")[0]
        fr.append(d)
    if not fr:
        raise SystemExit(f"Sem arquivos em dados/{mes}")
    d = pd.concat([x.dropna(how="all", axis=1) for x in fr], ignore_index=True)
    d["U"] = np.where((d.SIS == "ptxtransporte") | (d.UNIDADE == "FILIAL SP"), "FILIAL", "MATRIZ")
    d["dia"] = pd.to_datetime(d["EMISSAO"]).dt.normalize()
    return d


def dias_uteis(ano, mes, fer):
    return [datetime.date(ano, mes, x) for x in range(1, calendar.monthrange(ano, mes)[1] + 1)
            if datetime.date(ano, mes, x).weekday() < 5 and datetime.date(ano, mes, x).isoformat() not in fer]


def grupo(v):
    v = str(v)
    for g, c in CFG["grupos"].items():
        if any(n in v for n in c["nomes"]):
            return g
    return "OUTROS"


def troca(html, ini, fim, novo):
    """Substitui o trecho entre os marcadores ini (inclusive) e fim (exclusive)."""
    i = html.index(ini)
    j = html.index(fim, i)
    return html[:i] + novo + html[j:]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    saida = None
    if "--saida" in sys.argv:
        saida = sys.argv[sys.argv.index("--saida") + 1]
        args = [a for a in args if a != saida]
    mes = args[0] if args else (datetime.date.today() - datetime.timedelta(days=1)).strftime("%Y-%m")
    ano, m = int(mes[:4]), int(mes[5:])
    d = carrega(mes)
    ate = d.dia.max().date()
    FER = CFG["feriados"]
    fer = set(FER)
    uteis = dias_uteis(ano, m, fer)
    total_du = len(uteis)
    metas = CFG["metas"]
    meta_tot = sum(metas.values())

    def prox(x):
        x = x.date()
        while x.weekday() >= 5 or x.isoformat() in fer:
            x += datetime.timedelta(days=1)
        return x
    d["du"] = d.dia.map(prox)
    dias = sorted(x for x in d.du.unique())
    k = len(dias)  # dias uteis ate a ultima data
    ideal = k / total_du * 100
    rotulos = [x.strftime("%d/%m") for x in dias]
    un = {}
    for u in metas:
        s = d[d.U == u]
        por_dia = s.groupby("du")["FRETE TOTAL"].sum().reindex(dias).fillna(0) / metas[u] * 100
        un[u] = dict(n=len(s), frete=s["FRETE TOTAL"].sum(), p=s["FRETE TOTAL"].sum() / metas[u] * 100,
                     dia=[round(x, 2) for x in por_dia], acum=[round(x, 2) for x in por_dia.cumsum()])
    n_tot = un["MATRIZ"]["n"] + un["FILIAL"]["n"]
    p_tot = (un["MATRIZ"]["frete"] + un["FILIAL"]["frete"]) / meta_tot * 100
    ideal_acum = [round((i + 1) / total_du * 100, 2) for i in range(k)]
    parcial = k < total_du
    dd = lambda x: x.strftime("%d/%m/%Y")
    ini_txt, fim_txt = dd(dias[0].replace(day=1)), dd(ate)
    ok = lambda p: "✅" if p >= ideal else "⚠️"
    cor_ok = lambda p: "#3fb950" if p >= ideal else "#d29922"

    html = open(os.path.join(HERE, "modelo_painel_meta.html"), encoding="utf-8").read()

    # cabecalho
    html = troca(html, '<div class="header">', '<div class="container">', f'''<div class="header">
  <div style="display:flex;align-items:center;gap:16px;">
    <div class="logo-icon">P</div>
    <div>
      <div style="font-size:22px;font-weight:700;">PortoEx <span style="color:#58a6ff;">Logística</span></div>
      <div style="font-size:13px;color:#8b949e;margin-top:2px;">Painel de Metas Comerciais · % de Atingimento da Meta</div>
    </div>
  </div>
  <div style="text-align:right;">
    <div style="font-size:13px;color:#8b949e;">Atualizado em {dd(ate)}</div>
    <div style="font-size:17px;font-weight:700;">{MESES[m]} {ano}</div>
    <div class="badge-partial">{"⏳ Parcial" if parcial else "✅ Fechado"} — {k} de {total_du} dias úteis</div>
  </div>
</div>

''')
    # timeline
    fer_txt = " · ".join(f"{datetime.date.fromisoformat(f).strftime('%d/%m')} {FER[f]}" for f in sorted(fer) if f.startswith(mes))
    ultimo = dd(datetime.date(ano, m, calendar.monthrange(ano, m)[1]))[:5]
    html = troca(html, "<!-- TIMELINE -->", "<!-- GAUGES -->", f'''<!-- TIMELINE -->
  <div class="progress-bar-wrap">
    <div style="font-size:13px;color:var(--muted);">Período: <strong style="color:var(--orange);">{total_du} dias úteis</strong> em {MESES[m].lower()}{" · " + fer_txt if fer_txt else ""}</div>
    <div class="timeline">
      <div class="timeline-track"><div class="timeline-fill" style="width:{ideal:.1f}%"></div></div>
      <div class="timeline-labels"><span>01/{m:02d}</span><span>{num(ideal)}% do período</span><span>{ultimo}</span></div>
    </div>
    <div style="font-size:13px;color:var(--muted);">Ritmo ideal acumulado: <strong style="color:var(--muted);">{num(ideal)}% da meta · MATRIZ {pct(un["MATRIZ"]["p"])} {ok(un["MATRIZ"]["p"])} · FILIAL {pct(un["FILIAL"]["p"])} {ok(un["FILIAL"]["p"])}</strong></div>
  </div>

  ''')

    def gauge(u, nome, sub, svg):
        p = un[u]
        return f'''    <div class="gauge-card">
      <div style="font-size:18px;font-weight:700;color:{COR[u]};">{nome}</div>
      <div style="font-size:12px;color:#8b949e;margin-bottom:20px;">{sub}</div>
      <div style="display:flex;justify-content:center;"><svg id="{svg}" width="300" height="175" viewBox="0 0 300 175"></svg></div>
      <div class="gauge-values">
        <div class="gauge-val-item"><div class="label">% Meta</div><div class="value" style="color:{cor_ok(p["p"])};">{pct(p["p"])}</div></div>
        <div class="gauge-val-item"><div class="label">Ritmo Ideal</div><div class="value" style="color:#8b949e;">{num(ideal)}%</div></div>
        <div class="gauge-val-item"><div class="label">NFs emitidas</div><div class="value" style="color:#8b949e;font-size:16px;">{num(p["n"], 0)}</div></div>
      </div>
      <div class="note-tag">Acumulado 01/{m:02d} a {dd(ate)[:5]} · {k} dias úteis</div>
    </div>
'''
    html = troca(html, "<!-- GAUGES -->", "<!-- KPIs -->", f'''<!-- GAUGES -->
  <div class="section-title">🎯 Termômetro de Meta por Unidade</div>
  <div class="gauges-row">
{gauge("MATRIZ", "MATRIZ", "AZ PortoEx + PEX Logística", "gauge-matriz")}{gauge("FILIAL", "FILIAL SP", "AZ Filial + PTX Transporte", "gauge-filial")}  </div>

  ''')

    def kpi(cor, ic, lab, val, sub):
        return f'    <div class="kpi-card" style="--accent:{cor};"><div class="kpi-icon">{ic}</div><div class="kpi-label">{lab}</div><div class="kpi-value">{val}</div><div class="kpi-sub">{sub}</div></div>\n'
    html = troca(html, "<!-- KPIs -->", "<!-- EVOLUÇÃO -->", "<!-- KPIs -->\n  <div class=\"section-title\">📊 Indicadores Gerais</div>\n  <div class=\"kpi-grid\">\n"
                 + kpi("#58a6ff", "📦", "Total NFs", num(n_tot, 0), f'MATRIZ {num(un["MATRIZ"]["n"], 0)} · FILIAL {num(un["FILIAL"]["n"], 0)}')
                 + kpi("#3fb950", "🎯", "% Meta Total", pct(p_tot, 1), "MATRIZ + FILIAL combinadas")
                 + kpi(cor_ok(un["MATRIZ"]["p"]), "🏢", "% Meta MATRIZ", pct(un["MATRIZ"]["p"]), f'AZ PortoEx + PEX {ok(un["MATRIZ"]["p"])}')
                 + kpi(cor_ok(un["FILIAL"]["p"]), "🏬", "% Meta FILIAL", pct(un["FILIAL"]["p"]), f'AZ Filial + PTX {ok(un["FILIAL"]["p"])}')
                 + kpi("#bc8cff", "📅", "Dias Úteis Rest.", str(total_du - k), f"de {total_du} dias úteis no mês")
                 + kpi("#56d4ce", "🚚", "NFs / Dia", num(n_tot / k), f"média diária ({k} dias úteis)")
                 + "  </div>\n\n  ")

    # vendedores
    d["G"] = d.VENDEDOR.map(grupo)
    blocos = []
    for g, c in CFG["grupos"].items():
        s = d[d.G == g]
        p = s["FRETE TOTAL"].sum() / (meta_tot * c["share"]) * 100
        n = len(s)
        acima = p >= ideal
        dif = p - ideal
        if g == "OUTROS":
            chip = '<span style="background:rgba(63,185,80,0.15);color:#3fb950;border:1px solid rgba(63,185,80,0.3);border-radius:20px;padding:4px 14px;font-size:11px;font-weight:700;">🚀 acima</span>' if acima else '<span style="background:rgba(240,136,62,0.15);color:#f0883e;border:1px solid rgba(240,136,62,0.3);border-radius:20px;padding:4px 14px;font-size:11px;font-weight:700;">⚠️ abaixo</span>'
            fim = f'<span style="font-size:11px;color:#3fb950;">{num(n, 0)} NFs · meta superada!</span>' if p >= 100 else f'<span style="font-size:11px;color:var(--muted);">{num(n, 0)} NFs · {"superávit" if acima else "déficit"}: {"+" if acima else ""}{num(dif)}%</span>'
        else:
            chip = '<span style="background:rgba(63,185,80,0.15);color:#3fb950;border:1px solid rgba(63,185,80,0.3);border-radius:20px;padding:4px 14px;font-size:11px;font-weight:700;">🏆 acima</span>' if acima else '<span style="background:rgba(240,136,62,0.15);color:#f0883e;border:1px solid rgba(240,136,62,0.3);border-radius:20px;padding:4px 14px;font-size:11px;font-weight:700;">⚠️ abaixo</span>'
            fim = f'<span style="font-size:11px;color:var(--muted);">{num(n, 0)} NFs · {"superávit" if acima else "déficit"}: {"+" if acima else ""}{num(dif)}%</span>'
        rot = f'\n          <span style="font-size:11px;color:var(--muted);margin-left:12px;">{c["rotulo"]}</span>' if c.get("rotulo") else ""
        marca = "" if g == "OUTROS" else f'\n        <div style="position:absolute;left:{ideal:.2f}%;top:-6px;height:28px;width:2px;background:rgba(255,255,255,0.4);border-radius:1px;"></div>'
        borda = "" if g == list(CFG["grupos"])[-1] else "border-bottom:1px solid rgba(48,54,61,0.5);"
        blocos.append(f'''    <div style="padding:20px 28px 18px;{borda}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
        <div>
          <span style="font-size:17px;font-weight:800;letter-spacing:0.5px;color:{c["cor"]};">{g}</span>{rot}
        </div>
        <span style="font-size:44px;font-weight:900;color:{cor_ok(p)};line-height:1;">{pct(p, 1 if p >= 100 else 2)}</span>
      </div>
      <div style="position:relative;height:16px;background:#0d1117;border-radius:8px;margin-bottom:12px;">
        <div style="width:{min(p, 100):.2f}%;height:100%;background:linear-gradient(90deg,{c["grad"][0]},{c["grad"][1]});border-radius:8px;"></div>{marca}
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;">
        <div style="display:flex;align-items:center;gap:10px;">
          {chip}
          <span style="font-size:11px;color:var(--muted);">meta individual: {c["share"] * 100:.0f}% da meta mensal</span>
        </div>
        {fim}
      </div>
    </div>
''')
    html = troca(html, "<!-- GRUPOS COMERCIAIS", "<!-- TOP CLIENTES -->", f'''<!-- GRUPOS COMERCIAIS - VISUAL REDESIGN -->
  <div class="section-title">🎯 Meta Individual por Vendedor — Ideal: {num(ideal)}% ({k} de {total_du} dias úteis)</div>

  <div style="background:var(--card);border:1px solid var(--border);border-radius:16px;overflow:hidden;margin-bottom:32px;">

    <div style="padding:14px 24px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;background:rgba(255,255,255,0.02);">
      <span style="font-size:11px;color:var(--muted);">Realizado acumulado {ini_txt[:5]} a {fim_txt} · % da meta individual atingida</span>
      <span style="font-size:11px;color:var(--muted);display:flex;align-items:center;gap:6px;">
        <span style="display:inline-block;width:18px;height:2px;background:rgba(255,255,255,0.35);vertical-align:middle;"></span>
        linha | = ideal ({num(ideal)}%)
      </span>
    </div>

{"".join(blocos)}
  </div>

  ''')

    # top clientes
    def tabela(u, titulo):
        s = d[d.U == u]
        tot = s["FRETE TOTAL"].sum()
        x = s.groupby("CLIENTE").agg(f=("FRETE TOTAL", "sum"), n=("MD", "count")).sort_values("f", ascending=False).head(10)
        linhas = ""
        for i, (nome, r) in enumerate(x.iterrows(), 1):
            ap = next((v for kk, v in CFG["apelidos_clientes"].items() if nome == kk or nome.startswith(kk[:30])), nome if len(nome) <= 34 else nome[:34].rstrip())
            cl = {1: "r1", 2: "r2", 3: "r3"}.get(i, "rn")
            linhas += f'          <tr><td><span class="{cl}">{i}</span></td><td style="font-size:12px;">{ap}</td><td class="text-right" style="color:{COR[u]};">{num(r.f / tot * 100)}%</td><td class="text-right">{int(r.n)}</td></tr>\n'
        return f'''    <div class="table-card">
      <h3 style="color:{COR[u]};">🏢 {titulo} — Top 10</h3>
      <table>
        <thead><tr><th>#</th><th>Cliente</th><th class="text-right">% Partic.</th><th class="text-right">NFs</th></tr></thead>
        <tbody>
{linhas}        </tbody>
      </table>
    </div>
'''
    html = troca(html, "<!-- TOP CLIENTES -->", '<div class="footer">', f'''<!-- TOP CLIENTES -->
  <div class="section-title">🏆 Top Clientes — % de Participação no Frete da Unidade</div>
  <div class="tables-row">
{tabela("MATRIZ", "MATRIZ")}{tabela("FILIAL", "FILIAL SP")}  </div>

</div>

''')
    html = troca(html, '<div class="footer">', "<script>\nfunction", f'''<div class="footer">
  Painel de Metas PortoEx · {MESES[m]} {ano} · {ini_txt[:5]} a {fim_txt} · {k} de {total_du} dias úteis{" (" + fer_txt.split(" (")[0] + ")" if fer_txt else ""} · % de atingimento · Gerado em {dd(datetime.date.today())}
</div>

''')

    # scripts (dados dos graficos)
    lst = lambda a: "[" + ", ".join(f"{x:.2f}" for x in a) + "]"
    lab = "[" + ",".join(f"'{x}'" for x in rotulos) + "]"
    html = re.sub(r"drawGauge\('gauge-matriz',[\d.]+,", f"drawGauge('gauge-matriz',{un['MATRIZ']['p']:.2f},", html)
    html = re.sub(r"drawGauge\('gauge-filial',[\d.]+,", f"drawGauge('gauge-filial',{un['FILIAL']['p']:.2f},", html)
    html = re.sub(r"const ia=[\d.]+/MAX", f"const ia={ideal / 100:.4f}/MAX", html)
    html = re.sub(r"labels:\['\d\d/\d\d'(?:,'\d\d/\d\d')*\]", f"labels:{lab}", html)
    for nome, vals in [("MATRIZ Realizado", un["MATRIZ"]["acum"]), ("MATRIZ Ideal", ideal_acum), ("FILIAL Realizado", un["FILIAL"]["acum"]), ("FILIAL Ideal", ideal_acum)]:
        html = re.sub(r"(label:'" + nome + r"',data:)\[[^\]]*\]", lambda mo: mo.group(1) + lst(vals), html, count=1)
    html = re.sub(r"(label:'MATRIZ',data:)\[[^\]]*\]", lambda mo: mo.group(1) + lst(un["MATRIZ"]["dia"]), html, count=1)
    html = re.sub(r"(label:'FILIAL SP',data:)\[[^\]]*\]", lambda mo: mo.group(1) + lst(un["FILIAL"]["dia"]), html, count=1)
    tm, tf = un["MATRIZ"]["frete"], un["FILIAL"]["frete"]
    html = re.sub(r"labels:\['MATRIZ \([^']*'\s*,\s*'FILIAL SP \([^']*'\]", f"labels:['MATRIZ ({num(tm / (tm + tf) * 100)}%)','FILIAL SP ({num(tf / (tm + tf) * 100)}%)']", html)
    html = re.sub(r"data:\[\d+,\d+\],backgroundColor:\['#58a6ff'", f"data:[{round(tm)},{round(tf)}],backgroundColor:['#58a6ff'", html)

    out = saida or os.path.join(ROOT, f"painel-meta-{mes}.html")
    open(out, "w", encoding="utf-8", newline="\n").write(html)
    print("gerado:", out, "| ate", dd(ate), "| MATRIZ", pct(un["MATRIZ"]["p"]), "FILIAL", pct(un["FILIAL"]["p"]), "| NFs", n_tot)


if __name__ == "__main__":
    main()
