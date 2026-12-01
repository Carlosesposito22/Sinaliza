# Checklist dos requisitos de ML (entregáveis CC)

Estes 10 entregáveis são os que **dão a nota** do projeto na parte de Machine Learning. O texto de cada um é o da disciplina, copiado sem alteração. Abaixo de cada um, os subitens são a nossa decomposição (proposta) e o mapeamento para as fases de [`22-plano-ml-texto-glosa.md`](22-plano-ml-texto-glosa.md).

**Como usar:** marque `[x]` só quando o item estiver feito **e verificável** (código no repositório, execução registrada, artefato existente). Ao marcar, anote a data e a evidência (arquivo, run do MLflow, commit). Mantenha o quadro-resumo em dia e reflita mudanças em [`15-estado-atual-e-proximos-passos.md`](15-estado-atual-e-proximos-passos.md).

> **Atenção (2026-11-14):** a cadeira de **Aprendizado de Máquina** mandou a própria especificação ([`31-requisitos-cadeira-am.md`](31-requisitos-cadeira-am.md)). Ela repete estes requisitos e acrescenta o **relatório no template SBC** (20% da nota), LOO, mínimo de 5 visualizações e regras do README. Também cobra **embarcado simulado + MQTT** como critério de avaliação; por isso eles foram incluídos (seção abaixo). O que falta está em [`33-cruzamento-requisitos-am.md`](33-cruzamento-requisitos-am.md).

## Sistema embarcado e MQTT: incluídos em 2026-11-14

**Histórico:** em 2026-10-28 (reconfirmado em 2026-11-02) o grupo deixou o embarcado e o MQTT fora do escopo. Em 2026-11-14 a especificação da cadeira de Aprendizado de Máquina ([`31`](31-requisitos-cadeira-am.md)) passou a cobrá-los como critério de avaliação e o grupo decidiu implementá-los com um **embarcado simulado**, que a especificação aceita.

**Como ficou:** dois **totens de atendimento simulados** (`embedded/totem.py`, serviços `totem-ubs` e `totem-inss`) publicam frases públicas de atendimento no broker **Mosquitto** (`sinaliza/totens/<id>/frases`, QoS 1, e o estado `online`/`offline` com testamento em `sinaliza/totens/<id>/status`). O **receptor** (`receptor/receptor.py`) assina os tópicos, grava cada mensagem no Postgres (`mensagens_mqtt`, `totens`) e pede a inferência ao modelo pela API (`X-Origem: totem`), que grava em `inferencias`. O painel tem a aba **Totens (MQTT)** e a demonstração automática ganhou a etapa "Totem via MQTT". O simulador de uso continua, para gerar volume.

Os trechos que antes estavam riscados nos entregáveis abaixo voltaram a valer.

## Orientação do orientador (reunião mais recente, anotada em 2026-11-02)

O orientador viu o relatório sobre português sinalizado e a melhor forma de converter português em Libras, **gostou muito** e **concordou em seguir a base de estudos do VLibras/VLibrasBD**. Deixou claro que:

1. devemos seguir os 10 requisitos acima;
2. o projeto tem que **mostrar com clareza onde aplicamos machine learning** e **documentar bem** como funciona a pipeline de ponta a ponta.

Isso vira um requisito transversal, o **R0**, que vale para todos os outros:

- [x] **R0.1** (2026-11-08) Documento de arquitetura ponta a ponta: `24-pipeline-de-dados-ponta-a-ponta.md` reescrito com o diagrama do fluxo completo (dados → Airflow → MLflow → API → monitoramento → painel) e o tipo de cada etapa (ML nosso, regra, extração, externo, estatística, infra).
- [x] **R0.2** (2026-11-08) Seção "Onde está o ML (e onde não está)" em `24`: tarefa T1, atributos, rótulos, modelos, resultado, onde o modelo decide na saída final e como falha.
- [x] **R0.3** (2026-11-08) "Mapa das etapas" em `24`: 15 etapas com entrada, saída, onde roda (DAG, notebook, API) e o comando para reproduzir.
- [x] **R0.4** (2026-11-08) `README.md` da raiz reescrito (arquitetura atual) e aponta para `24`, `30`, este checklist, `14` e `15`; `references/README.md` lista o `30`.
- [x] **R0.5** (2026-11-08) Notebooks 01 a 05 (557 a 910 palavras de texto cada, metade das células é texto) e os 4 DAGs (cada um com `doc_md`) explicam o que e por quê.
- [x] **R0.6** (2026-11-08) A apresentação (14 slides) e o roteiro `30` percorrem o mesmo fluxo do `24`: dados, Airflow, MLflow, modelo, API, dados novos, monitoramento e painel.

