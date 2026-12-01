import { FormEvent, useEffect, useState } from "react";
import { Languages } from "lucide-react";
import {
  fetchCategories,
  fetchPrivacy,
  fetchVocabulary,
  privacyNotice,
  translate,
  type Category,
  type PrivacyInfo,
  type TranslateResponse,
  type WordMatch,
} from "../api";
import { useAvatarGlosses } from "../app/AvatarContext";

const percent = (value: number) => `${Math.round(value * 100)}%`;

// O que o classificador T1 (ML nosso) decidiu para a palavra: manter ou descartar, com a probabilidade de manter.
function decisionText(match: WordMatch): string {
  const verb = match.decision === "MANTER" ? "manteve" : "descartou";
  return `o modelo ${verb} a palavra (probabilidade de manter: ${percent(match.probability)})`;
}

// Sem modelo (lista fixa, regra), a decisão não é de ML e não vale mostrar probabilidade.
function usesModel(result: TranslateResponse): boolean {
  return !result.model_version.startsWith("lista-fixa");
}

function MatchWord({ match, model }: { match: WordMatch; model: boolean }) {
  const decision = model ? decisionText(match) : null;
  if (match.kind === "function") {
    return (
      <span className="word function" title={decision ?? "palavra funcional, sem sinal próprio"}>
        {match.word}
      </span>
    );
  }
  if (match.kind === "ignored") {
    const reason = match.decision === "DESCARTAR" ? "descartada" : "sem sinal no vocabulário";
    return (
      <span className="word ignored" title={decision ? `${reason}; ${decision}` : reason}>
        {match.word}
      </span>
    );
  }
  const overruled = model && match.decision === "DESCARTAR";
  const title = [
    match.kind === "approx" ? `aproximada por similaridade (${percent(match.score)}): confira se o sinal serve` : null,
    decision,
    overruled ? "o sinal entrou mesmo assim porque a palavra está no vocabulário curado" : null,
  ]
    .filter(Boolean)
    .join("; ") || undefined;
  return (
    <span className={`word ${match.kind}`} title={title}>
      <span className="source">{match.word}</span>
      <span className="gloss">
        {match.kind === "approx" ? "~ " : ""}
        {match.gloss}
      </span>
    </span>
  );
}

