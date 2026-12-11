# Weather API

API REST que busca o clima atual de uma cidade na [OpenWeather](https://openweathermap.org/current), grava no PostgreSQL e permite consultar o histórico coletado.

```
cliente ──► API (FastAPI) ──► OpenWeather
                 │
                 ▼
            PostgreSQL
```

[Diagrama de sequência das requisições](https://mermaid.live/view#pako:eNqVVMmO2zAM_RXCpxkgiycLCuQwQJIuKNo0KTJFe_CFkJhEqC25WlIEg_n3Ul6aSdxpUR0MS3wkH6lHPSbCSEpmkDj6EUgLeq1wb7HINPBC4Y2FJaCDZa5Ie6rPS7ReCVWi9jCP1vnmPdy8Ref557aLWVURUBwIqICCiiyk6W5sFXaxi4jdGOf3lrafP3YB6whYl6S_EvoD2UzXmGX__n4-g3dvHmD4szYNRbCWacPNtz4z63-gU8Puk_EE5kgW2OXBfCcNSh8jLbrLlTQzmKR3A9igrc5GBXlrOpDRaFCHm3Pu1QxKazgjglASJdfKvCu8dE0_cw85KR8x2oCIHaktca36dQUNojZQ7ggcd-1lP1N6ECZob0_McGdsgdJwcql2FKvnP4Iv27NDy3hxZtxGtyTO19yuxSUxMAE0SjyDSMtLOpr0IRT_CBsprJsLk-hxOBpM25u7RMa-uSDIOXNpiGvdsBO54ozoA-ZdUFMuS_uIcBP7KUOZK4H2tgu-rrfyel7v74vZYX7AlymRZdFwt7wqyAT_J1oMXEaxTXowTUfxM44e03Ryle55iy82jfb2Aa3k-q_k0yLbTKM07bFaNEvfs4jjZCEErbxjxeSo938bp4Ny_CCcuuPUtJfjupB7HgBTwE7lPDOumoK90vUkvKq-4-Yarxrt_ptq0oOkIBa8kvERe8wS5llQxpsskbRDZpMlTxGGwZvtSQs2eRuIT0LJqmsfvOb46Rd35n45) (Mermaid Live)

**Stack:** Python 3.13, FastAPI, httpx, psycopg 3, PostgreSQL, Docker Compose e pytest.

## Pré-requisitos

- Docker com Docker Compose
- Uma chave de API da OpenWeather (o plano gratuito basta; uma chave nova pode demorar um pouco para ser ativada)

## Como executar

1. Copie o arquivo de exemplo de configuração:

   ```bash
   cp .env.example .env
   ```

2. Preencha o `.env`:

   | Variável | Descrição | Padrão |
   |---|---|---|
   | `OPENWEATHER_API_KEY` | sua chave da OpenWeather | obrigatória |
   | `API_TOKEN` | token exigido pelas rotas `/weather`; valor longo e aleatório, mínimo de 16 caracteres | obrigatória |
   | `POSTGRES_PASSWORD` | senha do administrador do banco | obrigatória |
   | `APP_DB_PASSWORD` | senha do usuário usado pela API | obrigatória |
   | `CACHE_TTL_SECONDS` | por quanto tempo uma leitura é reaproveitada | `600` |
   | `API_BIND` | endereço em que a API é publicada | `127.0.0.1` |
   | `API_PORT` | porta da API | `8000` |

   Um valor aleatório pode ser gerado com `openssl rand -hex 32`.

3. Suba o ambiente:

   ```bash
   docker compose up --build
   ```

A documentação interativa (Swagger) fica em <http://localhost:8000/docs>. Clique em **Authorize** e informe o `API_TOKEN`.

## Como usar

Defina o token no terminal com o mesmo valor do `.env`:

```bash
export API_TOKEN="valor-do-seu-env"
```

Consultar o clima atual de uma cidade:

```bash
curl "http://localhost:8000/weather/current?city=Curitiba&country=BR" \
  -H "X-API-Key: $API_TOKEN"
```

Consultar o histórico gravado:

```bash
curl "http://localhost:8000/weather/history?city=Curitiba&country=BR&limit=20&offset=0" \
  -H "X-API-Key: $API_TOKEN"
```

| Rota | Função |
|---|---|
| `GET /weather/current` | clima atual: usa a leitura recente ou busca na OpenWeather e grava. `city` obrigatória; `country` (2 letras, ex.: `BR`), `units` e `lang` opcionais |
| `GET /weather/history` | lista as leituras, mais recentes primeiro. `city`, `country`, `units`, `lang` e `offset` opcionais, `limit` até 100 (padrão 20) |
| `GET /health` | estado da API e do banco, sem token |

| Código | Quando |
|---|---|
| 200 | consulta feita |
| 401 | token ausente ou inválido |
| 404 | cidade não encontrada |
| 422 | parâmetro inválido |
| 502 | falha ou chave recusada na OpenWeather |
| 503 | banco indisponível ou limite da OpenWeather atingido |
| 504 | a OpenWeather não respondeu em 5 segundos |

### Unidades

As duas rotas `/weather` aceitam `units=metric` (padrão) ou `units=imperial`. A resposta traz a unidade junto do valor:

```json
{"city": "Curitiba", "temperature": "18.5 °C", "feels_like": "18.2 °C", "humidity": "80%", "pressure": "1015 hPa", "wind_speed": "3.1 m/s"}
```

Em `imperial`, temperatura e sensação saem em °F e o vento em mph; umidade e pressão não mudam. O banco guarda sempre em métrico, como a API pede à OpenWeather, e a conversão é feita só na resposta.

### Idioma

As duas rotas aceitam `lang=pt-br` (padrão) ou `lang=en-us`, que muda o campo `description`. A API grava o [código da condição](https://openweathermap.org/weather-conditions) enviado pela OpenWeather e traduz na resposta, então o histórico também muda de idioma. Um código sem tradução aparece com o texto original, em português. As mensagens de erro são sempre em português.

### Cidades com o mesmo nome

Informe `country` para escolher o país, tanto em `/weather/current` quanto no histórico. Sem ele, a OpenWeather escolhe uma cidade e o histórico mistura todos os países. A resposta sempre traz o campo `country`.

Nos EUA, o estado pode ir junto da cidade: `city=Springfield,IL&country=US`. Por isso, cidades dos EUA não são reaproveitadas do banco, só do cache em memória.

Limitações: o histórico não filtra por estado (o nome gravado é só `Springfield`), e fora dos EUA vale a cidade que a OpenWeather escolher.

A busca por nome ignora maiúsculas e acentos: `Sao Paulo` encontra `São Paulo`.

### Cache

A OpenWeather [recomenda](https://openweathermap.org/appid) no máximo uma chamada a cada 10 minutos por localidade. Por isso, `GET /weather/current` só chama a OpenWeather quando não há leitura recente (`CACHE_TTL_SECONDS`). Ela é procurada primeiro em memória e depois no banco, o que vale mesmo após a API reiniciar. O banco só é consultado quando `country` é informado e não é `US`; nos outros casos o nome é ambíguo e vale apenas o cache em memória.

Erros como cidade inexistente não são guardados em cache, e pedidos simultâneos da mesma cidade podem chamar a OpenWeather mais de uma vez.

Esse `GET` pode gravar uma leitura no banco: quem consulta não precisa de uma etapa separada de coleta.

## Acesso remoto

Por padrão a API só aceita conexões da própria máquina. Para acessar de outro computador na mesma rede:

1. Defina `API_BIND=0.0.0.0` no `.env`.
2. Rode `docker compose up -d`.
3. Acesse `http://IP-DA-MAQUINA:8000/docs`.

Não há TLS: use apenas em rede confiável. Para expor na internet, coloque a API atrás de um proxy com HTTPS.

## Banco de dados

Tabela `weather_readings`:

| Coluna | Tipo | Observação |
|---|---|---|
| `id` | bigint identity | chave primária |
| `city_id` | bigint | identificador da cidade na OpenWeather |
| `city`, `country` | text, char(2) | |
| `temperature_c`, `feels_like_c` | numeric | graus Celsius |
| `humidity_pct` | smallint | de 0 a 100 |
| `pressure_hpa` | integer | |
| `wind_speed_ms` | numeric | metros por segundo |
| `condition_code` | smallint | código da condição na OpenWeather, usado na tradução |
| `description` | text | texto original, em português |
| `observed_at` | timestamptz | hora da medição |
| `collected_at` | timestamptz | hora da gravação |

`UNIQUE (city_id, observed_at)` impede leituras duplicadas, e há um índice em `(city_key(city), observed_at DESC)` para a consulta (`city_key` remove acentos e maiúsculas). O banco não publica porta; para inspecioná-lo:

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

O script de criação roda apenas quando o volume está vazio. Para recriar o banco, apagando os dados: `docker compose down -v`.

## Testes

Os testes simulam a OpenWeather e o banco, então não precisam de chave nem de contêiner.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

## Estrutura

```
app/
  main.py         criação da aplicação
  config.py       variáveis de ambiente
  routes.py       camada HTTP
  errors.py       erros de domínio e seus códigos HTTP
  schemas.py      formato dos dados e conversão de unidades
  conditions.py   descrições do clima por idioma
  service.py      regra de cache, coleta e consulta
  openweather.py  cliente da API externa
  repository.py   SQL
db/               criação da tabela e do usuário da aplicação
tests/
Dockerfile
compose.yaml
.env.example
```

## Segurança e privacidade

- Segredos ficam apenas no `.env`, fora do Git.
- A chave da OpenWeather não é registrada em log.
- A API usa um usuário do banco que só pode ler e inserir.
- Consultas SQL são parametrizadas e o contêiner roda sem root.
- Nenhum dado pessoal é coletado.

## Próximos passos

### Estado da cidade (ponto de melhoria)

Hoje o estado não é gravado, porque a resposta de clima da OpenWeather não o informa. Por isso o histórico não filtra por estado, e cidades homônimas se misturam. A melhoria seria:

1. Consultar a [API de geocodificação](https://openweathermap.org/api/geocoding-api) com cidade, país e estado, que devolve o estado e as coordenadas.
2. Buscar o clima pelas coordenadas.
3. Gravar o estado em uma nova coluna e aceitar o filtro `state` nas duas rotas.

Com isso o banco também poderia ser reaproveitado para cidades dos EUA. O custo é uma chamada externa a mais quando não houver cache.

### Outros

Coleta agendada, migrações versionadas, CI e HTTPS.
