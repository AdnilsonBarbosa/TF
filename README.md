# PlastCV

Sistema de simulação de uma máquina de reciclagem de garrafas e latas, no estilo das máquinas de devolução por depósito ("reverse vending machines") usadas na Europa: o utilizador identifica-se, "deposita" uma embalagem (lendo o código de barras), o sistema identifica o produto, calcula o impacto ambiental da reciclagem e devolve uma recompensa em dinheiro (1$00 escudo cabo-verdiano por embalagem).

Projeto académico (Trabalho Final) — Cabo Verde.

## Visão geral da arquitetura

```mermaid
flowchart LR
    User[Utilizador] -->|browser| ST[Frontend: Streamlit\nmain.py]
    ST -->|SQL| DB[(SQLite\nreciclagem.db)]
    ST -->|pyswip| PB[prolog_backend.py]
    PB -->|consulta| PL[Backend de decisão: Prolog\nplastcv.pl]
    ST -->|HTTP| API[Open Food Facts API]
    ST -->|gera/valida OTP| AUTH[auth_service.py]
```

- **Frontend — Python (Streamlit)**: toda a interface, navegação, formulários, gráficos e chamada às outras camadas.
- **Backend de decisão — Prolog**: classificação de materiais, destino recomendado e cálculo de impacto ambiental são decididos por um motor de inferência em Prolog, não por `if/else` em Python.
- **Base de dados — SQLite**: catálogo de produtos conhecidos e histórico de reciclagens.
- **Autenticação**: login por número de telefone com código OTP simulado (mostrado na própria página, não enviado por SMS real).

## Funcionalidades

- **Login simulado por telefone + OTP** (`auth_service.py`) — identifica cada "utilizador" da máquina.
- **Leitura de código de barras**, três formas:
  1. **Câmara** (`st.camera_input`) — usa a câmara do dispositivo que tem a página aberta. Para usar a câmara de um telemóvel (geralmente melhor que a do computador), basta abrir o mesmo endereço de rede no browser do telemóvel, estando ambos no mesmo Wi-Fi.
  2. **Upload de imagem** — carregar uma foto; tenta a imagem original, ampliada 2x e com contraste reforçado antes de desistir (fotos de garrafas reais costumam ser difíceis: superfícies curvas, brilho, desfoque).
  3. **Simular Leitura** — escolher um produto do catálogo ou digitar um código manualmente. É o caminho garantido para testar/demonstrar o sistema sem depender de hardware de câmara.
