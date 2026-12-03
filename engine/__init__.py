"""meu-wrapped: motor de carrossel animado no estilo retrospectiva do ano.

Uso: python3 -m engine render exemplo/wrapped.json
"""
from .motor import carregar, validar, quadro, render_mp4, salva_png, grade, renderizar  # noqa: F401

__version__ = "1.0.0"
