# API (`api/`)

FastAPI com pydantic v2, Python 3.12. Documentação interativa em http://localhost:8000/docs e contrato com o front em [`contrato-api-web.md`](contrato-api-web.md) (esquema em [`openapi.json`](openapi.json)).

**Onde está o ML na API:** o classificador T1, treinado por nós e registrado no MLflow como `sinaliza-t1`, decide para cada palavra do texto se ela vira sinal (MANTER) ou não (DESCARTAR). Sem o modelo, a API usa a lista fixa de palavras funcionais `FUNCTION_WORDS` (`model_version: "lista-fixa"`). O restante (tabela do vocabulário, lema, aproximação por embedding, gerador de pose) é regra ou componente externo. Código do modelo: `src/textgloss/infer.py`.

## Arquivos (`api/app/`)

| Arquivo | Papel |
| --- | --- |
| `main.py` | Aplicação, CORS e endpoints; monta o vocabulário, o `TextToGloss`, o gerador, o provedor do modelo e o registro de inferências |
| `model_provider.py` | **ML:** carrega o `sinaliza-t1` do MLflow em segundo plano e tenta de novo até conseguir; enquanto não há modelo, a API usa a lista fixa |
| `inference_log.py` | Grava cada frase atendida em `inferencias` (Postgres) em segundo plano, sem afetar a resposta |
| `vocabulary.py` | Lê `data/vocabulary.json`; `lookup()` casa primeiro com acento |
| `embeddings.py` | Embeddings para aproximar palavras fora do vocabulário (`CharNgramEmbedder`, `SentenceTransformerEmbedder`) |
| `text_to_gloss.py` | `TextToGloss`: palavra → glosa por tabela, lematizador (simplemma) e, na falta, por embedding; formas de várias palavras |
| `phrases.py` | Gera as frases de exemplo por categoria (`python -m app.phrases [--check]`) |
| `generator.py`, `motion_generator.py`, `pose_format.py` | Sequência de pose devolvida junto com as glosas (ver "Geradores de pose") |
| `schemas.py` | Modelos de requisição e resposta |
| `learn/` | **Regra, não ML.** Trilha de aprendizado (`/learn/*`): conteúdo de `data/trilha.json`, correção, conquistas, progresso e gamificação; progresso no Postgres (tabela `progresso_trilha`, com `SINALIZA_LEARN_DATABASE_URL`; sem ela, em memória) |
| `export_openapi.py` | Grava `docs/openapi.json` (`python -m app.export_openapi`) |

Testes em `api/tests/` (inclusive `api/tests/learn/`); usam um classificador falso e não precisam do MLflow nem do spaCy. Requisitos: `requirements.txt` (base), `requirements-ml.txt` (modelo T1 e gravação; é o que o Docker instala) e, opcional, `requirements-semantic.txt` (`sentence-transformers`).

## Vocabulário

`data/vocabulary.json` (gerado por `data/build_vocabulary.py`): **210 sinais curados** do V-LIBRASIL, nos contextos escola, saúde, serviços, trabalho, família e geral (um sinal pode estar em mais de um). Cada sinal tem `gloss`, `video_class`, `pt` (formas em português), `contexts` e, às vezes, `note`.

## Fluxo do `POST /translate`

```
texto ──► classificador T1 (ML) ──► decisões por palavra ──► TextToGloss.resolve ──► matches ──► glosas ──► gerador ──► pose
                 │
                 └─ sem modelo (carregando, MLflow fora do ar, falha): lista fixa FUNCTION_WORDS, model_version "lista-fixa"
```

1. **Classificador T1 (ML nosso).** `infer.T1Classifier.decide` roda o spaCy no texto (os mesmos atributos do treino) e devolve, para cada palavra, a probabilidade de MANTER (`>= 0,5` é MANTER). As decisões são alinhadas às palavras pela posição em caracteres.
   - **DESCARTAR** → `kind: "function"`, sem sinal, **a não ser que a palavra esteja no vocabulário curado**: aí ela vira `exact` com `decision: DESCARTAR` (o vocabulário vence; o front mostra "descartar (o vocabulário venceu)"). Com `SINALIZA_MODEL_DISCARDS_KNOWN=true`, o modelo pode descartar qualquer palavra.
   - **MANTER** → segue para tabela ou lema (`exact`), aproximação (`approx`) ou `ignored`.
   - **Formas de várias palavras** da tabela ("dor de cabeça") vencem o modelo (regra): a `probability` delas é a média das palavras.
   - Palavra que o spaCy não cobriu usa a lista fixa só para ela.
