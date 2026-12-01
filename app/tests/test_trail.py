import json
from datetime import datetime, timedelta, timezone

import pandas as pd
from sqlalchemy import create_engine, text

import data

NOW = datetime.now(timezone.utc).replace(microsecond=0)


def state(xp=0, themes=None, lessons=None, weak=None):
    return {"xp": xp, "themes": themes or {}, "lessons": lessons or {}, "weak": weak or {}}


def engine_with(rows):
    engine = create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE progresso_trilha (learner_id TEXT PRIMARY KEY, estado TEXT, atualizado_em TIMESTAMP)"))
        for learner, st, when in rows:
            conn.execute(text("INSERT INTO progresso_trilha VALUES (:l, :e, :w)"),
                         {"l": learner, "e": json.dumps(st), "w": when})
    return engine


def test_empty_without_the_table():
    trail = data.load_trail(create_engine("sqlite://"))
    assert trail.empty
    summary = data.trail_summary(trail, NOW)
    assert summary["perfis"] == 0 and summary["aprovacao_por_prova"] is None
    assert data.trail_by_theme(trail).empty and data.trail_weak_signs(trail).empty


def test_summary_counts_profiles_lessons_and_exams():
    engine = engine_with([
        ("a", state(xp=100, themes={"escola": {"attempts": 2, "passed": True, "best_score": 0.8}},
                    lessons={"escola-1": {"completions": 3}}, weak={"ESCOLA": 1}), NOW - timedelta(hours=1)),
        ("b", state(xp=20, themes={"escola": {"attempts": 1, "passed": False, "best_score": 0.5, "first_try": False},
                                   "familia": {"attempts": 0}}, weak={"ESCOLA": 2, "MÃE": 1, "PAI": 0}),
         NOW - timedelta(days=3)),
    ])
    trail = data.load_trail(engine)
    summary = data.trail_summary(trail, NOW - timedelta(hours=24))
    assert summary["perfis"] == 2 and summary["ativos"] == 1
    assert summary["xp_medio"] == 60
    assert summary["aulas_concluidas"] == 3
    assert summary["provas"] == 3 and summary["aprovacoes"] == 1
    assert abs(summary["aprovacao_por_prova"] - 1 / 3) < 1e-9

    themes = data.trail_by_theme(trail).set_index("tema")
    assert themes.loc["escola", "perfis"] == 2 and themes.loc["escola", "aprovados"] == 1
    assert abs(themes.loc["escola", "melhor nota média"] - 0.65) < 1e-9
    assert pd.isna(themes.loc["familia", "melhor nota média"])

    weak = data.trail_weak_signs(trail)
    assert list(weak["sinal"]) == ["ESCOLA", "MÃE"] and list(weak["perfis"]) == [2, 1]
