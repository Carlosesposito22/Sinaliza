# Cruzamento: requisitos de AM × o que o Sinaliza já tem (2026-11-14)

Compara a especificação da cadeira de **Aprendizado de Máquina** ([`31-requisitos-cadeira-am.md`](31-requisitos-cadeira-am.md)) com os 10 entregáveis de **Projetos 6** ([`23-checklist-requisitos-ml.md`](23-checklist-requisitos-ml.md)) e com o estado do repositório em 2026-11-14 (commit `574f00c`).

Legenda: ✅ cumprido e verificável · 🟡 parcial ou a conferir · ❌ falta.

## Resumo

As duas listas técnicas são praticamente a mesma (o professor diz que a de AM "replica" a de Projetos 6). O que a de AM **acrescenta**: o **relatório no template SBC** (20% da nota, zero se fora do formato), **Leave-One-Out** e **Grid/Random Search** citados explicitamente, **mínimo de 5 visualizações**, **regras do README** e a **estrutura de repositório sugerida**. Ela também cobra o **embarcado + MQTT** em 4 lugares (objetivos, critérios de avaliação, Docker Compose e apresentação final); por isso eles foram implementados em 2026-11-14.

| Bloco (peso) | Situação | O que falta |
| --- | --- | --- |
| Análise de Dados (15%) | ✅ (2026-11-14) | Nada |
| Modelagem e Validação (30%) | ✅ completo (2026-11-14) | Nada técnico. Falta só levar ao relatório SBC |
| MLOps (25%) | ✅ (2026-11-15) | Embarcado + MQTT e os 4 experimentos feitos; perfil `completo` executado em 2026-11-15 |
| Comunicação (20%) | ✅ (2026-12-10) | Relatório expandido no formato SBC: `reports/relatorio-sinaliza-sbc.pdf` (22 páginas), fonte em Word em `reports/relatorio/relatorio-sinaliza-sbc.docx`. A versão anterior em LaTeX (11 páginas, Overleaf) foi substituída e fica no histórico do Git |
| (10% não declarados) | ? | Os pesos somam 90%; provavelmente a apresentação final. Perguntar ao professor |

## Item a item

### Dados e Análise

| Requisito de AM | Situação | Evidência / o que falta |
| --- | --- | --- |
| Leitura do bootstrap dataset | ✅ | VLibrasBD, 127.349 linhas no Postgres, hash conferido (`src/textgloss/ingest.py`, DAG `vlibrasbd_ingestao`) |
| EDA em notebook | ✅ | `notebooks/01-eda-vlibrasbd.ipynb` |
| Estatísticas descritivas | ✅ | Seção 1.1 do notebook 01 (2026-11-14): média, desvio, quartis, P95 e assimetria do tamanho das frases, das glosas e da compressão, por domínio; atributos numéricos e categóricos das palavras |
| Tratamento (limpeza, normalização, encoding, ausentes) com justificativa | ✅ | `notebooks/02-preparacao.ipynb` |
| Conferência dos rótulos (P6 item 2) | ✅ (2026-11-14) | 200 rótulos conferidos pela equipe: ruído geral 8,1% (IC 95% 4,6–11,7%), concentrado no rótulo `DESCARTAR` (16%). Seção 8 do notebook 02; planilha em `data/conferencia/` |

### Visualização (mínimo de 5, com interpretação)

| Situação | Evidência |
| --- | --- |
| ✅ (2026-11-14) | O notebook 01 tem agora **9 figuras numeradas**, cada uma com um parágrafo de leitura: 1 tamanhos, 2 palavras × sinais, 3 compressão por domínio, 4 rótulos, 5 MANTER por classe gramatical, 6 classe × vizinho seguinte (mapa de calor), 7 posição e tamanho da frase, 8 frequência × MANTER dos lemas, 9 morfologia ausente. Também são salvas em `reports/figuras/eda-*.png` (200 dpi) para o relatório. Os notebooks 03 a 05 somam mais 14 figuras da modelagem |

### Validação

| Requisito de AM | Situação | Evidência / o que falta |
| --- | --- | --- |
| Holdout | ✅ | Divisão 90/10 agrupada por frase, semente fixa; teste final usado uma vez (F1-macro 0,885) |
| Validação cruzada (k-fold / stratified) | ✅ | `StratifiedGroupKFold` k=5 (`28`, notebook 05) |
| Leave-One-Out (quando aplicável) | ✅ (justificado) | Não se aplica: custo (1,3 milhão de treinos), vazamento entre palavras da mesma frase e nenhum ganho estatístico com n grande. Justificativa escrita em 2026-11-14 na seção "Estratégia de validação" de `28` e na célula 0 do notebook 05, junto com o porquê do holdout por frase, da estratificação e do k=5 |
| Estabilidade, over/underfitting, generalização | ✅ | Média ± desvio entre dobras, curva de aprendizado, teste fora do domínio (`28`) |
| Otimização (Grid, Random e/ou Optuna) documentada | ✅ | Optuna TPE, 25 tentativas, espaço de busca e resultado (`27`). Escolha justificada em 2026-11-14 ("Por que Optuna" em `27` e célula 0 do notebook 04): grade de mais de 3.700 combinações (~20 h) inviável; Random Search viável mas sem aprender; com a ressalva de que o topo é plano |

