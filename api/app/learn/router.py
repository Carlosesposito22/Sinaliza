"""Endpoints da trilha de aprendizado (`/learn/*`, contrato v2). Regra, não ML.

Conteúdo de data/trilha.json (só os 210 sinais do vocabulário curado), correção da prova e do treino em
`grading.py`, conquistas em `achievements.py`, progresso em `store.py` (Postgres no compose, ver `repository.py`).
"""

import os
from datetime import date

from fastapi import APIRouter, Header, HTTPException, Response

from .content import Content, load_signs, load_trilha
from .grading import grade_answer
from .repository import create_repository
from .schemas import (
    AchievementsResponse,
    CheckRequest,
    CheckResult,
    CompleteRequest,
    DictionaryResponse,
    Exam,
    ExamResult,
    ExamSubmit,
    Lesson,
    LessonResult,
    PathResponse,
    Practice,
    PracticeResult,
    Progress,
    SignCheck,
)
from .store import Store

router = APIRouter(prefix="/learn", tags=["trilha"])

content = Content(load_trilha(), load_signs())
store = Store(content, create_repository(os.environ.get("SINALIZA_LEARN_DATABASE_URL")))

# `X-Fake-Today: AAAA-MM-DD` simula outra data (testa sequência de dias e desafio do dia sem esperar).
# Desligado por padrão: só os testes e quem roda localmente com SINALIZA_LEARN_FAKE_TODAY=true o usam.
ALLOW_FAKE_TODAY = os.environ.get("SINALIZA_LEARN_FAKE_TODAY", "false").lower() == "true"


def learner(x_learner_id: str | None) -> str:
    if not x_learner_id or not x_learner_id.strip():
        raise HTTPException(status_code=400, detail="envie o cabeçalho X-Learner-Id (um UUID gerado pelo front)")
    who = x_learner_id.strip()
    if len(who) > 64:
        raise HTTPException(status_code=400, detail="X-Learner-Id deve ter no máximo 64 caracteres")
    return who


def today_from(x_fake_today: str | None) -> date:
    if not x_fake_today or not ALLOW_FAKE_TODAY:
        return date.today()
    try:
        return date.fromisoformat(x_fake_today)
    except ValueError as error:
        raise HTTPException(status_code=400, detail="X-Fake-Today deve ser AAAA-MM-DD") from error


@router.get("/path", response_model=PathResponse)
def learn_path() -> PathResponse:
    return content.path()


@router.get("/lessons/{lesson_id}", response_model=Lesson)
def learn_lesson(lesson_id: str) -> Lesson:
    lesson = content.lessons.get(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail=f"lição desconhecida: {lesson_id}")
    return lesson


@router.get("/progress", response_model=Progress)
def learn_progress(x_learner_id: str | None = Header(default=None), x_fake_today: str | None = Header(default=None)) -> Progress:
    return store.progress(learner(x_learner_id), today_from(x_fake_today))


@router.post("/lessons/{lesson_id}/complete", response_model=LessonResult)
def learn_complete(
    lesson_id: str,
    request: CompleteRequest,
    x_learner_id: str | None = Header(default=None),
    x_fake_today: str | None = Header(default=None),
) -> LessonResult:
    who = learner(x_learner_id)
    today = today_from(x_fake_today)
    if lesson_id not in content.lessons:
        raise HTTPException(status_code=404, detail=f"lição desconhecida: {lesson_id}")
    if store.progress(who, today).lessons[lesson_id].status == "locked":
        raise HTTPException(status_code=409, detail="aula bloqueada: conclua a anterior (ou a prova do tema anterior) primeiro")
    return store.complete(who, lesson_id, request, today)


def known_theme(theme_id: str) -> str:
    if theme_id not in content.exams:
        raise HTTPException(status_code=404, detail=f"tema desconhecido: {theme_id}")
    return theme_id


EXAM_CLOSED = "prova bloqueada: conclua todas as aulas do tema primeiro"


@router.get("/themes/{theme_id}/exam", response_model=Exam)
def learn_exam(
    theme_id: str,
    x_learner_id: str | None = Header(default=None),
    x_fake_today: str | None = Header(default=None),
) -> Exam:
    """As questões da prova, sem o gabarito: o avatar toca `glosses` e a pessoa escreve o que entendeu."""
    who = learner(x_learner_id)
    known_theme(theme_id)
    if not store.exam_open(who, theme_id, today_from(x_fake_today)):
        raise HTTPException(status_code=409, detail=EXAM_CLOSED)
    theme = next(t for t in content.themes if t.id == theme_id)
    return Exam(
        theme_id=theme_id,
        title=f"Prova: {theme.title}",
        pass_score=theme.exam.pass_score,
        questions=content.exam_questions(theme_id, store.exam_seed(who, theme_id)),
    )