> Em 2026-11-02 o Carlos relatou que o orientador concordou que a glosa é a forma mais adequada. A formulação exata do modelo (classificação por palavra, T1) é escolha nossa dentro desse caminho e deve ser justificada no baseline (entregável 3).

## Quadro-resumo (atualizado em 2026-11-30)

| # | Entregável | Fase do plano | Situação |
| --- | --- | --- | --- |
| 1 | Infraestrutura inicial + bootstrap dataset + persistência | 0, 1 | **Feito** (2026-11-05: corpus no Postgres, simulador de uso e persistência das frases) |
| 2 | Pipeline de dados no Airflow + notebook de EDA e preparação | 1, 2, 7 | **Feito** (2026-11-14: conferência dos 200 rótulos feita pela equipe, ruído geral 8,1%) |
| 3 | Modelo baseline + MLflow | 3 | **Feito** (2026-11-02): F1-macro 0,876 contra 0,822 da lista fixa |
| 4 | Três modelos comparados + gráficos + análise crítica | 4 | **Feito** (2026-11-02): Regressão Logística 0,876 > Árvore 0,870 > Random Forest 0,852 > KNN 0,846 |
| 5 | Otimização de hiperparâmetros (Optuna) | 5 | **Feito** (2026-11-02): Random Forest 0,852 → 0,884 |
| 6 | Validação cruzada e generalização | 6 | **Feito** (2026-11-02): teste final do Random Forest otimizado F1-macro 0,885, contra 0,823 da lista fixa |
| 7 | Integração do modelo ao pipeline | 8 | **Feito** (2026-11-08: modelo na API, simulador, gravação, monitoramento e demonstração automática 7/7) |
| 8 | Conteinerização com Docker Compose | 9 | **Feito** (2026-11-30: pilha final com web integrado à API, 10 serviços, um comando, demonstração 8/8; antes, 2026-11-08: pilha completa testada numa cópia limpa (perfil `demo`, demonstração automática 7/7); perfil `completo` inteiro executado em 2026-11-15: 1 h 28 min, F1-macro 0,885 no teste) |
| 9 | Dashboard integrado | 10 | **Feito** (2026-11-07: painel Streamlit, verificado com dados reais; usa o `monitoramento` para os indicadores. Hoje 6 abas, com Totens (MQTT) desde 2026-11-14 e Trilha (web) desde 2026-11-30; 31 testes) |
| 10 | Apresentação da solução completa | 11 | **Feito** (2026-11-30: deck refeito com o MQTT, os números da conferência e a trilha do web; roteiro `30`; falta só ensaiar com o grupo) |

---

## 1. Infraestrutura inicial e bootstrap dataset

> Implementação da infraestrutura inicial da solução. A equipe deverá disponibilizar um conjunto de dados inicial (bootstrap dataset) que permita o desenvolvimento e validação da solução desde as primeiras etapas do projeto, além de implementar a infraestrutura de aquisição de dados utilizando um sistema embarcado físico ou simulado. A solução deverá demonstrar a publicação dos dados por meio de MQTT (ou tecnologia equivalente), bem como sua recepção e persistência em um mecanismo de armazenamento adequado.

