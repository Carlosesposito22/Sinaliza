# Pipeline ponta a ponta e onde está o aprendizado de máquina

Este documento mostra **onde o Sinaliza usa aprendizado de máquina** e como os dados percorrem a solução, da ingestão do corpus até o painel. A análise e os experimentos estão nos [notebooks](../notebooks/) e no [relatório](../reports/relatorio-sinaliza-sbc.pdf); a API está em [`api.md`](api.md) e os comandos em [`como-rodar-e-testar.md`](como-rodar-e-testar.md).

Tipo de cada etapa: **ML nosso** (modelo treinado no nosso pipeline), **regra** (código determinístico nosso), **extração** (gera atributos, não decide), **externo** (componente de terceiros, sem decisão de ML nossa), **estatística** (contas sobre dados já gerados, sem modelo novo) e **infra** (dados e serviços).

## Visão geral

```
VLibrasBD (CSV, Mendeley)                          infra/externo
   │  download + conferência do SHA-256
   ▼
Postgres: corpus_bruto (127.349 pares)             infra            DAG vlibrasbd_ingestao · src/textgloss/ingest.py
   │  limpeza (vazias, duplicadas, glosa sem sinal)
   ▼
frases limpas                                      regra            DAG preparacao_t1 · src/textgloss/prepare.py
   │  spaCy: lema, classe gramatical, morfologia
   ▼
atributos por palavra                              extração         src/textgloss/features.py
   │  a palavra (ou o lema) aparece na glosa do intérprete?
   ▼
rótulo MANTER / DESCARTAR                          regra (gera o alvo do ML)     src/textgloss/align.py
   │  divisão 90% treino / 10% teste, por frase
   ▼
palavras_t1 (1,6 milhão de palavras)               infra
   │
   ▼  DAG treino_t1 (o MLflow registra parâmetros, métricas e artefatos de tudo)
Baseline (Regressão Logística)  →  Árvore, Random Forest, KNN  →  Optuna sobre o Random Forest  →  validação cruzada
   │                                                                                    ML nosso   src/textgloss/train.py, tune.py, validate.py
   ▼  teste final: 10% das frases, usado uma única vez
Model Registry do MLflow: sinaliza-t1              ML nosso (Random Forest otimizado)
   │  a API carrega em segundo plano; sem ele, usa a lista fixa
   ▼
totem simulado (embedded/) ─MQTT─► mosquitto ─► receptor ─► Postgres: mensagens_mqtt     infra (aquisição, sem ML)
   │  o receptor pede a inferência à API (X-Origem: totem)
   ▼
texto digitado ─► spaCy ─► CLASSIFICADOR T1 ─► decisão por palavra: MANTER ou DESCARTAR, com a probabilidade
                 extração   ML NOSSO            │
                                                ├─ DESCARTAR: a palavra não vira sinal
                                                └─ MANTER: tabela do vocabulário, lema ou aproximação por embedding     regra / externo
                                                       ▼
                                        sequência de sinais (glosas)  ─►  player do VLibras (avatar)     externo (só toca)
   │  cada frase atendida pela API
   ▼
Postgres: inferencias ─► DAG monitoramento ─► indicadores_horarios ─► Painel (Streamlit)
                         estatística, sem ML novo                       visualização, sem ML novo
```

O que o usuário vê (a sequência de sinais) **depende do ML em um ponto**: o classificador T1 decide, palavra por palavra, o que entra. Todo o resto é regra, extração, infraestrutura ou componente externo.

## Onde está o ML (e onde não está)

