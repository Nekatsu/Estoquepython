# Estoquepython
## O que é

Uma API REST para controle de estoque, com uma interface visual simples pra usar sem precisar de nenhum conhecimento técnico.

Você consegue:
- Cadastrar produtos com categoria, quantidade, preço e unidade
- Registrar entradas e saídas de estoque
- Ver quais produtos estão com estoque baixo
- Acessar um resumo geral com valor total do estoque

---

## O que aprendi fazendo isso

- O que é uma API e como ela funciona (basicamente um programa que responde perguntas — você pergunta "quais produtos têm?", ela responde com os dados)
- Como o Python organiza um projeto web com o FastAPI
- O que são rotas, métodos HTTP (GET, POST, PUT, DELETE) e por que existem
- Como um banco de dados SQLite funciona — simples, sem instalar nada separado
- Como conectar uma interface HTML com uma API usando JavaScript

---

## Tecnologias usadas

- **Python 3.12**
- **FastAPI** — framework pra criar APIs, gera documentação automática
- **SQLite** — banco de dados que fica num arquivo só, sem configuração
- **HTML + CSS + JavaScript** — interface visual pra usar o sistema no navegador

---

## Como rodar

```bash
# 1. Clone o repositório
git clone https://github.com/Nekatsu/Estoquepython.git
cd Estoquepython

# 2. Crie o ambiente virtual
python -m venv venv
venv\Scripts\activate   # Windows

# 3. Instale as dependências
python -m pip install -r requirements.txt

# 4. Inicie a API
python -m uvicorn main:app --reload
```

Acesse **http://localhost:8000/docs** pra ver a documentação interativa da API.

Pra usar a interface visual, abra o arquivo `index.html` direto no navegador com a API rodando.

---

## Estrutura do projeto

```
Estoquepython/
├── main.py          # API com todas as rotas
├── index.html       # Interface visual
├── requirements.txt # Dependências
└── estoque.db       # Banco de dados (criado automaticamente)
```

---

## Endpoints principais

| Método | Rota | O que faz |
|--------|------|-----------|
| GET | `/produtos` | Lista todos os produtos |
| POST | `/produtos` | Cadastra produto novo |
| PATCH | `/produtos/{id}/movimentar` | Entrada ou saída de estoque |
| GET | `/produtos/estoque-baixo` | Produtos abaixo do mínimo |
| GET | `/resumo` | Resumo geral do estoque |

---

> Feito por [Kleb](https://github.com/Nekatsu) durante meu aprendizado em desenvolvimento back-end. Estou começando — qualquer feedback é bem-vindo.