- [x] Abordagem por glosa validada com o orientador (reunião, relatada em 2026-11-02)
- [x] Baixar o VLibrasBD (bootstrap dataset) e registrar hash/licença (2026-11-02; SHA-256 conferido; créditos em `docs/creditos-e-licencas.md`)
- [x] Banco (Postgres) e tabela do corpus criados (serviço `postgres` no compose; `corpus_bruto`, 127.349 linhas)
- [x] Script de ingestão do corpus no banco (`src/textgloss/ingest.py`)
- [x] Simulador de uso que envia frases novas à API (2026-11-05; `src/textgloss/simulador.py`; hoje gera volume, a aquisição é pelos totens)
- [x] Sistema embarcado simulado (2026-11-14): dois totens de atendimento (`embedded/totem.py`, serviços `totem-ubs` e `totem-inss`), 6 testes
- [x] Publicação via MQTT (2026-11-14): broker Mosquitto no compose, tópicos `sinaliza/totens/<id>/frases` (QoS 1) e `.../status` (retido, com testamento)
- [x] Recepção e persistência (2026-11-14): `receptor/receptor.py` grava em `mensagens_mqtt` e `totens` antes de chamar a API, sem duplicatas, com novas tentativas; 10 testes. Verificado em 2026-11-14 com a pilha real (`docker compose up -d --build`, 10 serviços, ~2,7 GB): os dois totens conectaram, o receptor gravou e o `sinaliza-t1/1` inferiu cada frase (ponta a ponta de 0,2 a 0,7 s); 3 mensagens publicadas com o receptor parado chegaram quando ele voltou (sessão persistente); um totem morto com `docker kill` apareceu `offline` em ~1 s (testamento); `python -m textgloss.demo` passou 8 de 8.
- [x] Persistência das frases recebidas no banco (2026-11-05; `api/app/inference_log.py`, tabela `inferencias`; texto só do simulador ou com opt-in, retenção pelo DAG `monitoramento`)

## 2. Pipeline de dados (Airflow) e EDA

> Implementação do pipeline de dados. A equipe deverá desenvolver um fluxo automatizado utilizando Apache Airflow para orquestrar as etapas de ingestão, preparação e disponibilização dos dados para treinamento do modelo. A entrega deverá incluir um notebook contendo a análise exploratória (EDA) do bootstrap dataset, as etapas de preparação dos dados (limpeza, normalização, encoding, tratamento de valores ausentes etc.) e a justificativa das principais decisões adotadas.

- [x] DAG de ingestão (`vlibrasbd_ingestao`, 2026-11-05; `dags/vlibrasbd_ingestao.py`; rodou no Airflow: baixou, conferiu o hash e carregou 127.349 linhas, e disparou a preparação)
- [x] DAG de preparação (`preparacao_t1`, 2026-11-05; `dags/preparacao_t1.py`; rodou no Airflow com `limite` 3.000 e gerou os conjuntos e `palavras_t1`; a execução completa não foi refeita, pois os dados reais de 2026-11-02 já existem)
- [x] DAG de treino (`treino_t1`, 2026-11-05; baseline → comparação → Optuna → validação cruzada → teste final com `--se-pendente`; rodou até a validação cruzada numa amostra pequena e num experimento descartável; o teste final foi pulado de propósito)
- [x] Notebook 01: EDA do VLibrasBD (`notebooks/01-eda-vlibrasbd.ipynb`, executado)
- [x] EDA reforçada para a cadeira de AM (2026-11-14): estatísticas descritivas (seção 1.1) e 9 figuras numeradas com interpretação; figuras salvas em `reports/figuras/`
- [x] Notebook 02: preparação (limpeza, normalização, encoding, ausentes) com justificativas (`notebooks/02-preparacao.ipynb`, executado)
- [x] Rotulagem T1 por alinhamento de lemas (`src/textgloss/align.py`)
- [x] Conferência manual de 200 rótulos e taxa de ruído. **Feito pela equipe em 2026-11-14**: `data/conferencia/amostra_conferencia_200_revisada.csv`, com o motivo de cada correção. Ruído: rótulo `MANTER` 1% (IC 95% 0,2–5,4%), rótulo `DESCARTAR` 16% (10,1–24,4%), taxa geral ponderada **8,1%** (4,6–11,7%). Análise na seção 8 do notebook 02.
- [x] Divisão treino/teste agrupada por frase (90/10, por domínio, semente fixa)
- [x] Dados preparados disponibilizados para o treino (`palavras.parquet` e tabela `palavras_t1`)

## 3. Modelo baseline

> Treinamento de um modelo baseline adequado ao problema definido (ex.: KNN, Regressão Linear, Regressão Logística ou Árvore de Decisão). A equipe deverá justificar a escolha do modelo, apresentar as métricas obtidas em um conjunto de validação e registrar parâmetros, métricas e artefatos do experimento utilizando MLflow.

