# Como rodar e testar

O caminho recomendado é o Docker: um comando sobe a solução inteira. Os comandos abaixo são para Windows (PowerShell); em Linux ou macOS, troque `.venv\Scripts\python` por `.venv/bin/python`.

## Tudo de uma vez (Docker)

```powershell
docker compose up -d --build
```

Sobe dez serviços: `postgres`, `mlflow`, `api`, `airflow`, `dashboard`, `web`, o broker MQTT (`mosquitto`), o `receptor` e os dois totens simulados (`totem-ubs` e `totem-inss`). O Docker Desktop precisa estar em execução. Para parar: `docker compose down`.

| Serviço | Endereço |
| --- | --- |
| Front (tradutor e trilha) | http://localhost:5173 |
| API (documentação em `/docs`) | http://localhost:8000 |
| Painel | http://localhost:8501 |
| Airflow | http://localhost:8080 |
| MLflow | http://localhost:5000 |

**Ordem de subida** (garantida pelo compose com healthchecks): `postgres` → `mlflow` → `api` → `airflow` e `web`. A API só fica pronta (`GET /ready`) depois da primeira tentativa de carregar o modelo; assim o pico de memória da carga acontece antes de o Airflow subir. Sem modelo registrado, a API também fica pronta e atende com a lista fixa até o modelo aparecer no MLflow, sem precisar reiniciar.

**Máquina sem dados:** na primeira subida, o Airflow roda sozinho `airflow/bootstrap.sh`: ingestão → preparação → treino. Acompanhe com `docker compose logs -f airflow` (linhas `[bootstrap]`) ou em http://localhost:8080. O build do front baixa os sinais do VLibras (precisa de internet só nesse passo).

| Perfil (`SINALIZA_PERFIL`) | Preparação | Treino | Duração | Para que serve |
| --- | --- | --- | --- | --- |
| `demo` | 3.000 frases | Optuna com 2 tentativas e 300 frases; validação com 1.000 frases | minutos | demonstrar o fluxo; o modelo sai pior |
| `completo` (padrão) | corpus inteiro (127 mil frases) | 25 tentativas, 6.000 frases; 40.000 na validação | ~1 h 30 min com 8 CPUs e 8 GB reservados ao Docker | o modelo do relatório |

Para a demonstração rápida: `$env:SINALIZA_PERFIL="demo"; docker compose up -d --build`. As demais opções estão em [`.env.example`](../.env.example) (copie para `.env` para mudar).

- O bootstrap só age se o banco **não** tem o corpus, se `SINALIZA_AUTO_PIPELINE` não é `false` e se ainda não rodou naquele volume. Se o treino for interrompido no meio (por exemplo, desligando o Docker), dispare o DAG `treino_t1` de novo pela interface do Airflow.
- Depois de atualizar o repositório, suba de novo com `--build`.
- **Porta 5432 ocupada** (um PostgreSQL já instalado na máquina): publique o do Docker em outra porta com `$env:POSTGRES_PORT=5433; docker compose up -d`. A demonstração e o simulador usam as mesmas variáveis do compose (`POSTGRES_PORT` e `POSTGRES_PASSWORD`) para achar o banco.

### Memória e CPU

- A pilha em regime usa ~2,7 GB. O serviço mais pesado é a API com o modelo: o `sinaliza-t1` (Random Forest de 154 árvores) chega a ~2,8 GB na carga e fica em ~1,3 GB depois.
- Reserve pelo menos 4 GB ao Docker. O perfil `completo` treina com todos os CPUs e precisa de cerca de 8 CPUs e 8 GB; com menos recursos, use o `demo`.
- Com pouca memória, `SINALIZA_USE_MODEL=false` sobe a API só com a lista fixa (~0,4 GB).

## Demonstração automática