| Pergunta | Resposta |
| --- | --- |
| Qual é a tarefa de ML? | **T1**: classificação binária por palavra, "essa palavra vira sinal na glosa do intérprete?" (`MANTER`/`DESCARTAR`) |
| Quais atributos o modelo usa? | Lema (2.000 mais frequentes), classe gramatical e dependência (spaCy), morfologia (gênero, número, tempo, modo, pessoa...), classes vizinhas, posição e tamanho da frase, tipo de frase e se é stopword (lista completa em `src/textgloss/modeling.py`) |
| De onde vêm os rótulos? | Da glosa feita à mão por intérpretes no VLibrasBD, alinhada por lema. A **regra de alinhamento** só transforma essa anotação humana em exemplos; o que ela não consegue generalizar é o que o modelo aprende |
| Quais modelos foram treinados? | Regressão Logística (baseline), Árvore de Decisão, Random Forest e KNN; o Random Forest foi otimizado com Optuna e é o escolhido (`sinaliza-t1`) |
| Quão bom é? | **F1-macro 0,885** no teste final (10% das frases, usado uma única vez), contra **0,823** da lista fixa; validação cruzada 0,879 ± 0,001; perde de 2 a 4 pontos fora do domínio |
| Onde o modelo decide algo na saída final? | Na API (`POST /translate`): para cada palavra, a probabilidade de `MANTER` define se ela segue para o vocabulário. Ela aparece na resposta (`decision`, `probability`, `model_version`) e no painel |
| O que **não** é ML nosso? | O spaCy (extração de atributos), o simplemma e o embedding de caracteres (aproximação de palavras fora do vocabulário), a tabela do vocabulário e o player do VLibras (só toca as glosas) |
| O que o ML não resolve? | A **ordem** dos sinais (o T1 mantém a ordem do português), a validação por pessoas surdas e o texto com várias frases (a API trata tudo como uma frase) |
| Contra o que o modelo foi comparado? | A lista fixa de palavras funcionais (`FUNCTION_WORDS`): F1-macro 0,822 na validação e 0,823 no teste |
| Como o modelo falha? | Erra palavras que o spaCy classifica mal (ex.: "preciso" é descartado com probabilidade ~0,005) e palavras que os intérpretes usam de formas diferentes (ex.: "eu"). O painel mostra as decisões de baixa confiança |

## Mapa das etapas

Cada etapa roda no Airflow (DAG), em notebook ou na API; o comando equivalente fora do Airflow está na última coluna (na raiz do repositório, com o ambiente do `requirements.txt`). As etapas de treino registram tudo no MLflow, um experimento por etapa: `sinaliza-t1-01-baseline`, `sinaliza-t1-02-comparacao-de-modelos`, `sinaliza-t1-03-otimizacao-de-hiperparametros` e `sinaliza-t1-04-validacao-e-teste-final`.

| # | Etapa | Tipo | Entrada | Saída | Onde roda | Como reproduzir |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Ingestão | infra | CSV do VLibrasBD (31 MB, hash conferido) | tabela `corpus_bruto` | DAG `vlibrasbd_ingestao` | `python -m textgloss.ingest` |
| 2 | Análise exploratória | extração/estatística | `corpus_bruto` | decisões documentadas | notebook `01-eda-vlibrasbd` | `jupyter nbconvert --execute` |
| 3 | Limpeza e rotulagem | regra + extração | `corpus_bruto` | `palavras_t1`, `palavras.parquet`, `frases.parquet`, relatório, amostra de conferência | DAG `preparacao_t1`; notebook `02-preparacao` | `python -m textgloss.prepare --processos 4` |
| 4 | Conferência dos rótulos | estatística | amostra de 200 palavras conferida à mão | taxa de rótulo errado por classe, com intervalo | notebook `02-preparacao` (última seção) | `python -m textgloss.ruido` |
| 5 | Baseline | **ML nosso** | `palavras_t1` (treino) | Regressão Logística e lista fixa no MLflow | DAG `treino_t1` | `python -m textgloss.train baseline` |
| 6 | Comparação de modelos | **ML nosso** | idem | Árvore, Random Forest, KNN; matrizes de confusão, ROC, erros | DAG `treino_t1`; notebook `03` | `python -m textgloss.train modelos` e `comparar` |
| 7 | Otimização | **ML nosso** | idem | 25 tentativas do Optuna e o melhor Random Forest | DAG `treino_t1`; notebook `04` | `python -m textgloss.tune` |
| 8 | Validação | **ML nosso** | idem | validação cruzada agrupada por frase, curva de aprendizado, teste fora do domínio | DAG `treino_t1`; notebook `05` | `python -m textgloss.validate cv`, `curva`, `dominio` |
| 9 | Teste final e registro | **ML nosso** | `palavras_t1` (teste, uma única vez) | `sinaliza-t1` no Model Registry | DAG `treino_t1` | `python -m textgloss.validate teste --modelo random-forest-otimizado` |
| 10 | Inferência | **ML nosso** + extração | texto do usuário | probabilidade de `MANTER` por palavra | API (`src/textgloss/infer.py`) | `POST /translate` |
| 11 | Glosa final | regra / externo | palavras mantidas | sequência de sinais | API (`api/app/text_to_gloss.py`) | idem |
| 12 | Gravação | infra | resposta da API | linha em `inferencias` | API (`api/app/inference_log.py`) | idem |
| 13 | Dados novos (aquisição) | infra | frases públicas de `data/phrases.json` | mensagens MQTT dos totens → `mensagens_mqtt` → API; frases do simulador de uso direto na API | serviços `totem-*`, `mosquitto`, `receptor`; script | `docker compose up -d`; `python -m textgloss.simulador` |
| 14 | Consolidação | estatística | `inferencias` | `indicadores_horarios` | DAG `monitoramento` | `python -m textgloss.monitor` |
| 15 | Painel | visualização | Postgres, API, MLflow, Airflow, broker MQTT | indicadores, inferências, totens, trilha, modelo e serviços | serviço `dashboard` (`app/`) | `docker compose up -d --build dashboard` |

