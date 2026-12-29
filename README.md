# vivalar-medalhao

Fonte única de dados em arquitetura medalhão (bronze, silver e gold) para a Vivalar Marketplace, o cliente do cenário do workshop de SPINE da Selbetti. Um comando lê os 9 CSVs públicos da Olist e gera um painel em HTML com cinco abas.

É um projeto de demonstração, sem uso comercial.

## Requisitos

- Python 3.11
- [uv](https://docs.astral.sh/uv/)
- Git
- Google Chrome, para os testes de tela

## Dados

Baixe a base [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) no Kaggle e descompacte os 9 CSVs em `data/raw`. A pasta `data/` não vai para o Git.

Os dados são públicos e anonimizados, sob licença CC BY-NC-SA 4.0: uso não comercial, com atribuição à Olist.

## Como rodar

Na raiz do projeto:

```bash
uv sync
uv run python run.py
```

Depois abra `painel/index.html` no navegador. Os mapas precisam de internet.

## Testes

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Os testes de tela procuram o comando `google-chrome`. Sem ele no `PATH`, como costuma acontecer no Windows e no macOS, eles são **pulados** e a suíte passa mesmo assim. Confira o resumo com `uv run pytest -rs`.

## Trabalhando com o SPINE

O clone não traz os hooks do Git. Instale uma vez, na raiz do projeto (no Windows, use `py -3` no lugar de `python3`):

```bash
python3 .spine/scripts/spine.py install
```

Para saber onde o projeto está, rode `python3 .spine/scripts/spine.py brief`.

## Onde está cada coisa

| Caminho | Conteúdo |
| --- | --- |
| [`docs/PRD.md`](docs/PRD.md) | Requisitos do projeto, com dicionário de dados e anexos |
| [`docs/definicoes.md`](docs/definicoes.md) | Definições de negócio de cada número |
| [`docs/memory/`](docs/memory/) | Memória do projeto usada pelo SPINE |
| [`pipeline/`](pipeline/) | Ingestão, perfil, silver, qualidade, gold e painel |
| [`tests/`](tests/) | Testes de aceite |
| [`painel/index.html`](painel/index.html) | Painel gerado |

## Workshop

- [Caderno de atividades](<workshop/Caderno de atividades Vivalar.md>)
- [Roteiro da demo](<workshop/Roteiro da demo SPINE.md>)
- [Slides em PDF](workshop/Workshop-SPINE-Vivalar_v3.pdf)
