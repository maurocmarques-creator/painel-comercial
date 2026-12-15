"""Baixa o relatorio de emissoes (Excel) do Brudam e guarda em painel-comercial/dados/AAAA-MM/.
Uso: python baixa_emissoes.py [azportoex|pexlogistica|ptxtransporte ...]   (sem args = os tres)
Periodo: dia 1 do mes atual ate ontem. Login: sessao do robo ou credenciais gravadas pelo usuario (DPAPI)."""
import sys, os, re, datetime, shutil
sys.path.insert(0, r"C:/Users/Mauro Cesar Marques/OneDrive - PORTOEXPRESS LOGISTICA LTDA/motor-frete/Zona/ferramentas")
import brudam_rotina as b
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
hoje = datetime.date.today()
ontem = hoje - datetime.timedelta(days=1)
ini = ontem.replace(day=1)  # se hoje e dia 1, cai no mes anterior inteiro
sistemas = sys.argv[1:] or ["azportoex", "pexlogistica", "ptxtransporte"]
destdir = os.path.join(ROOT, "dados", ini.strftime("%Y-%m"))

with sync_playwright() as p:
    for sis in sistemas:
        ctx, pg = b.garante_login(p, print, lambda s: print("estado", s), sis)
        try:
            pg.goto(b.base_de(sis) + "/opr/relatorio/emissoes", wait_until="networkidle")
            pg.wait_for_timeout(1500)
            d = pg.locator("input[id^=dp]")
            b.digita(d.nth(0), b.br(ini.isoformat()))
            b.digita(d.nth(1), b.br(ontem.isoformat()))
            pg.locator("input[name=enviar]").click()
            pg.wait_for_timeout(4000)
            pg.wait_for_load_state("networkidle")
            pg.screenshot(path=os.path.join(os.environ['TEMP'], f'emis_pos_{sis}.png'))
            destino = os.path.join(destdir, f"{sis}_emissoes_gerado-{hoje}_periodo-{ini}_a_{ontem}.xlsx")
            def acao():
                pg.locator("button:visible", has_text=re.compile(r"^\s*Excel\s*$")).first.click()
                pg.get_by_text("XLSX", exact=True).click()
            r = b.captura(pg, acao, destino, timeout=300)
            print(sis, "->", r)
            if r and os.path.exists(r):
                shutil.copy(r, os.path.join(os.path.expanduser("~"), "Downloads", os.path.basename(r)))
        finally:
            ctx.close()