Tudo isso sobe com `docker compose up -d --build`; numa máquina sem dados, o Airflow roda sozinho as etapas 1 a 9. A demonstração automática de ponta a ponta é `python -m textgloss.demo`.

## Ingestão e preparação

**Ingestão (`src/textgloss/ingest.py`, infra).** Baixa o CSV do VLibrasBD (DOI 10.17632/ryj88ckjww.2) se ele não existir, **confere o SHA-256** publicado pelo Mendeley (falha se divergir), carrega a tabela `corpus_bruto(frase_id, texto, glosa, governo, ingles)` no Postgres (127.349 linhas) e registra a execução em `ingestoes`. O CSV fica em `data/raw/vlibrasbd/` e não é versionado.

**Preparação (`src/textgloss/prepare.py`, regra + extração).**

| Passo | Tipo | O que faz |
| --- | --- | --- |
| Limpeza | regra | remove frases vazias, duplicatas exatas e glosas sem sinal (127.349 → 127.320 pares) |
| Notação da glosa | regra | `gloss_keys()`: remove marcas, `NÃO_X` → {NÃO, X}, `1S_X_2S` → X, `X&Y` → X, compostos inteiros e por partes |
| Atributos | extração | spaCy `pt_core_news_md`: lema, classe gramatical (UPOS), dependência, morfologia, stopword, posição e tamanho da frase, classes vizinhas, tipo de frase |
| Rotulagem | regra | `align.label_token()`: `MANTER` se o lema, a forma escrita, a primeira parte de um lema composto ou o numeral em dígitos aparece na glosa |
| Divisão | regra | 10% das **frases** para teste (estratificado por domínio, semente fixa); palavras da mesma frase nunca se separam |

Saídas: tabela `palavras_t1` e `data/processed/vlibrasbd/palavras.parquet` (1.615.265 palavras, 52,5% `MANTER`), `frases.parquet`, `relatorio_preparacao.json` e a amostra de conferência. As justificativas de cada decisão (limpeza, codificação, ausentes, desbalanceamento, divisão) estão em [`notebooks/02-preparacao.ipynb`](../notebooks/02-preparacao.ipynb), e a análise exploratória em [`notebooks/01-eda-vlibrasbd.ipynb`](../notebooks/01-eda-vlibrasbd.ipynb).

**Cobertura do dicionário (`src/textgloss/coverage.py`, externo).** Consulta (sem baixar) quais dos 1.500 sinais mais frequentes do corpus existem no dicionário do VLibras: 95,3% (96,0% das ocorrências). O vocabulário do Sinaliza pode crescer bem além dos 210 sinais atuais.

## Orquestração no Airflow