- [x] Servidor MLflow no ar (serviço `mlflow` no compose, backend Postgres, http://localhost:5000)
- [x] Regressão Logística treinada (e lista fixa como referência sem ML): `python -m textgloss.train baseline`
- [x] Justificativa escrita da escolha (`references/25-baseline-t1.md`)
- [x] Métricas em conjunto de validação (F1-macro 0,876; ROC-AUC 0,944)
- [x] Parâmetros, métricas e artefatos registrados no MLflow (experimento `sinaliza-t1-01-baseline`; até 2026-11-14 era o experimento único `t1-manter-descartar`)
- [x] Múltiplos experimentos, como pede a cadeira de AM (2026-11-15): `sinaliza-t1-01-baseline`, `-02-comparacao-de-modelos`, `-03-otimizacao-de-hiperparametros` e `-04-validacao-e-teste-final`. As 39 runs foram movidas sem retreino (`src/textgloss/separar_experimentos.py`, backup do banco antes); o modelo registrado, os artefatos e a trava do teste final continuam funcionando; o código (`train`, `tune`, `validate`), os notebooks 03 a 05 e o painel usam os experimentos novos; 5 testes novos

## 4. Comparação de modelos

> Treinamento e comparação de, no mínimo, três modelos distintos, utilizando as métricas previamente definidas. Todos os experimentos deverão ser registrados no MLflow. A entrega deverá incluir visualizações adequadas ao problema (matriz de confusão, curvas ROC/AUC, gráficos de erro, resíduos etc.) e uma análise crítica comparando o desempenho dos modelos avaliados.

- [x] Métricas definidas antes dos experimentos (F1-macro principal; ROC-AUC, PR-AUC, revocação por classe; definidas em `22-plano-ml-texto-glosa.md`)
- [x] Árvore de Decisão treinada e registrada
- [x] Random Forest treinado e registrado
- [x] KNN treinado e registrado
- [x] Matriz de confusão por modelo
- [x] Curvas ROC/AUC (e PR)
- [x] Gráficos de erro (F1 por classe gramatical, lemas e exemplos de erro, coincidência de erros entre modelos)
- [x] Notebook 03: análise crítica comparando os modelos (`notebooks/03-comparacao-modelos.ipynb`; resumo em `26-comparacao-de-modelos-t1.md`)

## 5. Otimização de hiperparâmetros

> Aplicação de técnicas de otimização de hiperparâmetros (Grid Search, Random Search ou Otimização Bayesiana com Optuna) sobre o modelo selecionado. A equipe deverá documentar a estratégia adotada, os parâmetros avaliados, os resultados obtidos e registrar todos os experimentos no MLflow.

- [x] Modelo a otimizar escolhido (Random Forest, decisão do grupo em 2026-11-02: mais hiperparâmetros e longe do limite)
- [x] Estudo Optuna rodado (TPE, 25 tentativas, CV agrupada de 3 dobras)
- [x] Todos os trials registrados no MLflow (run pai `optuna-random-forest` e 25 filhas)
- [x] Documento: estratégia, espaço de busca, resultados (`27-otimizacao-random-forest.md` e `notebooks/04-otimizacao-random-forest.ipynb`)

## 6. Validação cruzada e generalização

> Avaliação do modelo utilizando validação cruzada (k-fold ou stratified k-fold, quando aplicável), acompanhada de análise da estabilidade dos resultados, identificação de evidências de overfitting ou underfitting e discussão da capacidade de generalização do modelo.

- [x] `StratifiedGroupKFold` (agrupado por frase) executado (k=5, 25 mil frases, Regressão e Random Forest otimizado)
- [x] Estabilidade entre dobras (média, desvio): RF 0,8789 ± 0,0013; Regressão 0,8747 ± 0,0014
- [x] Curva de aprendizado / evidências de overfitting ou underfitting (regressão estaciona; RF sobreajusta moderadamente)
- [x] Teste fora do domínio (geral ↔ governo): queda de 2 a 4 pontos
- [x] Teste final no conjunto separado (Random Forest otimizado, usado uma única vez: F1-macro 0,8849; modelo registrado como `sinaliza-t1` v1)
- [x] Discussão escrita de generalização (`28-validacao-e-generalizacao-t1.md` e `notebooks/05-validacao-e-generalizacao.ipynb`)
- [x] Estratégia de validação justificada, incluindo por que Leave-One-Out não se aplica (2026-11-14; exigência da cadeira de AM; seção "Estratégia de validação" em `28` e célula 0 do notebook 05). Escolha do Optuna frente a Grid/Random justificada em `27` e na célula 0 do notebook 04

## 7. Integração do modelo ao pipeline

> Integração do modelo treinado à infraestrutura de aquisição de dados. A equipe deverá integrar o modelo treinado à infraestrutura de aquisição de dados, demonstrando que o pipeline é capaz de consumir automaticamente novos dados provenientes do sistema embarcado (ou simulador), executar as etapas de processamento necessárias e produzir inferências utilizando o modelo validado.

- [x] Modelo carregado do MLflow pela API (2026-11-05; `sinaliza-t1/1`, 864 MB, em segundo plano, com plano B)
- [x] Classificador em `src/textgloss/infer.py` usado no `/translate` (2026-11-05; campos `decision`, `probability`, `model_version`, `latency_ms` do contrato v1)
- [x] Frases novas (do simulador) gravadas no banco (2026-11-05)
- [x] DAG `monitoramento` consome novas frases, processa e grava inferências (2026-11-05; `monitor.py` consolidou as 25 frases reais do simulador; o DAG do Airflow também consolidou 20 frases reais do simulador na pilha completa, em 2026-11-05)
- [x] Dados do embarcado consumidos automaticamente (2026-11-14): totem → MQTT → receptor → API (modelo T1) → `inferencias` → DAG `monitoramento`, sem intervenção.
- [x] Demonstração automática ponta a ponta (2026-11-08): `python -m textgloss.demo` percorre 7 etapas (serviços de pé, modelo registrado e em uso, inferência palavra por palavra, simulador, consolidação pelo DAG `monitoramento` acionado pela API do Airflow, indicadores, painel) e sai com código 0; 10 testes. Rodou 7/7 numa cópia limpa do repositório com os 6 serviços de pé. Roteiro falado em [`30-roteiro-da-demonstracao.md`](30-roteiro-da-demonstracao.md).

## 8. Conteinerização (Docker Compose)

> Conteinerização da solução utilizando Docker Compose. A equipe deverá disponibilizar um ambiente reproduzível contendo os principais serviços da arquitetura (broker MQTT, banco de dados, Airflow, MLflow, API e demais componentes necessários), permitindo a execução completa da solução por meio de um único comando.

- [x] Serviços `api` e `web` (verificado em 2026-10-19; reverificado com a versão final em 2026-11-30: o web usa a API real no tradutor e na trilha `/learn/*`, com o progresso no Postgres)
- [x] `postgres` (compose, healthcheck; 2026-11-02)
- [x] `mlflow` (compose, backend no Postgres; 2026-11-02)
- [x] `airflow` (compose + `Dockerfile`, Airflow 3.1.5 standalone, 2026-11-05; 4 DAGs carregam sem erro)
- [x] `dashboard` (2026-11-07; porta 8501, depende de postgres e mlflow saudáveis)
- [x] `mosquitto`, `receptor`, `totem-ubs` e `totem-inss` (2026-11-14; os totens só publicam depois que o receptor assinou os tópicos)
- [x] Ordem de subida com healthchecks (postgres → mlflow → api `/ready` → airflow e web; 2026-11-07)
- [x] Primeira subida automática (ingestão → preparação → treino) em máquina limpa, perfis `demo` e `completo` (`airflow/bootstrap.sh`; os dois executados)
- [x] Testado numa cópia limpa do repositório, volumes vazios, perfil `demo` (2026-11-07): tudo de pé, modelo registrado e usado pela API, simulador e monitoramento funcionando; `down` e `up` repetidos
- [x] `web` compila e sobe no compose (2026-11-08: imports corrigidos em 2026-11-08 (sem mover nem renomear arquivos): `App.tsx` apontava `about`, `lesson` e `translator` para `src/features/...`, `Translatorpage.tsx` importava `../../api` e `Trail.test.ts`/`TrailPage.tsx` importavam `./Trail` (o arquivo é `trail.ts`); verificado: `tsc` + `vite build`, vitest 6/6 e `docker compose up --build web` com a API real; a aba Trilha depende de `/learn/*`, que só o `mock-api` tem)
- [x] Um único comando sobe tudo, **incluindo web e dashboard**, testado em máquina limpa (2026-11-08: cópia limpa do repositório, volumes vazios, perfil `demo`, `docker compose up -d --build`: 6 serviços; o Airflow rodou ingestão, preparação e treino sozinho, a API pegou o `sinaliza-t1` sem reiniciar, `python -m textgloss.demo` 7/7; web e painel respondendo; pilha em ~2,2 GB). O teste achou e corrigiu duas falhas: o `ingest` gravava a resposta ruim do Mendeley (um erro em JSON de 395 bytes com status 200) como se fosse o CSV e nunca baixava de novo, e o `--allowed-hosts` do MLflow bloqueava quem remapeasse a porta.
- [x] Perfil `completo` executado inteiro no Docker (2026-11-15, cópia limpa, 8 CPUs e 8 GB: 1 h 28 min, todas as tarefas em `success`, F1-macro 0,885 no teste, igual ao treino local; detalhes em `14`)

## 9. Dashboard

> Desenvolvimento de um dashboard integrado à solução, capaz de consumir dados provenientes da infraestrutura de aquisição (via MQTT e/ou API), apresentar indicadores relevantes da aplicação, visualizar as inferências realizadas pelo modelo e monitorar o funcionamento da solução em tempo de execução.

- [x] Painel (Streamlit) consumindo API e banco (2026-11-07; `app/`, serviço `dashboard` no compose, http://localhost:8501; lê Postgres, API, MLflow e Airflow)
- [x] Indicadores relevantes da aplicação (frases e latência por hora, % mantidas, % sem sinal, % incertas, latência p95, frases pendentes)
- [x] Visualização das inferências do modelo (últimas frases com a decisão de cada palavra e a sequência de sinais, histograma da probabilidade, baixa confiança, palavras sem sinal)
- [x] Versão do modelo e métricas do último treino (lidas do MLflow: teste final do `sinaliza-t1`, comparação dos modelos; conferido com os valores reais 0,885 e +0,062 sobre a lista fixa)
- [x] Aba **Totens (MQTT)** (2026-11-14): totens online, mensagens, % inferidas, latência ponta a ponta, mensagens perdidas pela numeração, gráfico por totem e últimas mensagens; broker na aba Serviços; 5 testes novos
- [x] Estado dos serviços (API, banco, MLflow, Airflow) em tempo de execução (aba Serviços, checagens em paralelo; verificado com tudo no ar e com o Airflow parado)

## 10. Apresentação da solução completa

> Apresentação da solução completa, demonstrando o funcionamento integrado de toda a arquitetura: aquisição dos dados pelo sistema embarcado, comunicação via MQTT, armazenamento, orquestração do pipeline com Apache Airflow, treinamento e rastreamento de experimentos com MLflow, implantação da solução utilizando Docker Compose, disponibilização das inferências por meio da API e visualização dos resultados no dashboard. A equipe deverá justificar as principais decisões técnicas e discutir as limitações da solução.

- [x] Demonstração com o embarcado e o MQTT (2026-11-14): etapa "Totem via MQTT" na demonstração automática (8 de 8) e no roteiro `30`. Falta pôr a etapa nos slides.
- [x] Roteiro da demonstração ponta a ponta (2026-11-08): [`30-roteiro-da-demonstracao.md`](30-roteiro-da-demonstracao.md), com tempos, o que falar e mostrar, onde está o ML, limitações, perguntas prováveis e o que fazer se algo falhar.
- [x] Ensaio com `docker compose up` do zero (2026-11-08): numa cópia limpa do repositório, ver o item 8 e a demonstração automática 7/7.
- [x] Justificativa das decisões técnicas (slide 12 e tabela de perguntas prováveis do roteiro).
- [x] Limitações discutidas (slide 11 e seção do roteiro): ordem dos sinais, ausência de validação por falantes de Libras, ruído dos rótulos, privacidade, infraestrutura.
- [x] Slides/apresentação pronta (2026-11-08): deck de 14 slides com notas de fala, publicado como artefato privado. **Pendente:** o slide 5 tem 3 números `[__ %]` a preencher com a conferência manual (valores em 2026-11-14: `MANTER` 1%, `DESCARTAR` 16%, geral 8,1%); o layout não foi conferido visualmente; ensaiar com o grupo.
