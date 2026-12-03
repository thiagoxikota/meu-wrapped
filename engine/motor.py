"""Motor do meu-wrapped.

Lê um wrapped.json e gera, para cada slide, um MP4 1080x1350 e um PNG.
Linguagem visual: fundo de curvas de nível neon que escorrem, texto grande com
entrada animada (contagem, carimbo, letra a letra, máquina de escrever), stickers
recortados com borda branca e foto recortada que sobe da base.

Depende de Pillow e numpy. O MP4 usa o ffmpeg do sistema.
O formato do JSON está em .claude/skills/meu-wrapped/formato.md.
"""
import json
import math
import os
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, features

AQUI = Path(__file__).resolve().parent
FPS, WD, HT = 30, 1080, 1350
MARGEM_ESQ = 130          # início do texto quando "alinhar": "esq"
MARGEM = 50               # respiro mínimo nas laterais
MARCA_PENDENTE = "[VERIFICAR]"

CORES = {
    "lilas": (172, 150, 255), "lima": (210, 255, 70), "rosa": (255, 96, 196),
    "salmao": (255, 132, 100), "azul": (90, 160, 255), "amarelo": (255, 200, 80),
    "branco": (250, 250, 250), "tinta": (14, 14, 18), "preto": (18, 18, 22),
}
PALETAS = {
    "lilas": [(120, 90, 255), (172, 150, 255), (90, 160, 255), (255, 96, 196)],
    "lima": [(210, 255, 70), (70, 220, 120), (90, 160, 255), (172, 150, 255)],
    "rosa": [(255, 96, 196), (255, 132, 100), (172, 150, 255), (255, 200, 80)],
    "azul": [(90, 160, 255), (120, 90, 255), (210, 255, 70), (80, 230, 255)],
}
INK = CORES["tinta"]
CONFETE = [CORES["lilas"], CORES["lima"], CORES["salmao"], CORES["azul"], CORES["rosa"]]
PESOS = {"black": "Black", "xb": "ExtraBold", "semi": "SemiBold", "med": "Medium"}
EFEITOS = {"carimbo": "stamp", "letras": "letters", "digitar": "type"}

_estado = {"batida": 60 / 115, "milhar": "."}
_avisados = set()


class ErroWrapped(Exception):
    """Erro de uso (JSON inválido, arquivo que falta, ffmpeg ausente)."""


def _aviso(msg):
    if msg not in _avisados:
        _avisados.add(msg)
        print(f"aviso: {msg}", file=sys.stderr)


# ---------------------------------------------------------------- easing
def clamp(x):
    return max(0.0, min(1.0, x))


def e_cubic(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def e_expo(x):
    x = clamp(x)
    return 1 if x >= 1 else 1 - 2 ** (-10 * x)


def e_back(x, s=1.9):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def e_elastic(x):
    x = clamp(x)
    if x in (0, 1):
        return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * (2 * math.pi / 3)) + 1


def batida(t):
    """Pulso que decai a cada batida do BPM configurado (padrão 115)."""
    b = _estado["batida"]
    return math.exp(-((t % b) / b) * 6)


# ---------------------------------------------------------------- cores
def cor(v, alfa=False):
    """Aceita nome ("lima"), hexadecimal ("#D2FF46") ou lista [r, g, b]."""
    if isinstance(v, str):
        if v in CORES:
            c = CORES[v]
        elif v.startswith("#") and len(v) == 7:
            c = tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
        else:
            raise ErroWrapped(f"cor desconhecida: {v!r}. Use {', '.join(CORES)}, um #RRGGBB ou [r, g, b].")
    elif isinstance(v, (list, tuple)) and len(v) in (3, 4) and all(isinstance(x, (int, float)) for x in v):
        c = tuple(int(x) for x in v[:3])
    else:
        raise ErroWrapped(f"cor inválida: {v!r}")
    return c + (255,) if alfa else c


def paleta(v):
    if isinstance(v, str):
        if v not in PALETAS:
            raise ErroWrapped(f"paleta desconhecida: {v!r}. Use {', '.join(PALETAS)} ou uma lista de cores.")
        return PALETAS[v]
    if isinstance(v, list) and len(v) >= 2:
        return [cor(c) for c in v]
    raise ErroWrapped(f"paleta inválida: {v!r}")


# ---------------------------------------------------------------- fontes
def _pastas_fonte():
    casa = Path.home()
    extra = os.environ.get("WRAPPED_FONTES")
    pastas = [AQUI / "fonts"] + ([Path(extra)] if extra else [])
    pastas += [casa / "Library/Fonts", casa / ".fonts", casa / ".local/share/fonts",
               Path("/Library/Fonts"), Path("/usr/local/share/fonts"), Path("/usr/share/fonts")]
    return [p for p in pastas if p.is_dir()]


SISTEMA = {
    "pesada": ["/System/Library/Fonts/Supplemental/Arial Black.ttf", "C:/Windows/Fonts/ariblk.ttf",
               "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
               "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
               "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"],
    "media": ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"],
}


@lru_cache(None)
def _arquivo_fonte(peso):
    """Inter Display (OFL) baixada pelo setup.sh; senão Inter instalada; senão fonte do sistema."""
    if os.environ.get("WRAPPED_FONTE") != "sistema":
        nome = PESOS[peso]
        for pasta in _pastas_fonte():
            for base in (f"InterDisplay-{nome}", f"Inter-{nome}"):
                for ext in (".otf", ".ttf"):
                    direto = pasta / (base + ext)
                    if direto.is_file():
                        return str(direto)
            if pasta.parts[:2] in (("/", "usr"),):  # no Linux as fontes ficam em subpastas
                for base in (f"InterDisplay-{nome}", f"Inter-{nome}"):
                    achados = sorted(pasta.rglob(base + ".*"))
                    if achados:
                        return str(achados[0])
    _aviso("Inter Display não encontrada: usando fonte do sistema. Rode ./setup.sh para baixar a fonte certa.")
    for cand in SISTEMA["pesada" if peso in ("black", "xb") else "media"]:
        if Path(cand).is_file():
            return cand
    return None


@lru_cache(None)
def fonte(peso, tam):
    arq = _arquivo_fonte(peso)
    if arq:
        return ImageFont.truetype(arq, tam)
    return ImageFont.load_default(size=tam)


EMOJI_FONTES = ["/System/Library/Fonts/Apple Color Emoji.ttc", str(AQUI / "fonts/NotoColorEmoji.ttf"),
                "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", "/usr/share/fonts/noto/NotoColorEmoji.ttf",
                "/usr/share/fonts/noto-color-emoji/NotoColorEmoji.ttf", "/usr/share/fonts/google-noto-emoji/NotoColorEmoji.ttf",
                "/usr/share/fonts/google-noto-color-emoji-fonts/NotoColorEmoji.ttf", "C:/Windows/Fonts/seguiemj.ttf"]


