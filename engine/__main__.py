"""Linha de comando: python3 -m engine <render|validar|quadro> wrapped.json"""
import argparse
import sys
from pathlib import Path

from . import motor


def _lista(txt):
    return [int(x) for x in txt.split(",") if x.strip()] if txt else None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m engine", description="Gera o carrossel animado a partir de um wrapped.json.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("render", help="gera PNG e MP4 de cada slide e uma grade JPG")
    r.add_argument("spec", type=Path)
    r.add_argument("--saida", type=Path, help="pasta de saída (padrão: saida/ ao lado do JSON)")
    r.add_argument("--slides", help="só estes slides, ex.: 1,3,5 (vale para PNG e MP4)")
    r.add_argument("--mp4", help="MP4 só destes slides, ex.: 1,2 (os PNG saem de todos)")
    r.add_argument("--sem-mp4", action="store_true", help="gera só os PNG e a grade")
    r.add_argument("--rascunho", action="store_true", help="aceita texto com [VERIFICAR] (prévia, não é entrega)")

    v = sub.add_parser("validar", help="confere o JSON sem renderizar")
    v.add_argument("spec", type=Path)
    v.add_argument("--rascunho", action="store_true")

    q = sub.add_parser("quadro", help="salva um quadro de um slide num instante (para conferir a animação)")
    q.add_argument("spec", type=Path)
    q.add_argument("--slide", type=int, required=True)
    q.add_argument("--t", type=float, default=2.0, help="instante em segundos")
    q.add_argument("-o", "--arquivo", type=Path, required=True)
    q.add_argument("--rascunho", action="store_true")

    a = ap.parse_args(argv)
    try:
        proj = motor.carregar(a.spec)
        erros, avisos = motor.validar(proj, rascunho=a.rascunho)
        for msg in avisos:
            print(f"aviso: {msg}", file=sys.stderr)
        if erros:
            for msg in erros:
                print(f"erro: {msg}", file=sys.stderr)
            print(f"\n{len(erros)} erro(s). Corrija o JSON e rode de novo.", file=sys.stderr)
            return 1
        if a.cmd == "validar":
            print(f"ok: {len(proj.slides)} slides, {len(avisos)} aviso(s)")
            return 0
        if a.cmd == "quadro":
            motor.salva_png(proj, a.slide, a.arquivo, t=a.t)
            print(a.arquivo)
            return 0
        motor.renderizar(proj, saida=a.saida, slides=_lista(a.slides),
                         mp4=[] if a.sem_mp4 else _lista(a.mp4))
        return 0
    except motor.ErroWrapped as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