Com a pilha de pé, num ambiente Python com o `requirements.txt` da raiz:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m textgloss.demo
```

Percorre o fluxo inteiro (serviços → modelo no MLflow → inferência palavra por palavra → totem via MQTT → simulador de uso → consolidação pelo DAG `monitoramento` → indicadores no banco → painel) e sai com código 0 só se todas as etapas passarem. Opções `--api`, `--mlflow`, `--airflow`, `--painel`, `--banco` e `--mqtt` para outros endereços.

## Pipeline de ML

- Os quatro DAGs (`vlibrasbd_ingestao`, `preparacao_t1`, `treino_t1`, `monitoramento`) ficam em `dags/` e já nascem ativos. Para rodar do zero à mão: dispare `vlibrasbd_ingestao` (ela dispara a preparação) e depois `treino_t1`, pela interface ou com `docker compose exec airflow airflow dags trigger <dag>`.
- Os mesmos passos rodam fora do Airflow com `python -m textgloss.<módulo>` (ver [`pipeline-ponta-a-ponta.md`](pipeline-ponta-a-ponta.md)).
- Para testar os DAGs sem misturar com os experimentos oficiais, aponte `SINALIZA_MLFLOW_PREFIXO` para outro prefixo e passe `registrar_modelo=false` ao `treino_t1`.

## Simulador de uso e monitoramento

```powershell
.venv\Scripts\python -m textgloss.simulador --n 30 --intervalo 1
docker compose exec airflow airflow dags trigger monitoramento
```

O simulador envia frases à API (`X-Origem: simulador`); o DAG `monitoramento` (que também roda a cada hora) consolida as inferências em `indicadores_horarios`, que o painel mostra. O texto só é gravado para origens com frases públicas (simulador e totens), a não ser que `SINALIZA_LOG_TEXT=true`.

## Totens (embarcado simulado) e MQTT

- **Tópicos:** `sinaliza/totens/<id>/frases` (QoS 1, JSON com `msg_id`, `dispositivo`, `local`, `seq`, `enviado_em`, `texto`) e `sinaliza/totens/<id>/status` (retido; `online`, ou `offline` publicado pelo broker como testamento se o totem cair).
- **Receptor:** grava cada mensagem em `mensagens_mqtt` antes de chamar a API, ignora repetidas (`msg_id` único), tenta a API até 3 vezes e marca `inferida`, `rejeitada`, `erro` ou `invalida`. A sessão é persistente: o que os totens publicam com o receptor fora chega quando ele volta.
- **Ritmo:** cada totem publica a cada ~`TOTEM_INTERVALO` segundos (padrão 20). Para a demonstração: `$env:TOTEM_INTERVALO=5; docker compose up -d totem-ubs totem-inss`.
- **Ver as mensagens no broker:** `docker compose exec mosquitto mosquitto_sub -t 'sinaliza/totens/#' -v`.
- **Totem fora do Docker:** `.venv\Scripts\python embedded/totem.py --host localhost --n 5 --intervalo 1 --dispositivo totem-teste`.

## Painel

http://localhost:8501 (Streamlit, atualiza a cada 10 s). Abas: **Trilha (web)**, **Totens (MQTT)**, **Visão geral**, **Inferências**, **Modelo** e **Serviços**. O que a API, o Airflow ou o broker não responderem aparece como "fora do ar" na aba **Serviços**, sem derrubar o resto. Variáveis em `app/data.py`.

## Testes

Cada componente tem seus testes; com o ambiente da raiz:

```powershell
.venv\Scripts\python -m pip install pytest
.venv\Scripts\python -m pytest src/textgloss/tests
cd app; ..\.venv\Scripts\python -m pytest; cd ..
cd embedded; ..\.venv\Scripts\python -m pytest; cd ..
cd receptor; ..\.venv\Scripts\python -m pytest; cd ..
```

A API tem um ambiente próprio:

```powershell
cd api
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt pytest
.venv\Scripts\python -m pytest
```

O front: `cd web; npm install; npm test; npm run build`.

## Componentes fora do Docker

**API:** `cd api`, crie o ambiente como acima e rode `.venv\Scripts\python -m uvicorn app.main:app --reload`. Variáveis em [`api.md`](api.md).

**Front:** `cd web; npm install; npm run signs; npm run dev` (http://localhost:5173). O `npm run signs` baixa uma vez os sinais do vocabulário para `public/vlibras/signs/`, que não são versionados. Para outra API: `VITE_API_URL`.

## Experimento anterior: gerador de movimento

`data/` (extração de keypoints) e `model/` (gerador de movimento) são o experimento anterior do projeto e **não** entram no compose. Instruções em [`data/README.md`](../data/README.md) e [`model/README.md`](../model/README.md). Eles usam ambientes próprios com Python 3.12 (`data/` exige `numpy<2`).