2. `resolve` tokeniza o texto e, em cada posição, tenta primeiro formas de várias palavras (até 3, ex.: "dor de cabeça", "por favor") e depois a palavra sozinha:
   - **`exact`**: a forma (com acento, sem diferença de caixa) é de um sinal, ou o **lema** dela é (`aconteceram` → `acontecer`). Sem acento só vale se uma única glosa casar ("avó" e "avô" não se misturam);
   - **`function`**: palavra sem sinal próprio (artigo, preposição, "ser/estar" etc.). Não é falha;
   - **`approx`**: fora da tabela, mas o embedding a aproxima de uma forma conhecida com similaridade acima do limiar. **É proposta, não equivalência**, e nunca é silenciosa: o front marca com "~";
   - **`ignored`**: sem correspondência. A interface avisa.
3. As glosas saem **na ordem do texto**.
4. Sem palavras → 422 `"o texto não contém palavras"`; nenhuma palavra com sinal → 422 `"nenhuma palavra do texto tem sinal no vocabulário (210 sinais)"`.

Isto **não é tradução para Libras**: é a sequência de sinais isolados na ordem do texto, sem gramática da Libras nem expressão facial.

## Endpoints

### `GET /health`

`{"status": "ok", "contract_version": "2", "mock": false, "model": "sinaliza-t1/1"}`. O campo `model` diz quem decide as palavras: `"sinaliza-t1/<versão>"`, `"lista-fixa (carregando o modelo)"`, `"lista-fixa (modelo indisponível)"` ou `"lista-fixa"` (modelo desligado).

### `GET /ready`

200 quando a primeira tentativa de carregar o modelo terminou (com ou sem sucesso) ou o modelo está desligado; 503 antes disso. É o healthcheck do compose.

### `GET /privacy`

`{"stores_text": false, "retention_days": 30, "purpose": "..."}`: diz ao front se a API guarda o texto digitado (`SINALIZA_LOG_TEXT`), por quantos dias (`SINALIZA_RETENCAO_DIAS`; quem apaga é o DAG `monitoramento`) e para quê. O front mostra o aviso de privacidade conforme essa resposta.

### `POST /translate`

Requisição: `{"text": "..."}` (até 500 caracteres, não vazio).

```json
{
  "text": "O filho está com dor de cabeça.",
  "glosses": ["FILHO", "DOR DE CABEÇA"],
  "matches": [
    {"word": "O", "gloss": null, "kind": "function", "score": 0.0, "decision": "DESCARTAR", "probability": 0.0},
    {"word": "filho", "gloss": "FILHO", "kind": "exact", "score": 1.0, "decision": "MANTER", "probability": 0.92},
    {"word": "está", "gloss": null, "kind": "function", "score": 0.0, "decision": "DESCARTAR", "probability": 0.0},
    {"word": "com", "gloss": null, "kind": "function", "score": 0.0, "decision": "DESCARTAR", "probability": 0.01},
    {"word": "dor de cabeça", "gloss": "DOR DE CABEÇA", "kind": "exact", "score": 1.0, "decision": "MANTER", "probability": 0.6}
  ],
  "pose": {"fps": 15, "layout": {"pose": [0, 33], "left_hand": [33, 54], "right_hand": [54, 75]}, "frames": []},
  "model_version": "sinaliza-t1/1",
  "latency_ms": 180
}
```

(`frames` abreviado; probabilidades ilustrativas.) `decision` é o que o **modelo** decidiu e `probability` é a probabilidade de MANTER; `kind` é o que aconteceu no vocabulário. Uma palavra pode ser MANTER e ainda assim `ignored`, por não ter sinal. Sem modelo, `probability` é só 0 ou 1 (regra da lista, não ML).

**Gravação:** depois de responder, a API grava a frase em `inferencias` (se `SINALIZA_LOG_DATABASE_URL` estiver definida): contagens, probabilidade média, decisões, latência, versão do modelo e origem (cabeçalho opcional `X-Origem`). Texto e palavras só são gravados para as origens com frases públicas (`simulador`, `totem`) ou com `SINALIZA_LOG_TEXT=true`.