@lru_cache(None)
def _fonte_emoji():
    """Apple Color Emoji no macOS, Noto Color Emoji no Linux, Segoe UI Emoji no Windows.
    Fontes de bitmap só abrem em tamanhos fixos (160 na Apple, 109 na Noto)."""
    extra = os.environ.get("WRAPPED_EMOJI")
    if extra == "nenhum":                       # força a reserva desenhada (serve para testar)
        return None, 0
    for arq in ([extra] if extra else []) + EMOJI_FONTES:
        if not arq or not Path(arq).is_file():
            continue
        for px in (160, 109, 136, 128, 96, 64):
            try:
                return ImageFont.truetype(arq, px), px
            except OSError:
                continue
    return None, 0


# ---------------------------------------------------------------- projeto (JSON)
class Projeto:
    def __init__(self, caminho, dados):
        self.caminho = Path(caminho).resolve()
        self.base = self.caminho.parent
        self.config = dados.get("config", {})
        self.slides = dados.get("slides", [])
        self.handle = self.config.get("handle", "")
        self.titulo = self.config.get("titulo", "")
        self.avatar = self.arquivo(self.config["avatar"]) if self.config.get("avatar") else None

    def arquivo(self, rel):
        p = Path(rel).expanduser()
        return str(p if p.is_absolute() else (self.base / p))


def carregar(caminho):
    caminho = Path(caminho)
    if not caminho.is_file():
        raise ErroWrapped(f"não achei o arquivo {caminho}")
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ErroWrapped(f"{caminho.name} não é um JSON válido (linha {e.lineno}, coluna {e.colno}): {e.msg}")
    if not isinstance(dados, dict) or not isinstance(dados.get("slides"), list) or not dados["slides"]:
        raise ErroWrapped('o JSON precisa de uma lista "slides" com pelo menos um slide')
    proj = Projeto(caminho, dados)
    _estado["batida"] = 60 / float(proj.config.get("bpm", 115))
    _estado["milhar"] = proj.config.get("milhar", ".")
    return proj


def _bloco(b):
    """Bloco do JSON vira o dicionário interno de texto."""
    fx = {}
    if "contar" in b:
        fx["count"] = tuple(b["contar"])
        fx["dc"] = b.get("contar_dur", 1.4)
        fx["atraso"] = b.get("contar_atraso", 0)
        if b.get("cru"):
            fx["raw"] = True
    if b.get("efeito"):
        fx[EFEITOS[b["efeito"]]] = True
        if b["efeito"] == "digitar":
            fx["cps"] = b.get("cps", 22)
    return dict(txt=b["texto"], peso=b.get("peso", "black"), tam=int(b.get("tam", 90)),
                cor=cor(b.get("cor", "branco")), antes=b.get("antes", 0), fx=fx)


def _numero(n, fx):
    return str(n) if fx.get("raw") else f"{n:,}".replace(",", _estado["milhar"])


def _texto_final(txt, fx):
    """Texto com o número mais largo da contagem, para medir e centralizar sem pulo."""
    if "count" in fx:
        a, b = fx["count"]
        return txt.replace("{n}", max(_numero(a, fx), _numero(b, fx), key=len))
    return txt


def _strings(sl):
    for b in sl.get("blocos", []):
        yield b.get("texto", "")
    for s in sl.get("stickers", []):
        yield s.get("texto", "")


def validar(proj, rascunho=False):
    """Confere o projeto sem renderizar. Devolve (erros, avisos)."""
    erros, avisos = [], []
    if not shutil.which("ffmpeg"):
        avisos.append("ffmpeg não encontrado: os PNG saem, os MP4 não. Instale com brew install ffmpeg ou apt install ffmpeg.")
    if proj.avatar and not Path(proj.avatar).is_file():
        erros.append(f"config.avatar: não achei {proj.avatar}")
    fe, _ = _fonte_emoji()
    for i, sl in enumerate(proj.slides, 1):
        p = f"slide {i}"
        try:
            paleta(sl.get("paleta", "lilas"))
        except ErroWrapped as e:
            erros.append(f"{p}: {e}")
        if not sl.get("blocos"):
            erros.append(f'{p}: falta "blocos" (o texto do slide)')
            continue
        tem_conta = False
        for j, b in enumerate(sl["blocos"], 1):
            q = f"{p}, bloco {j}"
            if not isinstance(b, dict) or not isinstance(b.get("texto"), str) or not b["texto"]:
                erros.append(f'{q}: falta "texto"')
                continue
            if b.get("peso", "black") not in PESOS:
                erros.append(f'{q}: peso {b.get("peso")!r} não existe. Use {", ".join(PESOS)}.')
            if b.get("efeito") and b["efeito"] not in EFEITOS:
                erros.append(f'{q}: efeito {b["efeito"]!r} não existe. Use {", ".join(EFEITOS)}.')
            try:
                cor(b.get("cor", "branco"))
            except ErroWrapped as e:
                erros.append(f"{q}: {e}")
            if "contar" in b:
                tem_conta = True
                c = b["contar"]
                if not (isinstance(c, list) and len(c) == 2 and all(isinstance(x, int) for x in c)):
                    erros.append(f'{q}: "contar" precisa de dois inteiros, ex.: [0, 12]')
                if "{n}" not in b["texto"]:
                    erros.append(f'{q}: tem "contar" mas o texto não tem {{n}}')
            elif "{n}" in b["texto"]:
                erros.append(f'{q}: o texto tem {{n}} mas falta "contar"')
            if b.get("efeito") == "digitar" and "**" in b["texto"]:
                erros.append(f"{q}: o efeito digitar não combina com **negrito**")
        for nome in sl.get("ilus", []):
            tipo = nome if isinstance(nome, str) else nome.get("tipo")
            if tipo not in ILUS:
                erros.append(f'{p}: ilustração {tipo!r} não existe. Use {", ".join(ILUS)}.')
            if tipo == "pessoas" and not tem_conta:
                erros.append(f'{p}: a ilustração "pessoas" precisa de um bloco com "contar"')
        if "foto" in sl:
            f = sl["foto"]
            arq = proj.arquivo(f.get("arquivo", ""))
            if not f.get("arquivo") or not Path(arq).is_file():
                erros.append(f"{p}: foto não encontrada ({f.get('arquivo')})")
            else:
                with Image.open(arq) as im:
                    if im.mode not in ("RGBA", "LA", "PA") or im.convert("RGBA").getchannel("A").getextrema()[0] == 255:
                        avisos.append(f"{p}: a foto {f['arquivo']} não tem fundo transparente. Recorte a pessoa antes (PNG sem fundo).")
        for j, s in enumerate(sl.get("stickers", []), 1):
            q = f"{p}, sticker {j}"
            tipo = s.get("tipo")
            if tipo not in ("emoji", "imagem", "rotulo"):
                erros.append(f'{q}: "tipo" precisa ser emoji, imagem ou rotulo')
                continue
            if tipo == "emoji":
                if not s.get("emoji"):
                    erros.append(f'{q}: falta "emoji"')
                elif fe is None:
                    avisos.append("nenhuma fonte de emoji colorido encontrada: os emojis viram um brilho desenhado. No Linux, rode ./setup.sh.")
                elif len(s["emoji"].replace("\ufe0f", "")) > 1 and not features.check("raqm"):
                    avisos.append(f"{q}: emoji composto (bandeira, família) pode sair quebrado nesta instalação do Pillow. Prefira emoji simples.")
            if tipo == "imagem":
                if not s.get("arquivo") or not Path(proj.arquivo(s["arquivo"])).is_file():
                    erros.append(f"{q}: imagem não encontrada ({s.get('arquivo')})")
            if tipo == "rotulo" and not s.get("texto"):
                erros.append(f'{q}: falta "texto"')
            for k in ("fundo", "cor"):
                if s.get(k) is not None:
                    try:
                        cor(s[k])
                    except ErroWrapped as e:
                        erros.append(f"{q}: {e}")
            if "ancora" in s:
                if not any(s["ancora"] in ln for b in sl["blocos"] for ln in b.get("texto", "").split("\n")):
                    erros.append(f'{q}: a âncora {s["ancora"]!r} não aparece em nenhuma linha do slide')
            elif not (0 <= s.get("x", -1) <= WD and 0 <= s.get("y", -1) <= HT):
                erros.append(f'{q}: informe "x" (0 a {WD}) e "y" (0 a {HT}), ou uma "ancora"')
        pend = [t for t in _strings(sl) if MARCA_PENDENTE in t]
        if pend:
            msg = f"{p}: ainda tem {MARCA_PENDENTE} em {pend[0]!r}. Confirme o número ou tire o slide."
            (avisos if rascunho else erros).append(msg + ("" if rascunho else " (para só ver a prévia, use --rascunho)"))
        tem_numero = tem_conta or any(ch.isdigit() for t in _strings(sl) for ch in t)
        if tem_numero and i not in (1, len(proj.slides)) and not sl.get("fonte"):
            avisos.append(f'{p}: tem número e não tem "fonte". Anote de onde ele veio.')
    if not erros:
        for i, sl in enumerate(proj.slides, 1):
            try:
                avisos += _confere_layout(proj, sl, i)
            except ErroWrapped as e:
                erros.append(f"slide {i}: {e}")
    return erros, list(dict.fromkeys(avisos))


