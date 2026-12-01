"""Onde fica o progresso da trilha: um JSON por pessoa (perfil anônimo, `X-Learner-Id`).

- `SqlRepository`: tabela `progresso_trilha` no Postgres do compose (`SINALIZA_LEARN_DATABASE_URL`). O progresso
  sobrevive a reinícios da API. Guarda só o id anônimo gerado pelo navegador e números do progresso: nada de
  texto digitado nem dado pessoal.
- `MemoryRepository`: sem banco configurado (desenvolvimento e testes). Some ao reiniciar a API.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Protocol

logger = logging.getLogger("sinaliza.learn")


class Repository(Protocol):
    def load(self, learner_id: str) -> dict | None: ...

    def save(self, learner_id: str, state: dict) -> None: ...

    def delete(self, learner_id: str) -> None: ...


class MemoryRepository:
    def __init__(self) -> None:
        # Guarda o JSON em texto, como o banco: o que não serializa falha aqui também.
        self._rows: dict[str, str] = {}

    def load(self, learner_id: str) -> dict | None:
        row = self._rows.get(learner_id)
        return json.loads(row) if row is not None else None

    def save(self, learner_id: str, state: dict) -> None:
        self._rows[learner_id] = json.dumps(state, ensure_ascii=False)

    def delete(self, learner_id: str) -> None:
        self._rows.pop(learner_id, None)

    def clear(self) -> None:
        self._rows.clear()


class SqlRepository:
    def __init__(self, database_url: str):
        from sqlalchemy import Column, DateTime, MetaData, String, Table, Text, create_engine

        self._engine = create_engine(database_url, pool_pre_ping=True)
        metadata = MetaData()
        self._table = Table(
            "progresso_trilha",
            metadata,
            Column("learner_id", String(64), primary_key=True),
            Column("estado", Text, nullable=False),
            Column("atualizado_em", DateTime(timezone=True), nullable=False),
        )
        self._metadata = metadata
        self._schema_ready = False

    def _ready(self) -> None:
        if not self._schema_ready:
            self._metadata.create_all(self._engine)
            self._schema_ready = True

    def load(self, learner_id: str) -> dict | None:
        from sqlalchemy import select

        self._ready()
        with self._engine.connect() as conn:
            row = conn.execute(select(self._table.c.estado).where(self._table.c.learner_id == learner_id)).first()
        return json.loads(row[0]) if row else None

    def save(self, learner_id: str, state: dict) -> None:
        self._ready()
        values = {"estado": json.dumps(state, ensure_ascii=False), "atualizado_em": datetime.now(timezone.utc)}
        with self._engine.begin() as conn:
            updated = conn.execute(
                self._table.update().where(self._table.c.learner_id == learner_id).values(**values)
            ).rowcount
            if not updated:
                conn.execute(self._table.insert().values(learner_id=learner_id, **values))

    def delete(self, learner_id: str) -> None:
        self._ready()
        with self._engine.begin() as conn:
            conn.execute(self._table.delete().where(self._table.c.learner_id == learner_id))


def create_repository(database_url: str | None) -> Repository:
    """Postgres se houver URL e o SQLAlchemy estiver instalado; senão memória (e avisa no log)."""
    if not database_url:
        logger.info("progresso da trilha em memória (sem SINALIZA_LEARN_DATABASE_URL)")
        return MemoryRepository()
    try:
        return SqlRepository(database_url)
    except ImportError as error:
        logger.warning("progresso da trilha em memória: %s", error)
        return MemoryRepository()
