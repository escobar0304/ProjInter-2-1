"""Gera o mapa de Gantt de uma sprint (SVG) a partir de gantt-sprint-<x>.csv.

Uso, na pasta docs/planeamento/:

    python gerar_gantt.py a
    python gerar_gantt.py b

Cada linha do CSV é uma tarefa: fase, US, tarefa, responsável, início, fim e estado
(feito, em curso, planeado ou marco). Sem dependências externas.
"""
import csv
import sys
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

AQUI = Path(__file__).parent
SPRINTS = {
    # sprint: (início, fim, referência do estado, título)
    "a": (date(2026, 10, 31), date(2026, 11, 28), "25/11", "Sprint A — 31/10/2026 a 28/11/2026"),
    "b": (date(2026, 11, 21), date(2026, 12, 19), "16/12", "Sprint B — 21/11/2026 a 18/12/2026"),
    "c": (date(2026, 12, 19), date(2027, 1, 19), "22/12", "Sprint C — 19/12/2026 a 12/01/2027"),
}
SPRINT = sys.argv[1] if len(sys.argv) > 1 else "a"
INICIO, FIM, REFERENCIA, TITULO = SPRINTS[SPRINT]
MESES = ["jan.", "fev.", "mar.", "abr.", "mai.", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]
CORES = {"Diogo": "#2b6cb0", "Crasto": "#2f855a", "Pedro": "#c05621", "Equipa": "#6b46c1"}
NOMES = {"Diogo": "Diogo Escobar", "Crasto": "João Crasto", "Pedro": "Pedro Vale", "Equipa": "Equipa"}
ESQ, DIA, LINHA, TOPO = 390, 24, 24, 70
FONTE = "font-family='Arial, Helvetica, sans-serif'"


def ler():
    with open(AQUI / f"gantt-sprint-{SPRINT}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def x(d):
    return ESQ + (d - INICIO).days * DIA


def main():
    linhas = ler()
    dias = (FIM - INICIO).days + 1
    fases = []
    for l in linhas:
        if not fases or fases[-1] != l["fase"]:
            fases.append(l["fase"])
    altura = TOPO + (len(linhas) + len(fases)) * LINHA + 60
    largura = ESQ + dias * DIA + 20
    s = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{largura}' height='{altura}' "
         f"viewBox='0 0 {largura} {altura}' {FONTE} font-size='12'>",
         f"<rect width='{largura}' height='{altura}' fill='#ffffff'/>",
         f"<text x='10' y='22' font-size='16' font-weight='bold'>{TITULO}</text>"]
    corpo_fim = altura - 50
    for i in range(dias):
        d = INICIO + timedelta(days=i)
        if d.weekday() >= 5:
            s.append(f"<rect x='{x(d)}' y='{TOPO - 22}' width='{DIA}' height='{corpo_fim - TOPO + 22}' fill='#f2f2f2'/>")
        s.append(f"<text x='{x(d) + DIA / 2}' y='{TOPO - 8}' text-anchor='middle' font-size='10'>{d.day}</text>")
        s.append(f"<line x1='{x(d)}' y1='{TOPO - 22}' x2='{x(d)}' y2='{corpo_fim}' stroke='#e0e0e0'/>")
    for i in range(dias):
        d = INICIO + timedelta(days=i)
        if i == 0 or d.day == 1:
            mes = MESES[d.month - 1]
            s.append(f"<text x='{x(d)}' y='{TOPO - 28}' font-size='10' fill='#555'>{mes}</text>")
    y = TOPO
    fase = None
    for l in linhas:
        if l["fase"] != fase:
            fase = l["fase"]
            s.append(f"<rect x='0' y='{y}' width='{largura}' height='{LINHA}' fill='#e8edf3'/>")
            s.append(f"<text x='10' y='{y + 16}' font-weight='bold'>{escape(fase)}</text>")
            y += LINHA
        rotulo = l["tarefa"] if l["us"] == "—" else f"{l['us']} · {l['tarefa']}"
        s.append(f"<text x='20' y='{y + 16}'>{escape(rotulo)}</text>")
        a, b = date.fromisoformat(l["inicio"]), date.fromisoformat(l["fim"])
        cor = CORES[l["responsavel"]]
        if l["estado"] == "marco":
            cx, cy = x(a) + DIA / 2, y + LINHA / 2
            s.append(f"<polygon points='{cx},{cy - 8} {cx + 8},{cy} {cx},{cy + 8} {cx - 8},{cy}' fill='{cor}'/>")
        else:
            estilo = f"fill='{cor}'" if l["estado"] == "feito" else \
                f"fill='{cor}' fill-opacity='0.35' stroke='{cor}' stroke-dasharray='4 2'"
            s.append(f"<rect x='{x(a) + 2}' y='{y + 5}' width='{(b - a).days * DIA + DIA - 4}' height='{LINHA - 10}' rx='3' {estilo}/>")
        y += LINHA
    ly = corpo_fim + 28
    lx = 10
    for k, cor in CORES.items():
        s.append(f"<rect x='{lx}' y='{ly - 10}' width='14' height='12' fill='{cor}'/>")
        s.append(f"<text x='{lx + 20}' y='{ly}'>{NOMES[k]}</text>")
        lx += 130
    s.append(f"<rect x='{lx}' y='{ly - 10}' width='14' height='12' fill='#999' fill-opacity='0.35' stroke='#999' stroke-dasharray='4 2'/>")
    s.append(f"<text x='{lx + 20}' y='{ly}'>Em curso ou planeado (a {REFERENCIA})</text>")
    lx += 230
    s.append(f"<polygon points='{lx + 7},{ly - 12} {lx + 15},{ly - 4} {lx + 7},{ly + 4} {lx - 1},{ly - 4}' fill='#555'/>")
    s.append(f"<text x='{lx + 22}' y='{ly}'>Marco (entrega)</text>")
    s.append(f"<rect x='{lx + 150}' y='{ly - 10}' width='14' height='12' fill='#f2f2f2' stroke='#ccc'/>")
    s.append(f"<text x='{lx + 170}' y='{ly}'>Fim de semana</text>")
    s.append("</svg>")
    (AQUI / f"gantt-sprint-{SPRINT}.svg").write_text("\n".join(s) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
