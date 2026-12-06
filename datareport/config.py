"""Constantes e configuração do DataReport (v2).

A logo não fica mais embutida em base64 no código: ela vive em
datareport/assets/logo.png e é carregada aqui em tempo de execução.
"""
import base64
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("datareport")

UNIQUE_RATIO_THRESHOLD = 0.85
TOP_N_CATEGORIES = 8
CHART_DPI = 130
CORR_THRESHOLD = 0.5
OUTLIER_SIGMA = 3.0

MAX_ROWS_FULL = 50_000   # acima disso, usa amostragem
SAMPLE_ROWS = 10_000     # tamanho da amostra para arquivos grandes

PALETTE = ["#f59e0b", "#ef4444", "#10b981", "#3b82f6",
           "#8b5cf6", "#ec4899", "#06b6d4", "#84cc16"]

STAT_LABELS: dict[str, str] = {
    "count": "Contagem",         "mean":  "Média",
    "std":   "Desvio Padrão",    "min":   "Mínimo",
    "5%":    "Percentil 5%",     "25%":   "1º Quartil (25%)",
    "50%":   "Mediana (50%)",    "75%":   "3º Quartil (75%)",
    "95%":   "Percentil 95%",    "max":   "Máximo",
    "skew":  "Assimetria",       "kurt":  "Curtose",
    "mode":  "Moda",
}

# Nota de qualidade: (pontuação mínima, letra, cor)
QUALITY_GRADES = [
    (90, "A", "#16a34a"), (75, "B", "#2563eb"),
    (60, "C", "#d97706"), (40, "D", "#ea580c"), (0, "F", "#dc2626"),
]


def _load_logo_b64() -> str:
    """Lê a logo de assets/logo.png e devolve em base64 ("" se ausente)."""
    try:
        raw = (Path(__file__).parent / "assets" / "logo.png").read_bytes()
        return base64.b64encode(raw).decode()
    except OSError:
        log.warning("Logo não encontrada em datareport/assets/logo.png")
        return ""


LOGO_B64 = _load_logo_b64()
