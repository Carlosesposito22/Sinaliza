import logging
import os
import time
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import phrases
from .embeddings import build_embedder
from .generator import PoseGenerator, StubGenerator
from .inference_log import InferenceLog, clean_origin
from .learn.router import router as learn_router
from .learn.schemas import CONTRACT_VERSION
from .model_provider import create_provider
from .motion_generator import MotionPlayback
from .schemas import (
    CategoriesResponse,
    SignInfo,
    TranslateRequest,
    TranslateResponse,
    VocabularyResponse,
    WordMatch,
)
from .text_to_gloss import TextToGloss
from .vocabulary import Vocabulary

logger = logging.getLogger("sinaliza")

app = FastAPI(title="Sinaliza API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
# Trilha de aprendizado (`/learn/*`): regra, não ML. Progresso no Postgres quando SINALIZA_LEARN_DATABASE_URL existe.
app.include_router(learn_router)

vocabulary = Vocabulary.load()
threshold = os.environ.get("SINALIZA_APPROX_THRESHOLD")
text_to_gloss = TextToGloss(
    vocabulary,
    build_embedder(),
    float(threshold) if threshold else None,
    # Padrão "false" (decidido em 2026-11-30): palavra do vocabulário curado nunca é descartada pelo modelo; ele
    # decide as de fora (aproximar ou descartar) e a decisão dele aparece em `decision`/`probability` de todas.
    # Motivo: nas 57 frases de exemplo o modelo descartou 5 de 158 sinais curados, todos erros ("quero", "compro").
    # "true" volta a deixar o modelo descartar qualquer palavra.
    model_discards_known=os.environ.get("SINALIZA_MODEL_DISCARDS_KNOWN", "false").lower() == "true",
)

# ML nosso: o classificador T1 (manter ou descartar cada palavra) vem do MLflow, em segundo plano.
model_provider = create_provider(dict(os.environ))
model_provider.start()
inference_log = InferenceLog(
    os.environ.get("SINALIZA_LOG_DATABASE_URL"),
    os.environ.get("SINALIZA_LOG_TEXT", "false").lower() == "true",
)


def create_generator(motions_path: str | None) -> PoseGenerator:
    """`MotionPlayback` se `motions_path` apontar para um arquivo de movimentos; senão o stub.

    Arquivo ausente ou inválido **não derruba a API**: cai no stub e avisa no log (e a
    resposta traz `generator: "stub"`, para a interface avisar que a animação é de teste).
    """
    if not motions_path:
        return StubGenerator()
    try:
        generator = MotionPlayback.load(Path(motions_path))
    except (OSError, ValueError, KeyError) as error:
        logger.warning("movimentos indisponíveis em %s (%s); usando o stub", motions_path, error)
        return StubGenerator()
    logger.info("movimentos carregados de %s: %d sinais", motions_path, len(generator.motions))
    return generator


generator: PoseGenerator = create_generator(os.environ.get("SINALIZA_MOTIONS"))


@app.get("/health")
def health() -> dict[str, str | bool]:
    """`model` mostra qual decide as palavras agora; `carregando` enquanto o modelo ainda não chegou."""
    classifier = model_provider.get()
    if classifier is not None:
        model = classifier.version
    elif model_provider.enabled and model_provider.settled:
        model = "lista-fixa (modelo indisponível)"
    elif model_provider.enabled:
        model = "lista-fixa (carregando o modelo)"
    else:
        model = "lista-fixa"
    return {"status": "ok", "contract_version": CONTRACT_VERSION, "mock": False, "model": model}


@app.get("/privacy")
def privacy() -> dict[str, bool | int | str]:
    """O que a API guarda do que a pessoa digita, para o web mostrar o aviso certo (regra, não ML).

    Por padrão o texto não é guardado: ficam só números do monitoramento do modelo. Com `SINALIZA_LOG_TEXT=true`,
    o texto fica até o DAG `monitoramento` apagá-lo, depois de `SINALIZA_RETENCAO_DIAS` dias.
    """
    return {
        "stores_text": inference_log.log_text,
        "retention_days": int(os.environ.get("SINALIZA_RETENCAO_DIAS", "30")),
        "purpose": "acompanhar o desempenho do modelo e achar palavras que faltam no vocabulário",
    }


@app.get("/ready")
def ready() -> dict[str, str]:
    """200 quando a primeira tentativa de carregar o modelo terminou; 503 enquanto carrega.

    Usado pelo healthcheck do compose para a API passar pelo pico de memória da carga (~2,8 GB) antes de o
    Airflow subir. Sem modelo registrado (máquina nova), também fica pronta e atende com a lista fixa.
    """
    if not model_provider.settled:
        raise HTTPException(status_code=503, detail="carregando o modelo")
    return {"status": "ready"}


@app.get("/vocabulary", response_model=VocabularyResponse)
def get_vocabulary() -> VocabularyResponse:
    return VocabularyResponse(
        signs=[
            SignInfo(gloss=s.gloss, forms=list(s.forms), contexts=list(s.contexts), note=s.note)
            for s in vocabulary.signs
        ]
    )


@app.get("/categories", response_model=CategoriesResponse)
def get_categories() -> CategoriesResponse:
    return CategoriesResponse(categories=phrases.load())


@app.post("/translate", response_model=TranslateResponse)
def translate(
    request: TranslateRequest,
    background: BackgroundTasks,
    x_origem: str | None = Header(default=None),
) -> TranslateResponse:
    started = time.perf_counter()
    classifier = model_provider.get()
    decisions = None
    if classifier is not None:
        try:
            decisions = classifier.decide(request.text)
        except Exception:
            logger.exception("falha no classificador; usando a lista fixa nesta requisição")
    matches = text_to_gloss.resolve(request.text, decisions)
    if not matches:
        raise HTTPException(status_code=422, detail="o texto não contém palavras")
    glosses = TextToGloss.glosses(matches)
    if not glosses:
        raise HTTPException(
            status_code=422,
            detail=f"nenhuma palavra do texto tem sinal no vocabulário ({len(vocabulary.signs)} sinais)",
        )
    try:
        pose = generator.generate(glosses)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    latency_ms = round((time.perf_counter() - started) * 1000)
    used_model = decisions is not None
    model_version = classifier.version if used_model else "lista-fixa"
    background.add_task(
        inference_log.record,
        text=request.text,
        matches=matches,
        model_version=model_version,
        used_model=used_model,
        latency_ms=latency_ms,
        origin=clean_origin(x_origem),
    )
    return TranslateResponse(
        text=request.text,
        glosses=glosses,
        matches=[WordMatch(**vars(m)) for m in matches],
        generator=generator.name,
        pose=pose,
        model_version=model_version,
        latency_ms=latency_ms,
    )