def _confere_layout(proj, sl, i):
    """Avisos de layout: texto que estoura a área, sticker em cima de texto, foto em cima de texto."""
    avisos = []
    linhas, esq, topo, fim, encolheu = plano(sl)
    a0, a1 = sl.get("area", (150, HT - 60))
    for txt, de, para in encolheu:
        avisos.append(f"slide {i}: {txt!r} não cabia na largura; a fonte caiu de {de} para {para}. Encurte o texto ou diminua o tam.")
    if fim - topo > a1 - a0 + 4:
        avisos.append(f"slide {i}: o texto tem {int(fim - topo)} px de altura e a área tem {a1 - a0}. Reduza tam, corte uma linha ou aumente a área.")
    if "foto" in sl:
        topo_foto = HT - sl["foto"].get("altura", 600) + 30
        if fim > topo_foto + 40:
            avisos.append(f"slide {i}: o texto termina em y={int(fim)} e a foto começa em y={topo_foto}. Suba a área do texto ou diminua a foto.")
    for j, s in enumerate(sl.get("stickers", []), 1):
        tipo, args = _chave(proj, s)
        w, h = {"emoji": emoji, "imagem": imagem, "rotulo": rotulo}[tipo](*args).size
        if "ancora" in s:
            ln = acha(linhas, s["ancora"])
            fim_x = (MARGEM_ESQ if esq else WD / 2 - ln["larg"] / 2) + ln["larg"] + s.get("dx", 30) + w + 2 * s.get("borda", 14)
            if fim_x > WD - 10:
                avisos.append(f"slide {i}: o sticker {j}, preso em {ln['txt']!r}, sai da tela pela direita. Encurte a linha ou diminua o sticker.")
            continue
        if s.get("atras"):
            continue
        mx, my = (w + 2 * s.get("borda", 14)) * 0.45, (h + 2 * s.get("borda", 14)) * 0.45
        x0, y0, x1, y1 = s["x"] - mx, s["y"] - my, s["x"] + mx, s["y"] + my
        for ln in linhas:
            lx = MARGEM_ESQ if esq else WD / 2 - ln["larg"] / 2
            if x0 < lx + ln["larg"] and x1 > lx and y0 < ln["y"] + ln["tam"] * 0.95 and y1 > ln["y"] + ln["tam"] * 0.2:
                avisos.append(f"slide {i}: o sticker {j} encosta no texto {ln['txt']!r}. Confira o quadro e mova se estiver cobrindo.")
                break
    return avisos


# ---------------------------------------------------------------- fundo: curvas de nível que escorrem
_gy, _gx = np.mgrid[0:HT, 0:WD].astype(np.float32)
_gx /= WD
_gy /= HT
RUIDO = [np.random.default_rng(i).normal(0, 5.5, (HT, WD, 1)).astype(np.float32) for i in range(6)]


def fundo(pal, t, seed, centros=None):
    rng = np.random.default_rng(seed)
    cs = centros or [(rng.uniform(0.1, 0.9), rng.uniform(0.05, 0.95)) for _ in range(4)]
    f = np.zeros_like(_gx)
    for k, (cx, cy) in enumerate(cs):
        cx += 0.07 * math.sin(t * 0.5 + k * 1.9)
        cy += 0.05 * math.cos(t * 0.43 + k)
        s = 0.22 + 0.06 * math.sin(t * 0.7 + k)
        f += (1 if k % 2 == 0 else 0.7) * np.exp(-((_gx - cx) ** 2 + ((_gy - cy) * 1.25) ** 2) / (s * s))
    f += 0.08 * np.sin(_gx * 9 + t * 0.8) * np.cos(_gy * 7 - t * 0.6)
    v = f * 14 - t * 1.1                       # -t: as curvas escorrem
    gy_, gx_ = np.gradient(v)
    g = np.sqrt(gx_ ** 2 + gy_ ** 2) + 1e-4
    d = np.abs(v - np.round(v)) / g            # distância em px até a curva de nível
    lin = np.clip(1.15 - d / 0.85, 0, 1) ** 1.4
    nivel = np.mod(np.round(v).astype(np.int32), len(pal))
    cores = np.array(pal, np.float32)
    forca = np.clip(0.35 + f * 0.55, 0, 1) * (0.75 + 0.25 * batida(t))
    im = Image.fromarray(np.clip(cores[nivel] * (lin * forca)[..., None], 0, 255).astype(np.uint8))
    brilho = im.filter(ImageFilter.GaussianBlur(9))
    im = ImageChops.add(ImageChops.add(im, brilho), brilho)
    return ImageChops.add(Image.new("RGB", (WD, HT), INK), im)