### `GET /vocabulary` e `GET /categories`

`/vocabulary` devolve os sinais (`gloss`, `forms`, `contexts`, `note`); `/categories` devolve as frases de exemplo por contexto, lidas de `data/phrases.json`.

### `/learn/*`

Endpoints da trilha de aprendizado (regra, não ML), descritos na seção 3 de [`contrato-api-web.md`](contrato-api-web.md). Usam o cabeçalho `X-Learner-Id` (perfil anônimo).

CORS liberado só para `http://localhost:5173` e `http://127.0.0.1:5173`; no Docker, o nginx do front repassa `/api/` para a API.

## Aproximação de palavras fora do vocabulário

Escolha por `SINALIZA_EMBEDDER`:

| Embedder | Captura | Não captura | Custo |
| --- | --- | --- | --- |
| `char-ngram` (padrão) | **forma**: erros de digitação ("escolla" → ESCOLA) | sentido | só NumPy |
| `sentence-transformers` | **sentido** (sinônimos) | também erra por proximidade semântica | PyTorch e um modelo baixado na primeira vez |

O limiar (`SINALIZA_APPROX_THRESHOLD`) do `char-ngram` é **0,7**, calibrado no vocabulário de 210 sinais: pega "escolla" (0,78) e não pega "banco" (0,64, → BRANCO). Ele sobe com o tamanho do vocabulário e precisa ser recalibrado se o vocabulário mudar.

## Frases de exemplo por categoria

Geradas por modelos de frase com lacunas, escritos à mão em português (categoria = contexto do vocabulário). Uma frase só entra se toda palavra com sinal casar por tabela ou lema, se tiver pelo menos dois sinais e pelo menos um sinal do contexto. `python -m app.phrases` grava `data/phrases.json` (57 frases) e `--check` confere se ele está atualizado.

## Geradores de pose

A resposta traz `generator`: `"playback"` ou `"stub"`. O avatar do VLibras toca as glosas e não usa a pose; ela vem do experimento anterior do projeto (gerador de movimento em `model/`).

- **`MotionPlayback`**: quando `SINALIZA_MOTIONS` aponta para um `motions.npz` (montado por `python -m sinaliza_model.motions`), cada glosa vira a gravação real de um sinalizante do V-LIBRASIL, com transições interpoladas entre sinais. O `.npz` é derivado do V-LIBRASIL, cuja licença não permite redistribuição, e por isso fica fora do repositório. No Docker, aponte `SINALIZA_MOTIONS_DIR` para a pasta dele.
- **`StubGenerator`** (padrão): um aceno de teste, que não representa Libras.

Arquivo de movimentos ausente ou inválido não derruba a API: ela usa o stub e avisa no log.

## Variáveis

| Variável | Para quê |
| --- | --- |
| `MLFLOW_TRACKING_URI` | De onde carregar o `sinaliza-t1` |
| `SINALIZA_USE_MODEL` | `false` desliga o modelo (só lista fixa) |
| `SINALIZA_MODEL_VERSION` | Fixa a versão do modelo (padrão: a mais alta) |
| `SINALIZA_MODEL_DISCARDS_KNOWN` | `true` deixa o modelo descartar palavras do vocabulário curado (padrão `false`) |
| `SINALIZA_MODEL_CACHE` | Pasta de cache do modelo baixado (volume `modelcache` no Docker) |
| `SINALIZA_LOG_DATABASE_URL`, `SINALIZA_LOG_TEXT`, `SINALIZA_RETENCAO_DIAS` | Gravação das inferências e privacidade |
| `SINALIZA_LEARN_DATABASE_URL` | Banco do progresso da trilha |
| `SINALIZA_EMBEDDER`, `SINALIZA_APPROX_THRESHOLD` | Aproximação de palavras fora do vocabulário |
| `SINALIZA_VOCABULARY`, `SINALIZA_PHRASES`, `SINALIZA_MOTIONS` | Caminhos dos arquivos de dados |

Para ampliar o vocabulário: acrescente formas em `data/build_vocabulary.py` (tabela `CURATED`), rode `python build_vocabulary.py <annotations.csv>` e depois `python -m app.phrases`.
