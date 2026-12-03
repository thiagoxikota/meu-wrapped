#!/usr/bin/env bash
# Prepara o meu-wrapped: confere Python, Pillow, numpy e ffmpeg e baixa as fontes livres.
# Fontes: Inter Display (SIL Open Font License 1.1, https://github.com/rsms/inter).
# No Linux sem emoji colorido, baixa também a Noto Color Emoji (SIL OFL 1.1).
set -euo pipefail
cd "$(dirname "$0")"

INTER_URL="https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"
NOTO_URL="https://github.com/googlefonts/noto-emoji/raw/v2026-09-24-unicode18_0/2D/fonts/NotoColorEmoji.ttf"
FONTES="engine/fonts"
falta=0

echo "1/3 Python, Pillow e numpy"
if ! command -v python3 >/dev/null; then
  echo "  falta o python3. Instale em https://www.python.org/downloads/ e rode de novo."; exit 1
fi
if ! python3 -c "import PIL, numpy" 2>/dev/null; then
  echo "  instalando Pillow e numpy..."
  if ! python3 -m pip install --quiet -r requirements.txt 2>/dev/null; then
    echo "  o pip recusou instalar no Python do sistema. Use um ambiente virtual:"
    echo "    python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
    falta=1
  fi
fi
python3 -c "import PIL, numpy; print('  ok: Pillow', PIL.__version__, '| numpy', numpy.__version__)" 2>/dev/null || true

echo "2/3 ffmpeg"
if command -v ffmpeg >/dev/null; then
  echo "  ok: $(ffmpeg -version | head -1 | cut -d' ' -f1-3)"
else
  echo "  falta o ffmpeg (sem ele saem só os PNG). macOS: brew install ffmpeg | Linux: sudo apt install ffmpeg"
  falta=1
fi

echo "3/3 fontes"
mkdir -p "$FONTES"
if [ -f "$FONTES/InterDisplay-Black.otf" ] && [ -f "$FONTES/InterDisplay-ExtraBold.otf" ] \
   && [ -f "$FONTES/InterDisplay-SemiBold.otf" ] && [ -f "$FONTES/InterDisplay-Medium.otf" ]; then
  echo "  ok: Inter Display já está em $FONTES"
else
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  echo "  baixando a Inter (34 MB, só quatro arquivos ficam)..."
  curl -fsSL -o "$tmp/inter.zip" "$INTER_URL"
  unzip -q -j -o "$tmp/inter.zip" \
    "extras/otf/InterDisplay-Black.otf" "extras/otf/InterDisplay-ExtraBold.otf" \
    "extras/otf/InterDisplay-SemiBold.otf" "extras/otf/InterDisplay-Medium.otf" -d "$FONTES"
  unzip -q -p "$tmp/inter.zip" "LICENSE.txt" > "$FONTES/LICENCA-Inter.txt"
  echo "  ok: Inter Display em $FONTES"
fi

if [ "$(uname)" = "Linux" ] && [ ! -f "$FONTES/NotoColorEmoji.ttf" ] \
   && ! find /usr/share/fonts /usr/local/share/fonts "$HOME/.fonts" "$HOME/.local/share/fonts" -name "NotoColorEmoji.ttf" 2>/dev/null | grep -q .; then
  echo "  baixando a Noto Color Emoji (11 MB)..."
  curl -fsSL -o "$FONTES/NotoColorEmoji.ttf" "$NOTO_URL" || echo "  não consegui baixar o emoji; os stickers de emoji viram um brilho desenhado."
fi

echo
if [ "$falta" = "0" ]; then
  echo "Pronto. Teste com: python3 -m engine render exemplo/wrapped.json --mp4 1"
else
  echo "Quase. Resolva os itens marcados com 'falta' acima e rode ./setup.sh de novo."
fi