Os quatro fluxos ficam em `dags/` e **só chamam os módulos do `textgloss` por linha de comando**: o que roda no Airflow é exatamente o que se reproduz à mão. O serviço `airflow` (imagem do `Dockerfile` da raiz, interface em http://localhost:8080, sem login, para uso local) monta os DAGs e o `textgloss` e usa um ambiente Python à parte para o ML, para as dependências não conflitarem com as do Airflow. Os arquivos gerados ficam no volume `dados`.

| DAG | O que faz | Tipo | Comando equivalente | Quando roda |
| --- | --- | --- | --- | --- |
| `vlibrasbd_ingestao` | baixa o CSV, confere o SHA-256, recria `corpus_bruto`; dispara `preparacao_t1` | infra | `python -m textgloss.ingest` | manual ou na primeira subida |
| `preparacao_t1` | limpa, extrai atributos, rotula, divide treino/teste por frase | preparação para o ML | `python -m textgloss.prepare --processos 4` | depois da ingestão (parâmetros `limite` e `processos`) |
| `treino_t1` | baseline → comparação → Optuna → validação cruzada → teste final e registro de `sinaliza-t1` | **ML nosso** | `train baseline`, `train modelos`, `train comparar`, `tune`, `validate cv`, `validate teste` | manual ou na primeira subida (parâmetros `trials`, `timeout_s`, `frases_cv`, `registrar_modelo`) |
| `monitoramento` | consolida as inferências novas em `indicadores_horarios` e apaga o texto vencido | estatística | `python -m textgloss.monitor` | a cada hora |

**Primeira subida numa máquina sem dados:** `airflow/bootstrap.sh` dispara `vlibrasbd_ingestao` conforme o perfil (`SINALIZA_PERFIL`: `demo` ou `completo`), espera a `preparacao_t1` terminar e dispara o `treino_t1`. Só age se o banco não tem `corpus_bruto`.

- **O teste final roda uma única vez por MLflow.** A tarefa usa `--se-pendente`: se a run `teste-final` já existe, não treina nem registra nada e termina com sucesso.
- `SINALIZA_MLFLOW_PREFIXO` troca o prefixo dos quatro experimentos, para testar os DAGs sem misturar com os experimentos oficiais.
- A tabela `inferencias` é o contrato entre a API e o monitoramento: uma linha por frase recebida, com `processada = false`; só o DAG `monitoramento` a marca como processada.

## Do modelo à resposta: API e dados novos

Esta é a parte do fluxo em que o ML **decide algo na saída final**.

| Etapa | O que faz | Tipo | Onde |
| --- | --- | --- | --- |
| Totens (embarcado simulado) | publicam frases públicas de atendimento no broker MQTT (`sinaliza/totens/<id>/frases`, QoS 1) e o estado online/offline | infra, sem ML | `embedded/totem.py`, serviços `totem-ubs` e `totem-inss` |
| Broker e receptor | o Mosquitto entrega as mensagens; o receptor grava cada uma em `mensagens_mqtt` e pede a inferência à API com `X-Origem: totem` | infra, sem ML | `mosquitto/`, `receptor/receptor.py` |
| Simulador de uso | envia frases direto à API com `X-Origem: simulador`, para gerar volume | infra, sem ML | `src/textgloss/simulador.py` |
| spaCy | extrai os atributos de cada palavra (os mesmos do treino) | externo | `src/textgloss/features.py`, chamado por `infer.py` |
| **Classificador T1** | probabilidade de MANTER por palavra; `>= 0,5` mantém | **ML nosso** (`sinaliza-t1`, Random Forest otimizado) | `src/textgloss/infer.py`, carregado do MLflow por `api/app/model_provider.py` |
| Tabela, lema, aproximação | transforma a palavra mantida em glosa do vocabulário | regra / externo (simplemma, embedding) | `api/app/text_to_gloss.py` |
| Gravação | uma linha em `inferencias` por frase | infra | `api/app/inference_log.py` |
| Consolidação | indicadores por hora e versão em `indicadores_horarios` | estatística | DAG `monitoramento` (`src/textgloss/monitor.py`) |
| Painel | indicadores, inferências, totens, trilha, versão e métricas do modelo e estado dos serviços | visualização, sem ML novo | `app/` (Streamlit) |

As frases novas que chegam pelos totens e pelo simulador **não têm glosa de intérprete** e, portanto, não têm rótulo: alimentam a inferência e o monitoramento, não o retreino.

**Limites:** o modelo foi treinado em frases isoladas e a API o aplica ao texto inteiro como uma única frase; o modelo erra (ex.: "preciso" é descartado); a carga do `sinaliza-t1` exige ~2,8 GB de memória no pico (ver [`como-rodar-e-testar.md`](como-rodar-e-testar.md)).

## Créditos

VLibrasBD / `pt-br2libras-gloss` (Lima et al., 2025, *Data in Brief*), CC BY-SA 4.0. Ver [`creditos-e-licencas.md`](creditos-e-licencas.md).