@router.post("/themes/{theme_id}/exam", response_model=ExamResult)
def learn_exam_submit(
    theme_id: str,
    request: ExamSubmit,
    x_learner_id: str | None = Header(default=None),
    x_fake_today: str | None = Header(default=None),
) -> ExamResult:
    """Corrige a prova (regra, não ML). Questão sem resposta vale 0."""
    who = learner(x_learner_id)
    today = today_from(x_fake_today)
    known_theme(theme_id)
    if not store.exam_open(who, theme_id, today):
        raise HTTPException(status_code=409, detail=EXAM_CLOSED)
    unknown = [a.question_id for a in request.answers if content.exam_item(theme_id, a.question_id) is None]
    if unknown:
        raise HTTPException(status_code=422, detail=f"questões que não são deste tema: {', '.join(unknown)}")
    return store.submit_exam(who, theme_id, request, today)


@router.get("/achievements", response_model=AchievementsResponse)
def learn_achievements(
    x_learner_id: str | None = Header(default=None),
    x_fake_today: str | None = Header(default=None),
) -> AchievementsResponse:
    """Todas as conquistas (medalhas e troféus), ganhas ou não, com quanto falta para cada uma."""
    return store.achievements(learner(x_learner_id), today_from(x_fake_today))


@router.post("/check", response_model=CheckResult)
def learn_check(request: CheckRequest) -> CheckResult:
    """Corrige uma resposta escrita de treino (`sign_to_text`) com a mesma regra da prova. Não grava nada."""
    unknown = [g for g in request.glosses if g not in content.vocabulary]
    if unknown:
        raise HTTPException(status_code=422, detail=f"sinais fora do vocabulário: {', '.join(unknown)}")
    grade = grade_answer(request.answer, request.glosses, content.accept_table, request.text)
    return CheckResult(
        correct=grade.score >= 1,
        score=grade.score,
        expected_text=request.text,
        signs=[SignCheck(gloss=s.gloss, word=content.word(s.gloss), correct=s.correct) for s in grade.signs],
        extra_words=grade.extra_words,
    )


@router.get("/review", response_model=Practice)
def learn_review(x_learner_id: str | None = Header(default=None)) -> Practice:
    """Sessão de revisão com os sinais que a pessoa mais errou em aulas e provas."""
    session = store.review(learner(x_learner_id))
    if session is None:
        raise HTTPException(status_code=409, detail="nada para revisar: você não tem erros pendentes")
    return session


@router.get("/challenge", response_model=Practice)
def learn_challenge(x_learner_id: str | None = Header(default=None), x_fake_today: str | None = Header(default=None)) -> Practice:
    """Desafio do dia: sinais sorteados entre os que a pessoa já viu (o mesmo sorteio o dia todo)."""
    session = store.challenge(learner(x_learner_id), today_from(x_fake_today))
    if session is None:
        raise HTTPException(status_code=409, detail="conclua uma aula primeiro: o desafio usa sinais que você já viu")
    return session


@router.post("/practice/{session_id}/complete", response_model=PracticeResult)
def learn_practice_complete(
    session_id: str,
    request: CompleteRequest,
    x_learner_id: str | None = Header(default=None),
    x_fake_today: str | None = Header(default=None),
) -> PracticeResult:
    who = learner(x_learner_id)
    if not store.has_session(who, session_id):
        raise HTTPException(status_code=404, detail="sessão de treino desconhecida ou já concluída")
    return store.complete_practice(who, session_id, request, today_from(x_fake_today))


@router.get("/dictionary", response_model=DictionaryResponse)
def learn_dictionary(x_learner_id: str | None = Header(default=None)) -> DictionaryResponse:
    """Os 210 sinais do vocabulário curado, com os que a pessoa já viu nas aulas marcados."""
    return store.dictionary(learner(x_learner_id))


@router.delete("/progress", status_code=204)
def learn_reset(x_learner_id: str | None = Header(default=None)) -> Response:
    """Zera o progresso de quem chamou (perfil anônimo; usado na tela de perfil)."""
    store.reset(learner(x_learner_id))
    return Response(status_code=204)
