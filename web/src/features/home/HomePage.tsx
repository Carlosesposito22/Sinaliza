// Página inicial: o próximo passo em destaque (a palavra do próximo sinal, dentro do visor da logo) e as
// outras partes do app em uma lista agrupada. Dados do LearnContext (trilha e progresso), de
// GET /learn/lessons/{id} (as palavras da próxima aula) e de GET /learn/achievements. Só front; não é ML.
import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { BookOpenText, Flame, MessageSquareText, RotateCcw, Route, Trophy, Zap } from "lucide-react";
import type { AchievementsResponse, Lesson } from "../../contract";
import { fetchAchievements, fetchLesson } from "../../learnApi";
import { Logo } from "../../ui/Logo";
import { useLearn } from "../progress/LearnContext";
import { profileStats } from "../trail/trail";
import { nextAction } from "./home";

// O que a próxima aula ensina: as palavras dos sinais novos, ou as frases numa aula de frases.
function lessonWords(lesson: Lesson): string[] {
  const words = lesson.exercises.flatMap((e) => {
    if (e.type === "learn_sign") return [e.word_pt];
    if (e.type === "learn_phrase") return [e.text];
    return [];
  });
  return [...new Set(words)];
}

export function HomePage() {
  const { path, progress, error, reload } = useLearn();
  const [achievements, setAchievements] = useState<AchievementsResponse | null>(null);
  const [preview, setPreview] = useState<string[]>([]);

  const next = nextAction(path, progress);
  const stats = profileStats(path, progress);
  const lessonId = next.to.startsWith("/licao/") ? next.to.slice("/licao/".length) : null;

  useEffect(() => {
    fetchAchievements().then(setAchievements, () => setAchievements(null));
  }, [progress]);

  useEffect(() => {
    if (!lessonId) {
      setPreview([]);
      return;
    }
    fetchLesson(lessonId).then((lesson) => setPreview(lessonWords(lesson)), () => setPreview([]));
  }, [lessonId]);

  const [first, ...rest] = preview;
  const phrases = first?.includes(" ") ?? false;

  return (
    <main className="home">
      {/* No celular não há barra de cima: a marca aparece aqui. */}
      <span className="home-brand">
        <Logo size="sm" />
      </span>
      <section className="home-hero" aria-labelledby="home-title">
        <div className="home-intro">
          <h1 id="home-title">Aprenda os primeiros sinais de Libras com um avatar</h1>
          <p className="home-lead">
            Um tema por vez, em aulas curtas. No fim de cada tema, o avatar sinaliza sem legenda e você escreve o que
            entendeu.
          </p>
          <Link to={next.to} className="btn btn-primary btn-lg home-cta">
            {next.label}
          </Link>
          {next.detail && <p className="home-cta-detail">{next.detail}</p>}
          {progress && (
            <p className="home-stats">
              <span>
                <Flame aria-hidden="true" className="ic-flame" />
                {progress.streak_days} {progress.streak_days === 1 ? "dia seguido" : "dias seguidos"}
              </span>
              <span>
                <Zap aria-hidden="true" className="ic-zap" />
                {progress.xp} XP
              </span>
              <span>Nível {progress.level}</span>
            </p>
          )}
          {error && !progress && (
            <p className="hero-error" role="alert">
              {error}{" "}
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => void reload()}>
                Tentar de novo
              </button>
            </p>
          )}
        </div>

        <Link to={next.to} className="visor home-next" aria-label={`${next.label}: ${next.detail ?? ""}`}>
          {first ? (
            <>
              <span className="home-next-intro">{phrases ? "Na próxima aula, frases como" : "Na próxima aula você aprende"}</span>
              <span className={phrases ? "home-next-word is-phrase" : "home-next-word"}>{first}</span>
              {rest.length > 0 && !phrases && <span className="home-next-more">e também {rest.join(", ")}</span>}
            </>
          ) : (
            <>
              <span className="home-next-intro">Próximo passo</span>
              <span className="home-next-word is-phrase">{next.detail ?? "Ver a trilha"}</span>
            </>
          )}
        </Link>
      </section>

      <div className="home-groups">
        <HomeGroup title="Praticar">
          <HomeRow
            to="/desafio"
            icon={<Zap />}
            title="Desafio do dia"
            text={
              !progress?.challenge_available
                ? "Abre depois da primeira aula"
                : progress.challenge_done_today
                  ? "Feito hoje. Pode treinar de novo."
                  : "Sinais que você já viu, +15 XP"
            }
            muted={!progress?.challenge_available}
          />
          <HomeRow
            to="/revisao"
            icon={<RotateCcw />}
            title="Revisar erros"
            text={
              progress?.review_signs
                ? `${progress.review_signs} ${progress.review_signs === 1 ? "sinal" : "sinais"} para treinar`
                : "Nenhum erro para revisar"
            }
            badge={progress?.review_signs || undefined}
            muted={!progress?.review_signs}
          />
        </HomeGroup>
        <HomeGroup title="Consultar">
          <HomeRow to="/dicionario" icon={<BookOpenText />} title="Dicionário" text={`${stats.signsLearned} de 210 sinais já vistos`} />
          <HomeRow to="/tradutor" icon={<MessageSquareText />} title="Texto em sinais" text="Digite uma frase e veja a sequência" />
        </HomeGroup>
        <HomeGroup title="Seu progresso">
          <HomeRow
            to="/trilha"
            icon={<Route />}
            title="Trilha"
            text={path ? `${stats.themesPassed} de ${stats.themesTotal} temas aprovados` : "Temas com aulas e prova"}
          />
          <HomeRow
            to="/conquistas"
            icon={<Trophy />}
            title="Conquistas"
            text={achievements ? `${achievements.unlocked_count} de ${achievements.total} na coleção` : "Medalhas e troféus"}
          />
        </HomeGroup>
      </div>

      <p className="disclaimer home-disclaimer">
        {path?.disclaimer ?? "Os sinais e frases não foram validados por falante de Libras. É uma sequência de sinais, não uma tradução."}
      </p>
    </main>
  );
}

function HomeGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="home-group" aria-label={title}>
      <h2>{title}</h2>
      <ul>{children}</ul>
    </section>
  );
}

interface RowProps {
  to: string;
  icon: ReactNode;
  title: string;
  text: string;
  badge?: number;
  muted?: boolean;
}

function HomeRow({ to, icon, title, text, badge, muted }: RowProps) {
  return (
    <li>
      <Link to={to} className={muted ? "home-row is-muted" : "home-row"}>
        <span className="home-row-icon" aria-hidden="true">
          {icon}
        </span>
        <span className="home-row-text">
          <strong>
            {title}
            {badge ? <span className="home-row-badge">{badge}</span> : null}
          </strong>
          <span>{text}</span>
        </span>
      </Link>
    </li>
  );
}