### Modelagem

| Requisito de AM | Situação | Evidência |
| --- | --- | --- |
| Baseline adequado com justificativa e métricas em validação | ✅ | Regressão Logística, F1-macro 0,876 contra 0,822 da lista fixa (`25`) |
| ≥ 3 modelos da lista (KNN, Árvore, RF, AdaBoost, MLP) | ✅ | KNN, Árvore e Random Forest (+ Regressão). AdaBoost e MLP não são obrigatórios |
| Métricas definidas antes | ✅ | F1-macro principal, ROC-AUC, PR-AUC (`22`) |
| Visualizações da comparação e análise crítica | ✅ | Matriz de confusão, ROC/PR, F1 por classe, erros (`26`, notebook 03) |
| Modelo fora da disciplina validado com o professor | — | Não usamos |

### MLflow

| Requisito de AM | Situação | Evidência / o que falta |
| --- | --- | --- |
| Parâmetros, métricas, artefatos | ✅ | Em todas as runs dos 4 experimentos |
| Múltiplos experimentos (baseline, comparação, otimização) | ✅ (2026-11-15) | Um experimento por etapa: `sinaliza-t1-01-baseline`, `sinaliza-t1-02-comparacao-de-modelos`, `sinaliza-t1-03-otimizacao-de-hiperparametros` e `sinaliza-t1-04-validacao-e-teste-final` (2, 4, 27 e 6 runs). As runs foram movidas do antigo experimento único sem retreino (`python -m textgloss.separar_experimentos`, com backup do banco); o código novo já grava em cada um |
| Salvamento do modelo | ✅ | Model Registry `sinaliza-t1` v1, usado pela API |

### Dashboard

| Requisito de AM | Situação | Evidência / o que falta |
| --- | --- | --- |
| Interface interativa integrada | ✅ | Streamlit, 6 abas, serviço `dashboard` no compose |
| Consumo da infraestrutura de aquisição (MQTT e/ou API) | ✅ | Aba **Totens (MQTT)**: lê `mensagens_mqtt` e `totens`; o broker aparece na aba Serviços |
| Indicadores, métricas, inferências, monitoramento em tempo de execução | ✅ | Abas de indicadores, inferências, modelo e serviços |
| Métricas da solução de Projetos 6 | ✅ (2026-11-30) | Frases, palavras sem sinal e latência do tradutor, e a aba **Trilha (web)**: perfis, ativos, aulas, provas, aprovação por prova, desempenho por tema e sinais mais errados (`progresso_trilha`) |

### Aquisição de Dados e MQTT

| Requisito de AM | Situação | Evidência |
| --- | --- | --- |
| Sistema embarcado físico ou simulado | ✅ (2026-11-14) | Dois totens de atendimento simulados (`embedded/totem.py`, serviços `totem-ubs` e `totem-inss`) |
| Publicação via MQTT | ✅ | Broker Mosquitto no compose; `sinaliza/totens/<id>/frases` (QoS 1) e `.../status` (retido, com testamento) |
| Recepção e persistência | ✅ | `receptor/receptor.py` grava em `mensagens_mqtt` e `totens` (Postgres) e pede a inferência à API |

Verificado em 2026-11-14 com a pilha real (`docker compose up -d --build`, 10 serviços, ~2,7 GB): os dois totens conectaram, o receptor gravou e o `sinaliza-t1/1` inferiu cada frase (ponta a ponta de 0,2 a 0,7 s); 3 mensagens publicadas com o receptor parado chegaram quando ele voltou (sessão persistente); um totem morto com `docker kill` apareceu `offline` em ~1 s (testamento); `python -m textgloss.demo` passou 8 de 8.

### Pipeline de Dados (Airflow)

| Requisito de AM | Situação | Evidência |
| --- | --- | --- |
| Ingestão, preparação e disponibilização automatizadas | ✅ | DAGs `vlibrasbd_ingestao`, `preparacao_t1`, `treino_t1`, `monitoramento` |
| Notebook com EDA e preparação | ✅ | Notebooks 01 e 02 |

### Integração e API