@lru_cache(8)
def vinheta(y0, y1):
    """Escurece o fundo atrás do bloco de texto para ele respirar."""
    m = Image.new("L", (WD // 4, HT // 4), 0)
    ImageDraw.Draw(m).ellipse([WD * 0.02 / 4, y0 / 4, WD * 0.98 / 4, y1 / 4], fill=170)
    return m.filter(ImageFilter.GaussianBlur(40)).resize((WD, HT), Image.BILINEAR)


# ---------------------------------------------------------------- stickers
def _brilho_desenhado(px):
    """Reserva para quando não há fonte de emoji: um brilho de quatro pontas."""
    s = px * 2
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    c, r = s / 2, s / 2 - 4
    ImageDraw.Draw(im).polygon([(c, c - r), (c + r * 0.25, c - r * 0.25), (c + r, c), (c + r * 0.25, c + r * 0.25),
                                (c, c + r), (c - r * 0.25, c + r * 0.25), (c - r, c), (c - r * 0.25, c - r * 0.25)],
                               fill=CORES["lima"] + (255,))
    return im.resize((px, px), Image.LANCZOS)


@lru_cache(None)
def emoji(ch, px):
    f, base = _fonte_emoji()
    if f is None:
        return _brilho_desenhado(px)
    lado = base * 4
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    try:
        ImageDraw.Draw(im).text((lado // 2, lado // 2), ch, font=f, embedded_color=True, anchor="mm")
    except (OSError, ValueError):
        return _brilho_desenhado(px)
    caixa = im.getbbox()
    if not caixa:
        _aviso(f"o emoji {ch!r} não existe na fonte de emoji desta máquina; usei um brilho no lugar.")
        return _brilho_desenhado(px)
    im = im.crop(caixa)
    r = px / max(im.size)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)


@lru_cache(None)
def imagem(arquivo, px, fundo_=None, circulo=False, pad=0.18):
    im = Image.open(arquivo).convert("RGBA")
    im = im.crop(im.getbbox() or (0, 0, im.width, im.height))
    if circulo:
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).ellipse([2, 2, im.width - 3, im.height - 3], fill=255)
        im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    r = px / max(im.size)
    im = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    if fundo_:
        p = int(px * pad)
        b = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0))
        ImageDraw.Draw(b).rounded_rectangle([0, 0, b.width - 1, b.height - 1], int(p * 1.4), fill=fundo_)
        b.alpha_composite(im, (p, p))
        im = b
    return im


@lru_cache(None)
def rotulo(txt, cor_fundo, cor_txt, tam=46):
    f = fonte("black", tam)
    w = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f))
    h = int(tam * 1.25)
    px, py = int(tam * 0.55), int(tam * 0.32)
    im = Image.new("RGBA", (w + 2 * px, h + 2 * py), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], int(tam * 0.35), fill=cor_fundo)
    d.text((px, py + tam * 0.08), txt, font=f, fill=cor_txt)
    return im


def _chave(proj, s):
    """Sticker do JSON vira uma chave que serve de cache para o recorte."""
    tipo = s["tipo"]
    if tipo == "emoji":
        return ("emoji", (s["emoji"], int(s.get("tam", 130))))
    if tipo == "imagem":
        fundo_ = cor(s["fundo"], alfa=True) if s.get("fundo") is not None else None
        return ("imagem", (proj.arquivo(s["arquivo"]), int(s.get("tam", 180)), fundo_, bool(s.get("circulo"))))
    return ("rotulo", (s["texto"], cor(s.get("fundo", "rosa"), alfa=True), cor(s.get("cor", "branco"), alfa=True), int(s.get("tam", 46))))