export function TranslatorPage() {
  const [text, setText] = useState("O filho está com dor de cabeça.");
  const [result, setResult] = useState<TranslateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryId, setCategoryId] = useState<string | null>(null);
  const [signCount, setSignCount] = useState<number | null>(null);
  const [privacy, setPrivacy] = useState<PrivacyInfo | null>(null);

  useEffect(() => {
    fetchCategories()
      .then(setCategories)
      .catch(() => setCategories([]));
    fetchVocabulary()
      .then((signs) => setSignCount(signs.length))
      .catch(() => setSignCount(null));
    fetchPrivacy()
      .then(setPrivacy)
      .catch(() => setPrivacy(null));
  }, []);

  const run = async (value: string) => {
    setLoading(true);
    setError(null);
    try {
      setResult(await translate(value));
    } catch (e) {
      setResult(null);
      setError(e instanceof Error ? e.message : "Erro desconhecido");
    } finally {
      setLoading(false);
    }
  };

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    void run(text);
  };

  const pickPhrase = (phrase: string) => {
    setText(phrase);
    void run(phrase);
  };

  useAvatarGlosses(result?.glosses ?? []);

  const category = categories.find((c) => c.id === categoryId);
  const hasApprox = result?.matches.some((m) => m.kind === "approx") ?? false;
  const hasIgnored = result?.matches.some((m) => m.kind === "ignored") ?? false;

  return (
    <main className="app">
      <h1 className="page-title">Texto em sinais</h1>

      <p className="subtitle">
        Digite um texto e veja a sequência de sinais, na ordem do texto. O vocabulário tem{" "}
        {signCount ?? "poucos"} sinais e isto não é uma tradução para Libras.
      </p>

      <form onSubmit={onSubmit}>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={500}
          rows={3}
          aria-label="Texto em português"
        />
        <div className="form-foot">
          <span className="counter">{text.length}/500</span>
          <button type="submit" className="btn btn-primary" disabled={loading || !text.trim()}>
            <Languages size={18} aria-hidden="true" />
            {loading ? "Gerando…" : "Mostrar sinais"}
          </button>
        </div>
        <p className="note privacy">{privacyNotice(privacy)}</p>
      </form>

      {categories.length > 0 && (
        <section className="categories" aria-label="Frases de exemplo por categoria">
          <p className="label">Frases de exemplo</p>
          <div className="chips">
            {categories.map((c) => (
              <button
                key={c.id}
                type="button"
                className="chip"
                aria-pressed={c.id === categoryId}
                onClick={() => setCategoryId(c.id === categoryId ? null : c.id)}
              >
                {c.label}
              </button>
            ))}
          </div>
          {category && (
            <ul className="phrases">
              {category.phrases.map((p) => (
                <li key={p.text}>
                  <button type="button" className="phrase" onClick={() => pickPhrase(p.text)}>
                    {p.text}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {error && <p className="error">{error}</p>}

      {result && (
        <section className="result" aria-label="Palavras e sinais">
          <p className="words">
            {result.matches.map((m, i) => (
              <MatchWord key={`${m.word}-${i}`} match={m} model={usesModel(result)} />
            ))}
          </p>
          <ol className="glosses" aria-label="Sequência de sinais">
            {result.glosses.map((g, i) => (
              <li key={`${g}-${i}`}>{g}</li>
            ))}
          </ol>
          {hasApprox && (
            <p className="note">
              Palavras com “~” foram aproximadas por similaridade com um sinal do vocabulário. É uma proposta: confira
              se o sinal serve.
            </p>
          )}
          {hasIgnored && <p className="note">Palavras riscadas não têm sinal no vocabulário e foram ignoradas.</p>}
          <ModelDecisions result={result} />
        </section>
      )}

      {result && (
        <p className="note">
          Movimento: sinais do dicionário do VLibras, tocados na ordem das glosas. Não é tradução para
          Libras.
        </p>
      )}
    </main>
  );
}
// Onde entra o ML: o classificador T1, treinado por nós no VLibrasBD, decide se cada palavra vira sinal.
function ModelDecisions({ result }: { result: TranslateResponse }) {
  const model = usesModel(result);
  return (
    <details className="model-decisions">
      <summary>
        {model ? (
          <>
            Palavras escolhidas pelo modelo de ML <strong>{result.model_version}</strong> em {result.latency_ms} ms
          </>
        ) : (
          <>Modelo de ML indisponível: palavras escolhidas pela lista fixa (regra, sem ML) em {result.latency_ms} ms</>
        )}
      </summary>
      <table>
        <thead>
          <tr>
            <th scope="col">Palavra</th>
            <th scope="col">Decisão</th>
            {model && <th scope="col">Prob. de manter</th>}
            <th scope="col">Sinal</th>
          </tr>
        </thead>
        <tbody>
          {result.matches.map((m, i) => (
            <tr key={`${m.word}-${i}`}>
              <td>{m.word}</td>
              <td className={m.decision === "MANTER" ? "keep" : "drop"}>
                {m.decision === "MANTER" ? "manter" : m.gloss ? "descartar (o vocabulário venceu)" : "descartar"}
              </td>
              {model && <td className="num">{percent(m.probability)}</td>}
              <td>{m.gloss ? `${m.kind === "approx" ? "~ " : ""}${m.gloss}` : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="note">
        O modelo decide se a palavra entra na sequência. Qual sinal ela vira vem do vocabulário curado (regra), e
        palavras sem sinal são ignoradas mesmo quando o modelo as mantém. Quando o modelo descarta uma palavra que tem
        sinal no vocabulário curado, o vocabulário vence e a linha mostra isso.
      </p>
    </details>
  );
}