| Requisito de AM | Situação | Evidência |
| --- | --- | --- |
| Modelo validado no pipeline, consumo automático de dados novos, inferências | ✅ | API usa `sinaliza-t1`; DAG `monitoramento` consolida as frases novas; demonstração 7/7 |
| Inferências por API | ✅ | `/translate` com `decision`, `probability`, `model_version` |

### Conteinerização

| Requisito de AM | Situação | Evidência / o que falta |
| --- | --- | --- |
| Compose com broker MQTT, banco, Airflow, MLflow, API, dashboard | ✅ | 10 serviços com `docker compose up -d --build` (2026-11-14) |
| Execução completa com um único comando | ✅ | `docker compose up -d --build`, testado em cópia limpa com os dois perfis: `demo` (minutos) e `completo` (2026-11-15: 1 h 28 min com 8 CPUs e 8 GB, F1-macro 0,885 no teste, o mesmo do treino local) |

### Apresentação final

| Situação | O que falta |
| --- | --- |
| ✅ (2026-11-30) | Roteiro `30` e demonstração automática (8 etapas, 8 de 8 na pilha final em 2026-11-30). Deck refeito com o embarcado e o MQTT, os números da conferência (1%, 16% e 8,1%) e a trilha do web. Falta só o ensaio com o grupo |

### Relatório (template SBC)

| Situação | Evidência |
| --- | --- |
| ✅ (2026-12-10) | Versão final: `reports/relatorio-sinaliza-sbc.pdf`, 22 páginas, exportada pelo Word (Salvar como PDF, não Imprimir) a partir de `reports/relatorio/relatorio-sinaliza-sbc.docx`. Conferido no PDF: A4, margens 3,5/2,5/3,0/3,0 cm, uma coluna, Times New Roman 12, título 16, seções 13, legendas Arial 10 em negrito (justificadas com recuo de 0,8 cm quando passam de uma linha), e-mails em Courier New 10, Abstract e Resumo com 10 linhas cada na 1ª página, 7 figuras e 7 tabelas. **Versão anterior (2026-11-15, substituída):** `reports/relatorio-sinaliza-sbc.pdf`, 11 páginas, compilado no Overleaf sem erros nem avisos, com os arquivos de estilo oficiais da SBC (`sbc-template.sty` e `sbc.bst`, do pacote `modelosparapublicaodeartigos.zip` de sbc.org.br) sem alterações. Abstract e Resumo na 1ª página; seções na ordem dos blocos de nota; 9 figuras, 2 tabelas, diagrama da arquitetura e 12 referências. Fonte em `reports/relatorio/` (as figuras vêm de `reports/figuras/`) |

### README e estrutura do repositório

| Requisito de AM | Situação | O que falta |
| --- | --- | --- |
| Nomes e sobrenomes dos membros + usuários do GitHub | ✅ (2026-11-15) | Seção "Equipe" do README, com foto, nome e @ do GitHub dos 6 |
| Nome da solução | ✅ | Sinaliza |
| Instruções detalhadas para compilar e executar | ✅ | Seção "Como rodar" do README: um comando (`docker compose up -d --build`), serviços e endereços, perfil `demo`; detalhes em `14-como-rodar-e-testar.md` |
| Descrição + link do Google Sites | ✅ (2026-11-15) | Link no topo do README |
| Estrutura de pastas sugerida | ✅ (2026-11-15, à risca) | O repositório segue a árvore da especificação: `data/`, `notebooks/`, `src/` (pacote `textgloss`), `embedded/`, `dags/`, `api/`, `app/` (painel), `mlruns/` (artefatos do MLflow, montados no serviço), `Dockerfile` na raiz (imagem do pipeline de treino), `docker-compose.yml`, `reports/`, `requirements.txt` e `README.md`. As pastas extras estão listadas no README |

## Prioridades sugeridas

1. ~~Relatório SBC~~ (feito em 2026-11-15: `reports/relatorio-sinaliza-sbc.pdf`).
2. ~~Embarcado simulado + MQTT~~ (feito em 2026-11-14).
3. ~~EDA: ≥ 5 visualizações e estatísticas descritivas~~ (feito em 2026-11-14).
4. ~~Justificativas de LOO e Optuna~~ e ~~experimentos separados no MLflow~~ (feitos em 2026-11-14 e 2026-11-15).
5. ~~README: membros, Google Sites, mapa de pastas, `reports/`~~ (feito em 2026-11-15, com o PDF do relatório em `reports/`).
6. Pendências antigas: ~~perfil `completo`~~ (feito em 2026-11-15), ~~3 números do slide 5~~ (deck refeito em 2026-11-30), ensaio com o grupo.
7. Perguntar ao professor: os 10% que faltam nos pesos; se o template no Google Docs exportado em PDF é aceito.