@lru_cache(None)
def recorte(chave, borda):
    """Sticker de vinil: corte branco contínuo e arredondado (desenhado em 2x), espessura com
    luz no topo e sombra embaixo, textura fina."""
    tipo, args = chave
    im = {"emoji": emoji, "imagem": imagem, "rotulo": rotulo}[tipo](*args)
    S = 2
    b = borda * S
    m = b + 10
    big = im.resize((im.width * S, im.height * S), Image.LANCZOS)
    W_, H_ = big.width + 2 * m, big.height + 2 * m
    alpha = Image.new("L", (W_, H_), 0)
    alpha.paste(big.getchannel("A"), (m, m))
    # dilata, fecha buracos com blur e limiariza de novo: contorno liso que não falha entre partes
    a = alpha.point(lambda v: 255 if v > 24 else 0)
    a = a.filter(ImageFilter.MaxFilter(2 * (b // 2) + 1)).filter(ImageFilter.MaxFilter(2 * (b - b // 2) + 1))
    a = a.filter(ImageFilter.GaussianBlur(b * 0.45)).point(lambda v: 255 if v > 110 else 0)
    corte = a.filter(ImageFilter.GaussianBlur(1.4))
    st = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    branco = Image.new("RGBA", (W_, H_), (250, 250, 247, 255))
    branco.putalpha(corte)
    st.alpha_composite(branco)
    st.alpha_composite(big, (m, m))
    # espessura: aro claro em cima, aro escuro embaixo
    cima = ImageChops.subtract(corte, ImageChops.offset(corte, 0, 3)).filter(ImageFilter.GaussianBlur(1.5))
    baixo = ImageChops.subtract(corte, ImageChops.offset(corte, 0, -4)).filter(ImageFilter.GaussianBlur(2))
    lw = Image.new("RGBA", (W_, H_), (255, 255, 255, 0))
    lw.putalpha(cima.point(lambda v: int(v * 0.9)))
    dk = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    dk.putalpha(baixo.point(lambda v: int(v * 0.35)))
    st.alpha_composite(lw)
    st.alpha_composite(dk)
    # vinil: gradiente suave e grão fino só dentro do corte
    g = Image.linear_gradient("L").resize((W_, H_)).point(lambda v: int(v * 0.08))
    sh = Image.new("RGBA", (W_, H_), (0, 0, 0, 255))
    sh.putalpha(ImageChops.multiply(g, corte))
    st.alpha_composite(sh)
    nz = Image.fromarray((np.random.default_rng(7).random((H_, W_)) * 14).astype(np.uint8))
    gr = Image.new("RGBA", (W_, H_), (0, 0, 0, 255))
    gr.putalpha(ImageChops.multiply(nz, corte))
    st.alpha_composite(gr)
    st = st.resize((W_ // S, H_ // S), Image.LANCZOS)
    return st, corte.resize((W_ // S, H_ // S), Image.LANCZOS)


def desenha_sticker(fr, proj, s, t, linhas, esq):
    t0 = s.get("t0", 0.3)
    if t < t0:
        return
    u = t - t0
    fase = s.get("fase", 0)
    st, _ = recorte(_chave(proj, s), s.get("borda", 14))
    q = e_back(u / 0.32, 2.4)
    sc = (1.7 - 0.7 * q) * (1 + 0.025 * batida(t + fase))
    ang = s.get("ang", 0) + 14 * (1 - q) + 2.2 * math.sin(t * 1.7 + fase * 3)
    dy = 7 * math.sin(t * 1.3 + fase * 5)
    alpha = clamp(u / 0.08)
    lay = st.resize((max(1, int(st.width * sc)), max(1, int(st.height * sc))), Image.BICUBIC)
    v = (u - 0.35) / 0.6                        # brilho que varre depois da entrada
    if 0 < v < 1:
        faixa = Image.new("L", lay.size, 0)
        x = -lay.width * 0.4 + v * lay.width * 1.8
        ImageDraw.Draw(faixa).polygon([(x, 0), (x + lay.width * 0.18, 0),
                                       (x - lay.height * 0.5 + lay.width * 0.18, lay.height), (x - lay.height * 0.5, lay.height)], fill=120)
        faixa = ImageChops.multiply(faixa.filter(ImageFilter.GaussianBlur(6)), lay.getchannel("A"))
        wl = Image.new("RGBA", lay.size, (255, 255, 255, 0))
        wl.putalpha(faixa)
        lay.alpha_composite(wl)
    lay = lay.rotate(ang, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda p: int(p * alpha)))
    cx, cy = s.get("x", 0), s.get("y", 0) + dy
    if "ancora" in s:                           # gruda no fim de uma linha de texto
        ln = acha(linhas, s["ancora"])
        x0 = MARGEM_ESQ if esq else WD / 2 - ln["larg"] / 2
        cx = x0 + ln["larg"] + s.get("dx", 30) + lay.width / 2
        cy = ln["y"] + ln["tam"] * 0.6 + s.get("dy", 0) + dy
    sobe = 6 + 22 * (1 - q)
    for op, bl, k in ((0.45, 4, 0.35), (0.35, 16, 1.0)):
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sh.putalpha(lay.getchannel("A").point(lambda p, op=op: int(p * op)))
        sh = sh.filter(ImageFilter.GaussianBlur(bl))
        fr.alpha_composite(sh, (int(cx - lay.width / 2 + sobe * 0.3 * k), int(cy - lay.height / 2 + sobe * k)))
    fr.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


# ---------------------------------------------------------------- foto recortada, cortada na base
@lru_cache(None)
def foto(arquivo, alt):
    im = Image.open(arquivo).convert("RGBA")
    im = im.crop(im.getbbox() or (0, 0, im.width, im.height))
    r = alt / im.height
    im = im.resize((max(1, int(im.width * r)), alt), Image.LANCZOS)
    b = 16
    W_, H_ = im.width + 2 * b, im.height + b
    a = Image.new("L", (W_, H_), 0)
    a.paste(im.getchannel("A"), (b, b))
    corte = (a.point(lambda v: 255 if v > 60 else 0).filter(ImageFilter.MaxFilter(17))
             .filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(1.2)))
    st = Image.new("RGBA", (W_, H_), (252, 252, 250, 0))
    w = Image.new("RGBA", (W_, H_), (252, 252, 250, 255))
    w.putalpha(corte)
    st.alpha_composite(w)
    st.alpha_composite(im, (b, b))
    return st


def desenha_foto(fr, proj, p, t):
    t0 = p.get("t0", 0.15)
    if t < t0:
        return
    q = e_back((t - t0) / 0.5, 1.6)
    st = foto(proj.arquivo(p["arquivo"]), int(p.get("altura", 600)))
    if p.get("espelho"):
        st = st.transpose(Image.FLIP_LEFT_RIGHT)
    sc = 1 + 0.012 * batida(t)
    lay = st.resize((int(st.width * sc), int(st.height * sc)), Image.BICUBIC)
    lay = lay.rotate(p.get("ang", 0) + 1.2 * math.sin(t * 1.1), resample=Image.BICUBIC, expand=True)
    y = HT - lay.height + 30 + int(500 * (1 - q))
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    sh.putalpha(lay.getchannel("A").point(lambda v: int(v * 0.6)))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    x = int(p.get("x", WD // 2) - lay.width / 2)
    fr.alpha_composite(sh, (x + 10, y + 16))
    fr.alpha_composite(lay, (x, y))


# ---------------------------------------------------------------- texto
def _largura(txt, peso, tam):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    f, fb = fonte(peso, tam), fonte("black", tam)
    return sum(d.textlength(p, font=(fb if i % 2 else f)) for i, p in enumerate(txt.split("**")))


@lru_cache(160)
def camada_linha(txt, peso, tam, cor_):
    """Uma linha de texto numa camada transparente. Trechos entre ** saem no peso black."""
    f, fb = fonte(peso, tam), fonte("black", tam)
    larg = int(_largura(txt, peso, tam)) + 1
    pad = 40
    im = Image.new("RGBA", (larg + 2 * pad, int(tam * 1.4) + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = pad
    for i, p in enumerate(txt.split("**")):
        ff = fb if i % 2 else f
        d.text((x, pad), p, font=ff, fill=cor_)
        x += d.textlength(p, font=ff)
    return im, larg, pad


def plano(sl):
    """Distribui os blocos em linhas, centraliza na área e encolhe o que não cabe na largura."""
    esq = sl.get("alinhar") == "esq"
    max_larg = WD - MARGEM_ESQ - MARGEM if esq else WD - 2 * MARGEM
    itens, total, encolheu = [], 0, []
    for bi, bruto in enumerate(sl["blocos"]):
        it = _bloco(bruto)
        final = _texto_final(it["txt"], it["fx"])
        larg = max(_largura(ln, it["peso"], it["tam"]) for ln in final.split("\n"))
        if larg > max_larg:
            novo = max(20, int(it["tam"] * max_larg / larg) - 1)
            encolheu.append((it["txt"].split("\n")[0], it["tam"], novo))
            it["tam"] = novo
        it["lh"] = int(it["tam"] * (1.0 if it["peso"] in ("black", "xb") else 1.25))
        it["bi"] = bi
        total += it["antes"] + it["lh"] * (it["txt"].count("\n") + 1)
        itens.append(it)
    a0, a1 = sl.get("area", (150, HT - 60))
    topo = a0 + (a1 - a0 - total) / 2
    y, linhas = topo, []
    for it in itens:
        y += it["antes"]
        pre = 0
        for li, txt in enumerate(it["txt"].split("\n")):
            larg = _largura(_texto_final(txt, it["fx"]), it["peso"], it["tam"])
            linhas.append(dict(it, txt=txt, li=li, y=y, pre=pre, larg=larg))
            y += it["lh"]
            pre += len(txt)
    return linhas, esq, topo, y, encolheu


def inicio_bloco(sl, bi):
    return sl.get("t0", 0.25) + sl.get("passo", 0.42) * bi


def acha(linhas, trecho):
    for ln in linhas:
        if trecho in ln["txt"]:
            return ln
    return None


def desenha_texto(fr, sl, linhas, esq, t):
    for ln in linhas:
        fx = ln["fx"]
        t0 = inicio_bloco(sl, ln["bi"]) + 0.07 * ln["li"]
        if "type" in fx:
            t0 = inicio_bloco(sl, ln["bi"]) + ln["pre"] / fx["cps"]
        if t < t0:
            continue
        u = t - t0
        txt = ln["txt"]
        x = MARGEM_ESQ if esq else WD / 2 - ln["larg"] / 2
        if "count" in fx:
            a, b = fx["count"]
            n = round(a + (b - a) * e_expo((u - fx["atraso"]) / fx["dc"]))
            txt = txt.replace("{n}", _numero(n, fx))
        if "type" in fx:
            txt = txt[:max(0, int(u * fx["cps"]))]
            if not txt:
                continue
        if "letters" in fx:
            _desenha_letras(fr, ln, x, u)
            continue
        im, larg, pad = camada_linha(txt, ln["peso"], ln["tam"], ln["cor"])
        alpha, dy, sc, rot = e_cubic(u / 0.45), 70 * (1 - e_back(u / 0.6)), 1.0, 0
        if "type" in fx:
            alpha, dy = 1, 0
        elif ln["tam"] >= 140 and "stamp" not in fx:   # número gigante entra com mola
            sc = 0.55 + 0.45 * e_elastic(u / 1.0)
            dy *= 0.3
        if "stamp" in fx:
            q = e_back(u / 0.35, 2.6)
            sc, rot, alpha, dy = 2.4 - 1.4 * q, -6 * (1 - q) + 3, clamp(u / 0.12), 0
        if "count" in fx:                              # tique no fim da contagem
            uu = u - fx["atraso"] - fx["dc"] * 0.85
            if 0 < uu < 0.5:
                sc *= 1 + 0.12 * math.sin(uu / 0.5 * math.pi)
        lay = im
        if sc != 1 or rot:
            lay = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
            if rot:
                lay = lay.rotate(rot, resample=Image.BICUBIC, expand=True)
        if alpha < 1:
            lay = lay.copy()
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
        # no "digitar" a camada cresce da esquerda; nos outros o centro da linha final fica parado
        cx = x - pad + (im.width / 2 if "type" in fx else (ln["larg"] + 2 * pad) / 2)
        cy = ln["y"] - pad + im.height / 2 + dy
        fr.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def _desenha_letras(fr, ln, x, u):
    d = ImageDraw.Draw(fr)
    f = fonte(ln["peso"], ln["tam"])
    xx = x
    for i, ch in enumerate(ln["txt"]):
        v = u - i * 0.06
        if v > 0 and ch.strip():
            im, _, pad = camada_linha(ch, ln["peso"], ln["tam"], ln["cor"])
            dy = -160 * (1 - e_back(v / 0.5, 2.2))
            a = clamp(v / 0.15)
            lay = im.copy()
            lay.putalpha(lay.getchannel("A").point(lambda p: int(p * a)))
            fr.alpha_composite(lay, (int(xx - pad), int(ln["y"] - pad + dy)))
        xx += d.textlength(ch, font=f)


def assinatura(fr, proj):
    """Topo do slide: avatar (opcional) e @ à esquerda, título à direita."""
    d = ImageDraw.Draw(fr)
    x = 56
    if proj.avatar:
        av = _avatar(proj.avatar)
        fr.alpha_composite(av, (56, 52))
        x = 136
    if proj.handle:
        d.text((x, 84), proj.handle, font=fonte("xb", 34), fill=CORES["branco"], anchor="lm")
    if proj.titulo:
        d.text((WD - 56, 84), proj.titulo, font=fonte("semi", 30), fill=CORES["branco"], anchor="rm")


@lru_cache(2)
def _avatar(arquivo):
    av = Image.open(arquivo).convert("RGBA")
    lado = min(av.size)
    av = av.crop(((av.width - lado) // 2, (av.height - lado) // 2, (av.width + lado) // 2, (av.height + lado) // 2))
    av = av.resize((64, 64), Image.LANCZOS)
    m = Image.new("L", (256, 256), 0)
    ImageDraw.Draw(m).ellipse([0, 0, 256, 256], fill=255)
    av.putalpha(ImageChops.multiply(av.getchannel("A"), m.resize((64, 64), Image.LANCZOS)))
    return av


# ---------------------------------------------------------------- ilustrações
def _brilho_suave(fr, desenho, blur=18):
    lay = Image.new("RGBA", (WD // 2, HT // 2), (0, 0, 0, 0))
    desenho(ImageDraw.Draw(lay), 0.5)
    fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)).resize((WD, HT), Image.BILINEAR))


def _centro_linha(ln, esq):
    return (MARGEM_ESQ + ln["larg"] / 2) if esq else WD / 2


def il_confete(fr, t, ctx, t0=1.25, n=90, seed=3, **_):
    if t < t0:
        return
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(fr)
    u = t - t0
    cx, cy = WD / 2, HT * 0.42
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        v = rng.uniform(500, 1300)
        c = CONFETE[i % len(CONFETE)]
        x = cx + math.cos(a) * v * u * 0.8
        y = cy + math.sin(a) * v * u * 0.8 + 600 * u * u
        rot = rng.uniform(0, 6) + u * rng.uniform(-8, 8)
        s = rng.uniform(8, 18)
        if y > HT + 40:
            continue
        if i % 3 == 0:
            d.ellipse([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=c)
        elif i % 3 == 1:
            d.polygon([(x + math.cos(rot + k * math.pi / 2) * s * (1 if k % 2 else 0.45),
                        y + math.sin(rot + k * math.pi / 2) * s * (1 if k % 2 else 0.45)) for k in range(4)], fill=c)
        else:
            d.line([(x + k * 7 * math.cos(rot) - 6 * math.sin(k * 1.6) * math.sin(rot),
                     y + k * 7 * math.sin(rot) + 6 * math.sin(k * 1.6) * math.cos(rot)) for k in range(5)], fill=c, width=5, joint="curve")


def il_holofotes(fr, t, ctx, **_):
    a = e_cubic((t - 0.1) / 0.8)
    if a <= 0:
        return

    def des(d, s):
        for k, (bx, c) in enumerate(((0.12, CORES["lima"]), (0.88, CORES["lilas"]))):
            ang = math.radians(90 + (1 if k == 0 else -1) * (18 + 14 * math.sin(t * 1.3 + k * 2.2)))
            ab = math.radians(11)
            x0, y0 = bx * WD * s, -20
            d.polygon([(x0, y0), (x0 + math.cos(ang - ab) * 1500 * s, y0 + math.sin(ang - ab) * 1500 * s),
                       (x0 + math.cos(ang + ab) * 1500 * s, y0 + math.sin(ang + ab) * 1500 * s)], fill=c + (int(150 * a),))
    _brilho_suave(fr, des, 22)


def il_equalizer(fr, t, ctx, trecho=None, **_):
    """Barrinhas de som ao lado de uma linha (a primeira, ou a que contém "trecho")."""
    ln = acha(ctx["linhas"], trecho) if trecho else ctx["linhas"][0]
    if not ln or t < 0.5:
        return
    d = ImageDraw.Draw(fr)
    x0 = (MARGEM_ESQ if ctx["esq"] else WD / 2 - ln["larg"] / 2) + ln["larg"] + 40
    base = ln["y"] + ln["tam"] * 0.95
    for i in range(6):
        h = 30 + 70 * abs(math.sin(t * (5 + i * 1.7) + i)) * e_cubic((t - 0.5) / 0.5)
        d.rounded_rectangle([x0 + i * 26, base - h, x0 + i * 26 + 16, base], 6, fill=CORES["lima"] if i % 2 else CORES["salmao"])


def _bezier(p0, p1, p2, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])


def il_aviao(fr, t, ctx, de="", para="", **_):
    """Rota pontilhada com um aviãozinho, na faixa livre abaixo do texto. Nomes das pontas em "de" e "para"."""
    zona = ctx["baixo"]
    y = (zona[0] + zona[1]) / 2
    p0, p1, p2 = (150, y + 40), (WD / 2, y - 150), (WD - 150, y + 10)
    u = e_cubic((t - 0.3) / 2.2)
    if u <= 0:
        return
    d = ImageDraw.Draw(fr)
    fl = fonte("semi", 30)
    if de:
        d.text((p0[0], p0[1] + 34), de, font=fl, fill=CORES["lilas"], anchor="mm")
    for k in range(int(u * 40)):
        q = _bezier(p0, p1, p2, k / 40)
        d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=CORES["lilas"])
    x, yy = _bezier(p0, p1, p2, u)
    x2, y2 = _bezier(p0, p1, p2, min(1, u + 0.01))
    ang = math.atan2(y2 - yy, x2 - x + 1e-6)
    s = 34
    d.polygon([(x + math.cos(ang) * s, yy + math.sin(ang) * s), (x + math.cos(ang + 2.5) * s, yy + math.sin(ang + 2.5) * s),
               (x + math.cos(ang + math.pi) * s * 0.3, yy + math.sin(ang + math.pi) * s * 0.3),
               (x + math.cos(ang - 2.5) * s, yy + math.sin(ang - 2.5) * s)], fill=CORES["lima"])
    if u >= 1:
        r = 14 * e_back((t - 2.5) / 0.4)
        d.ellipse([p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r], fill=CORES["lima"])
        if para:
            d.text((p2[0], p2[1] + 38), para, font=fl, fill=CORES["lima"], anchor="mm")


def il_faiscas(fr, t, ctx, trecho=None, t0=2.2, **_):
    """Brilhos piscando dos dois lados de uma linha (a última, ou a que contém "trecho")."""
    ln = acha(ctx["linhas"], trecho) if trecho else ctx["linhas"][-1]
    if not ln or t < t0:
        return
    d = ImageDraw.Draw(fr)
    rng = np.random.default_rng(7)
    cx, cy = _centro_linha(ln, ctx["esq"]), ln["y"] + ln["tam"] / 2
    for i in range(10):
        lado = 1 if i % 2 else -1                      # só nos flancos: nunca em cima do texto
        x = cx + lado * (ln["larg"] / 2 + rng.uniform(24, 96))
        y = cy + rng.uniform(-0.55, 0.55) * ln["tam"]
        s = (14 + 0.06 * ln["tam"]) * abs(math.sin(((t - t0) * 1.6 + rng.uniform(0, 1)) * math.pi))
        d.polygon([(x, y - s), (x + s * 0.25, y - s * 0.25), (x + s, y), (x + s * 0.25, y + s * 0.25), (x, y + s),
                   (x - s * 0.25, y + s * 0.25), (x - s, y), (x - s * 0.25, y - s * 0.25)],
                  fill=CORES["lima"] if i % 2 else CORES["branco"])


def il_coracoes(fr, t, ctx, **_):
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rng = np.random.default_rng(11)
    for i in range(14):
        x0 = rng.uniform(80, WD - 80)
        v = rng.uniform(90, 170)
        ph = rng.uniform(0, 8)
        k = rng.uniform(0.9, 1.6) * 0.8
        y = HT + 40 - ((t + ph) * v) % (HT + 120)
        x = x0 + 20 * math.sin(t * 2 + i)
        d.polygon([(x + k * 16 * math.sin(u) ** 3, y - k * (13 * math.cos(u) - 5 * math.cos(2 * u) - 2 * math.cos(3 * u) - math.cos(4 * u)))
                   for u in np.linspace(0, 2 * math.pi, 40)], fill=CONFETE[i % 5] + (110,))
    fr.alpha_composite(lay)


def il_pessoas(fr, t, ctx, **_):
    """Grade de 150 pontinhos que acendem junto com a contagem do slide."""
    ln = ctx["linha_contagem"]
    t0 = inicio_bloco(ctx["sl"], ln["bi"])
    n = round(150 * e_expo((t - t0 - ln["fx"]["atraso"]) / ln["fx"]["dc"])) if t > t0 else 0
    zona = ctx["baixo"]
    cols, rows, sp = 30, 5, 26
    x0 = WD / 2 - (cols - 1) * sp / 2
    y0 = (zona[0] + zona[1]) / 2 - (rows - 1) * sp / 2
    d = ImageDraw.Draw(fr)
    for k in range(cols * rows):
        x, y = x0 + (k % cols) * sp, y0 + (k // cols) * sp
        if k < n:
            d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=CONFETE[(k * 7) % 3])
        else:
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(60, 60, 66))


def il_globo(fr, t, ctx, pinos=None, **_):
    """Globo de arame girando na faixa abaixo do texto. "pinos": lista de [longitude, latitude]."""
    zona = ctx["baixo"]
    R = min(110, (zona[1] - zona[0]) / 2 - 8)
    a = e_cubic((t - 0.2) / 0.8)
    if R < 40 or a <= 0:
        return
    cx, cy = WD / 2, (zona[0] + zona[1]) / 2
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = CORES["azul"]
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=c + (int(255 * a),), width=3)
    for k in range(6):                                 # meridianos girando
        w = abs(R * math.cos(((k / 6 + t * 0.12) % 1.0) * math.pi))
        d.ellipse([cx - w, cy - R, cx + w, cy + R], outline=c + (int(150 * a),), width=2)
    for la in (-0.5, 0, 0.5):
        w = R * math.sqrt(1 - la * la)
        d.line([(cx - w, cy + la * R), (cx + w, cy + la * R)], fill=c + (int(255 * a),), width=2)
    for i, (lon, lat) in enumerate(pinos or []):
        t0 = 1.6 + i * 0.3
        lo, la = math.radians(lon) - t * 0.75, math.radians(lat)
        if t < t0 or math.cos(lo) < -0.1:
            continue
        x, y = cx + R * math.cos(la) * math.sin(lo), cy - R * math.sin(la)
        r = 11 * e_back((t - t0) / 0.35, 2.6)
        d.ellipse([x - r * 2, y - r * 2, x + r * 2, y + r * 2], outline=CORES["lima"], width=2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=CORES["lima"])
    fr.alpha_composite(lay)


def il_grafico(fr, t, ctx, **_):
    """Linha de crescimento que se desenha na faixa abaixo do texto."""
    zona = ctx["baixo"]
    y0, y1 = zona[0] + 10, zona[1] - 10
    u = e_cubic((t - 0.4) / 2.6)
    if y1 - y0 < 60 or u <= 0:
        return
    pts = []
    for k in range(60):
        x = k / 59
        pts.append((140 + x * (WD - 280), y1 - (x ** 2.2 * 0.9 + 0.08 * math.sin(x * 14) * x) * (y1 - y0)))
    n = max(2, int(u * len(pts)))
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line(pts[:n], fill=CORES["salmao"], width=6, joint="curve")
    hx, hy = pts[n - 1]
    for r, al in ((22, 60), (12, 255)):
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=CORES["lima"] + (al,))
    fr.alpha_composite(lay)


ILUS = dict(confete=il_confete, holofotes=il_holofotes, equalizer=il_equalizer, aviao=il_aviao, faiscas=il_faiscas,
            coracoes=il_coracoes, pessoas=il_pessoas, globo=il_globo, grafico=il_grafico)


# ---------------------------------------------------------------- composição e saída
def montar(sl):
    linhas, esq, topo, fim, _ = plano(sl)
    ctx = dict(linhas=linhas, esq=esq, sl=sl, topo=topo, fim=fim,
               cima=(150, topo - 10), baixo=(fim + 10, sl.get("baixo_ate", HT - 60)))
    for ln in linhas:
        if "count" in ln["fx"]:
            ctx["linha_contagem"] = ln
    return ctx


def _slide(proj, n):
    if not 1 <= n <= len(proj.slides):
        raise ErroWrapped(f"o slide {n} não existe; o projeto tem {len(proj.slides)}")
    return proj.slides[n - 1]


def quadro(proj, n, t, ctx=None):
    """Um quadro RGBA do slide n (contando de 1) no instante t, em segundos."""
    sl = _slide(proj, n)
    ctx = ctx or montar(sl)
    linhas, esq = ctx["linhas"], ctx["esq"]
    fr = fundo(paleta(sl.get("paleta", "lilas")), t, n, sl.get("centros")).convert("RGBA")
    escuro = Image.new("RGBA", (WD, HT), INK + (0,))
    escuro.putalpha(vinheta(int(max(0, ctx["topo"] - 110)), int(min(HT, ctx["fim"] + 110))))
    fr.alpha_composite(escuro)
    for il in sl.get("ilus", []):
        tipo, args = (il, {}) if isinstance(il, str) else (il["tipo"], {k: v for k, v in il.items() if k != "tipo"})
        ILUS[tipo](fr, t, ctx, **args)
    stickers = sl.get("stickers", [])
    for s in stickers:
        if s.get("atras"):
            desenha_sticker(fr, proj, s, t, linhas, esq)
    if "foto" in sl:
        desenha_foto(fr, proj, sl["foto"], t)
    desenha_texto(fr, sl, linhas, esq, t)
    for s in stickers:
        if not s.get("atras"):
            desenha_sticker(fr, proj, s, t, linhas, esq)
    assinatura(fr, proj)
    return fr


def _com_grao(fr, i=0):
    a = np.asarray(fr.convert("RGB")).astype(np.float32) + RUIDO[i % len(RUIDO)]
    return np.clip(a, 0, 255).astype(np.uint8)


def _tempo_png(sl):
    """Instante do PNG: perto do fim, com tudo já no lugar."""
    return sl.get("t_png", sl.get("t_ini", 0.0) + sl.get("dur", 6.0) - 0.4)


def salva_png(proj, n, arquivo, t=None):
    sl = _slide(proj, n)
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(_com_grao(quadro(proj, n, _tempo_png(sl) if t is None else t))).save(arquivo)
    return arquivo


def render_mp4(proj, n, arquivo):
    """Renderiza o slide n num MP4 H.264 1080x1350 a 30 fps, quadro a quadro, direto no ffmpeg."""
    if not shutil.which("ffmpeg"):
        raise ErroWrapped("ffmpeg não encontrado. Instale (brew install ffmpeg ou apt install ffmpeg) ou rode com --sem-mp4.")
    sl = _slide(proj, n)
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    ctx = montar(sl)
    camada_linha.cache_clear()
    t_ini = sl.get("t_ini", 0.0)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WD}x{HT}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(proj.config.get("crf", 17)),
                           "-preset", "medium", "-movflags", "+faststart", str(arquivo)], stdin=subprocess.PIPE)
    try:
        for i in range(int(sl.get("dur", 6.0) * FPS)):
            ff.stdin.write(_com_grao(quadro(proj, n, t_ini + i / FPS, ctx), i).tobytes())
    finally:
        ff.stdin.close()
        if ff.wait() != 0:
            raise ErroWrapped(f"o ffmpeg falhou ao gravar {arquivo.name}")
    return arquivo


def grade(pngs, arquivo, colunas=3, largura=360):
    """Junta os PNG numa grade JPG para bater o olho em tudo de uma vez."""
    alt = int(largura * HT / WD)
    linhas_ = math.ceil(len(pngs) / colunas)
    folha = Image.new("RGB", (colunas * largura, linhas_ * alt), INK)
    for k, p in enumerate(pngs):
        with Image.open(p) as im:
            folha.paste(im.convert("RGB").resize((largura, alt), Image.LANCZOS), ((k % colunas) * largura, (k // colunas) * alt))
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    folha.save(arquivo, quality=88)
    return arquivo


def renderizar(proj, saida=None, slides=None, mp4=None):
    """PNG de cada slide, grade JPG e MP4. slides limita tudo; mp4 limita só os vídeos ([] = nenhum)."""
    saida = Path(saida) if saida else proj.base / "saida"
    quais = slides or list(range(1, len(proj.slides) + 1))
    for n in quais + (mp4 or []):
        _slide(proj, n)
    pngs = []
    for n in quais:
        pngs.append(salva_png(proj, n, saida / "png" / f"slide-{n:02d}.png"))
        print(f"png  {pngs[-1]}", flush=True)
    print(f"jpg  {grade(pngs, saida / 'grade.jpg')}", flush=True)
    videos = quais if mp4 is None else [n for n in mp4 if n in quais]
    if videos and not shutil.which("ffmpeg"):
        raise ErroWrapped("ffmpeg não encontrado: os PNG saíram, os MP4 não. Instale com brew install ffmpeg ou apt install ffmpeg.")
    for n in videos:                                   # um por vez: cabe em máquina de 8 GB
        print(f"mp4  {render_mp4(proj, n, saida / 'mp4' / f'slide-{n:02d}.mp4')}", flush=True)
    return saida
