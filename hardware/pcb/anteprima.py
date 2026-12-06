"""Disegna anteprima_pcb.svg: contorno, ingombri (tratteggiati i moduli rialzati), pad e reti."""
import os

import genera_kicad as g

K = 12  # pixel per mm


def main():
    W, H = g.LARGHEZZA * K, g.ALTEZZA * K
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W + 40}" height="{H + 40}" '
         f'viewBox="-20 -20 {W + 40} {H + 40}" font-family="Arial" font-size="10">',
         f'<rect x="0" y="0" width="{W}" height="{H}" fill="#0b5d3b" stroke="#ccc" stroke-width="2"/>']
    for ref, val, tipo, (x0, y0, rot), pin in g.COMPONENTI:
        pads, contorno, rialzato = g.impronta(tipo)
        if contorno:
            a, b, c, d = contorno
            p = [g.ruota(*q, rot) for q in ((a, b), (c, d))]
            xa, xb = sorted(q[0] for q in p)
            ya, yb = sorted(q[1] for q in p)
            stile = 'stroke-dasharray="5 3" fill="rgba(255,255,255,0.05)"' if rialzato else 'fill="rgba(255,255,255,0.12)"'
            s.append(f'<rect x="{(x0 + xa) * K}" y="{(y0 + ya) * K}" width="{(xb - xa) * K}" '
                     f'height="{(yb - ya) * K}" stroke="#fff" stroke-width="1" {stile}/>')
            s.append(f'<text x="{(x0 + xa) * K + 2}" y="{(y0 + ya) * K + 10}" fill="#fff">{ref}</text>')
    for ref, num, x, y, w, h, kind, rete in g.pad_assoluti():
        col = "#d4a017" if kind == "th" else "#c8c8c8"
        s.append(f'<rect x="{(x - w / 2) * K}" y="{(y - h / 2) * K}" width="{w * K}" height="{h * K}" '
                 f'rx="{min(w, h) * K / 2 if kind == "th" else 1}" fill="{col}"/>')
    for x, y in g.FORI:
        s.append(f'<circle cx="{x * K}" cy="{y * K}" r="{1.1 * K}" fill="#000" stroke="#fff"/>')
    for t, x, y, h in g.SCRITTE:
        s.append(f'<text x="{x * K}" y="{y * K}" fill="#ffe" text-anchor="middle" font-size="{h * K}">{t}</text>')
    s.append("</svg>")
    out = os.path.join(g.QUI, "anteprima_pcb.svg")
    open(out, "w", encoding="utf-8").write("\n".join(s))
    print(out)


if __name__ == "__main__":
    main()
