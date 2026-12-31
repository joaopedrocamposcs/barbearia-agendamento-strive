"""Configuração lida de variáveis de ambiente (e do arquivo .env local)."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _carregar_dotenv() -> None:
    """Lê um .env simples da raiz do projeto, sem biblioteca extra."""
    arquivo = RAIZ / ".env"
    if not arquivo.exists():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip())


_carregar_dotenv()

PAGAMENTO_MODO = os.getenv("PAGAMENTO_MODO", "sandbox").lower()  # sandbox | mock
JUNTOS_SE_FAZ_TOKEN = os.getenv("JUNTOS_SE_FAZ_API_TOKEN") or os.getenv(
    "JUNTOS_SE_FAZ_TOKEN", ""
)
JUNTOS_SE_FAZ_BASE_URL = os.getenv(
    "JUNTOS_SE_FAZ_BASE_URL", "https://www.juntosefaz.com.br/gateway/api/v1"
).rstrip("/")
DATABASE_PATH = os.getenv("DATABASE_PATH", str(RAIZ / "barbearia.db"))