- **Identificação do produto**: primeiro no catálogo local (`produtos`), depois na API pública [Open Food Facts](https://world.openfoodfacts.org/); se não encontrado, permite cadastro manual.
- **Decisão em Prolog**: para cada material identificado, o Prolog determina se é reciclável, qual o destino recomendado e qual o impacto ambiental (CO₂ evitado, água, energia e petróleo poupados).
- **Recompensa**: 1$00 (1 escudo cabo-verdiano) devolvido por cada embalagem registada, com saldo pessoal acumulado visível na barra lateral.
- **Dashboard**: cartões de impacto agregado + gráfico de distribuição por tipo.
- **Meu Impacto**: gráficos de impacto por material e evolução temporal acumulada.
- **Histórico**: tabela completa de reciclagens, com exportação para CSV.
- **Ranking**: classificação dos utilizadores por quilos reciclados, com pódio.

## Estrutura de ficheiros

| Ficheiro | Descrição |
|---|---|
| `main.py` | Frontend Streamlit — toda a interface e lógica de orquestração. |
| `plastcv.pl` | Base de conhecimento e regras em Prolog (materiais, destino, impacto ambiental). |
| `prolog_backend.py` | Ponte Python ↔ Prolog via `pyswip`; também resolve os textos em português (ver nota de codificação abaixo). |
| `auth_service.py` | Geração e verificação de código OTP simulado. |
| `reciclagem.db` | Base de dados SQLite (criada automaticamente no primeiro arranque). |
| `requirements.txt` | Dependências Python do projeto. |
| `.streamlit/config.toml` | Tema nativo do Streamlit (paleta verde). |
| `style.css` | CSS personalizado (cabeçalho, cartões, menu, etiquetas), carregado por `main.py`. |

### Ficheiros legados / não utilizados

`login_window.py`, `otp_window.py` e `dashboard.py` pertencem a uma segunda interface (desktop, PySide6) que nunca foi terminada — `dashboard.py` está vazio. A aplicação atual usa apenas o Streamlit (`main.py`); estes ficheiros e a pasta `PlastCV/` (vazia) podem ser removidos com segurança caso não sejam necessários para entrega.

## Esquema da base de dados

**`produtos`** — catálogo de embalagens conhecidas
| Coluna | Tipo | Descrição |
|---|---|---|
| `codigo_barras` | TEXT (PK) | Código de barras do produto |
| `nome` | TEXT | Nome do produto |
| `tipo` | TEXT | `Garrafa PET`, `Lata` ou `Outro` |
| `material` | TEXT | `PET`, `Alumínio` ou `Desconhecido` |
| `peso_g` | REAL | Peso aproximado em gramas |
| `data_cadastro` | TEXT | Data/hora de cadastro (ISO) |

**`reciclagens`** — histórico de reciclagens registadas
| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | INTEGER (PK) | Autoincremento |
| `codigo_barras` | TEXT | Código do produto reciclado |
| `tipo` | TEXT | Tipo da embalagem |
| `material` | TEXT | Material |
| `peso_kg` | REAL | Peso em kg |
| `data_hora` | TEXT | Data/hora do registo (ISO) |
| `usuario` | TEXT | Número de telefone do utilizador autenticado |

A base de dados é inicializada automaticamente (`init_database()`) com 9 produtos de exemplo na primeira execução.

## Backend Prolog em detalhe

`plastcv.pl` define:

- `material_reciclavel(Material, Categoria, Reciclavel)` — factos sobre recyclability.
- `fator_impacto(Material, CO2, Agua, Energia, Petroleo)` — fatores de impacto ambiental por kg.
- `pode_reciclar(Material)` — regra: verdadeiro se o material for reciclável.
- `destino_recomendado(Material, CodigoDestino)` — regra: decide o destino (`reciclagem_plasticos`, `fundicao_aluminio` ou `triagem_manual`).
- `impacto_ambiental(Material, PesoKg, CO2, Agua, Energia, Petroleo)` — calcula o impacto multiplicando o peso pelos fatores.

`prolog_backend.py` consulta este ficheiro via `pyswip` e expõe três funções Python: `pode_reciclar`, `destino_recomendado` e `calcular_impacto`.

> **Nota de codificação:** strings com acentos devolvidas diretamente pelo Prolog ficam corrompidas ao atravessar o `pyswip` no Windows. Por isso `destino_recomendado/2` devolve apenas um código simples em ASCII (ex.: `fundicao_aluminio`), e `prolog_backend.py` traduz esse código para o texto em português correto (`"Enviar para fundição de alumínio"`) já do lado Python. A decisão continua a ser feita pelo Prolog; só a apresentação do texto é resolvida em Python.

## Como executar

### Pré-requisitos

- Python 3.13
- [SWI-Prolog](https://www.swi-prolog.org/) instalado (testado com a versão 10.0.2, instalado em `C:\Program Files\swipl`). `prolog_backend.py` adiciona automaticamente esta pasta ao `PATH` se a encontrar.

### Instalação

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Execução

```bash
streamlit run main.py
```

A aplicação abre em `http://localhost:8501`. Para usar a câmara de um telemóvel, liga-o à mesma rede Wi-Fi e abre o "Network URL" mostrado no terminal (ex.: `http://192.168.x.x:8501`) no browser do telemóvel.

## Tema visual

A paleta de cores está definida em `.streamlit/config.toml` (tema nativo do Streamlit, aplica-se a todos os widgets) e complementada por `style.css` (cabeçalho, cartões, etiquetas de material, menu lateral), carregado por `main.py` através da função `carregar_css()`.

## Limitações conhecidas

- **Leitura por câmara**: webcams normais têm dificuldade em ler códigos de barras em superfícies curvas e brilhantes (garrafas de plástico), ao contrário dos leitores laser dedicados das máquinas reais europeias. A aba "Simular Leitura" existe precisamente para contornar esta limitação em demonstrações.
- **Câmara do telemóvel via Wi-Fi**: como a aplicação corre em HTTP simples (não HTTPS), alguns browsers de telemóvel podem recusar o acesso à câmara por política de "secure context". Se isso acontecer, a alternativa garantida é tirar a foto no telemóvel, transferi-la para o computador por qualquer via e usar a aba "Carregar Imagem".
- **Concorrência**: a base de dados SQLite não foi pensada para múltiplos utilizadores em simultâneo a escrever ao mesmo tempo — adequado para demonstração, não para produção.
- **API externa**: a consulta ao Open Food Facts depende de ligação à internet; sem ela, produtos desconhecidos só podem ser identificados via cadastro manual.

## Possíveis melhorias futuras

- Servir a aplicação com HTTPS para permitir o acesso fiável à câmara do telemóvel.
- Expandir a base de conhecimento Prolog com mais regras (ex.: lista de Basileia, otimização logística de rotas de recolha, como descrito na proposta original do backend).
- Separar dados por sessão/utilizador de forma mais robusta (atualmente tudo partilha a mesma base SQLite local).
