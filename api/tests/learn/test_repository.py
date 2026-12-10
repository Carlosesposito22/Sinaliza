"""O progresso da trilha sobrevive a um reinício da API quando fica no banco. Regra, não ML."""

from datetime import date

import pytest

from app.learn.repository import MemoryRepository, SqlRepository, create_repository
from app.learn.router import content
from app.learn.schemas import CompleteRequest
from app.learn.store import Store

pytest.importorskip("sqlalchemy")

DAY = date(2026, 11, 30)


def first_lesson():
    return content.theme_lessons[content.theme_order[0]][0]


def test_progresso_volta_igual_depois_de_reiniciar(tmp_path):
    url = f"sqlite:///{tmp_path / 'trilha.db'}"
    store = Store(content, SqlRepository(url))
    lesson = first_lesson()
    store.complete("pessoa-1", lesson, CompleteRequest(correct=9, total=10, mistakes=[f"{lesson}-e5"]), DAY)
    before = store.progress("pessoa-1", DAY)

    restarted = Store(content, SqlRepository(url))
    after = restarted.progress("pessoa-1", DAY)
    assert after == before
    assert after.xp > 0 and after.review_signs == 1
    assert restarted.achievements("pessoa-1", DAY).unlocked_count >= 1


def test_sessao_de_treino_sobrevive_ao_reinicio(tmp_path):
    url = f"sqlite:///{tmp_path / 'trilha.db'}"
    store = Store(content, SqlRepository(url))
    lesson = first_lesson()
    store.complete("pessoa-2", lesson, CompleteRequest(correct=10, total=10), DAY)
    session = store.challenge("pessoa-2", DAY)

    restarted = Store(content, SqlRepository(url))
    assert restarted.has_session("pessoa-2", session.id)
    total = len(session.exercises)
    result = restarted.complete_practice("pessoa-2", session.id, CompleteRequest(correct=total, total=total), DAY)
    assert result.passed and not restarted.has_session("pessoa-2", session.id)


def test_zerar_apaga_do_banco(tmp_path):
    repository = SqlRepository(f"sqlite:///{tmp_path / 'trilha.db'}")
    store = Store(content, repository)
    store.complete("pessoa-3", first_lesson(), CompleteRequest(correct=10, total=10), DAY)
    store.reset("pessoa-3")
    assert repository.load("pessoa-3") is None and store.progress("pessoa-3", DAY).xp == 0


def test_sem_url_fica_em_memoria():
    assert isinstance(create_repository(None), MemoryRepository)


def test_criacao_da_tabela_concorrente_nao_derruba_a_requisicao(tmp_path, monkeypatch):
    """No Postgres, dois CREATE TABLE simultâneos fazem o segundo falhar; a requisição tem de seguir normalmente."""
    from sqlalchemy.exc import DBAPIError

    repo = SqlRepository(f"sqlite:///{tmp_path / 'trilha.db'}")
    real_create_all = repo._metadata.create_all
    calls = []

    def create_all_failing_once(engine):
        calls.append(engine)
        if len(calls) == 1:
            real_create_all(engine)  # a "outra conexão" criou a tabela...
            raise DBAPIError("CREATE TABLE progresso_trilha", {}, Exception("duplicate key pg_type"))  # ...e esta falhou
        real_create_all(engine)

    monkeypatch.setattr(repo._metadata, "create_all", create_all_failing_once)
    assert repo.load("pessoa-x") is None
    repo.save("pessoa-x", {"xp": 1})
    assert repo.load("pessoa-x") == {"xp": 1}
    assert len(calls) == 2


def test_primeiro_acesso_com_varias_rotas_ao_mesmo_tempo(tmp_path):
    """O web pede progresso, trilha e conquistas juntos no primeiro acesso de um perfil novo."""
    from concurrent.futures import ThreadPoolExecutor

    store = Store(content, SqlRepository(f"sqlite:///{tmp_path / 'trilha.db'}"))
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda _: store.progress("pessoa-nova", DAY), range(12)))
    assert all(r == results[0] for r in results)
