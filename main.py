from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import sqlite3
import os

app = FastAPI(
    title="API de Controle de Estoque",
    description="API para gerenciar estoque de produtos com Python e SQLite",
    version="1.0.0"
)
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "estoque.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nome        TEXT    NOT NULL,
            categoria   TEXT    NOT NULL,
            quantidade  INTEGER NOT NULL DEFAULT 0,
            quantidade_minima INTEGER NOT NULL DEFAULT 5,
            unidade     TEXT    NOT NULL DEFAULT 'un',
            preco       REAL,
            descricao   TEXT,
            criado_em   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


init_db()

class ProdutoCreate(BaseModel):
    nome: str
    categoria: str
    quantidade: int
    quantidade_minima: int = 5
    unidade: str = "un"
    preco: Optional[float] = None
    descricao: Optional[str] = None

class ProdutoUpdate(BaseModel):
    nome: Optional[str] = None
    categoria: Optional[str] = None
    quantidade: Optional[int] = None
    quantidade_minima: Optional[int] = None
    unidade: Optional[str] = None
    preco: Optional[float] = None
    descricao: Optional[str] = None

class MovimentacaoEstoque(BaseModel):
    quantidade: int
    tipo: str  # "entrada" ou "saida"
    motivo: Optional[str] = None

@app.get("/", tags=["Geral"])
def raiz():
    return {
        "mensagem": "API de Controle de Estoque",
        "versao": "1.0.0",
        "docs": "/docs"
    }

@app.get("/produtos", tags=["Produtos"])
def listar_produtos(categoria: Optional[str] = None):
    """Lista todos os produtos. Filtre por categoria usando ?categoria=nome"""
    conn = get_db()
    if categoria:
        rows = conn.execute(
            "SELECT * FROM produtos WHERE categoria = ? ORDER BY nome",
            (categoria,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM produtos ORDER BY nome"
        ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/produtos/estoque-baixo", tags=["Produtos"])
def produtos_estoque_baixo():
    """Lista produtos com quantidade abaixo do mínimo definido"""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM produtos WHERE quantidade <= quantidade_minima ORDER BY quantidade"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/produtos/{produto_id}", tags=["Produtos"])
def buscar_produto(produto_id: int):
    """Busca um produto pelo ID"""
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM produtos WHERE id = ?", (produto_id,)
    ).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return dict(row)

@app.post("/produtos", status_code=201, tags=["Produtos"])
def criar_produto(produto: ProdutoCreate):
    """Adiciona um novo produto ao estoque"""
    conn = get_db()
    cursor = conn.execute(
        """INSERT INTO produtos (nome, categoria, quantidade, quantidade_minima, unidade, preco, descricao)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (produto.nome, produto.categoria, produto.quantidade,
         produto.quantidade_minima, produto.unidade, produto.preco, produto.descricao)
    )
    conn.commit()
    novo_id = cursor.lastrowid
    row = conn.execute("SELECT * FROM produtos WHERE id = ?", (novo_id,)).fetchone()
    conn.close()
    return dict(row)

@app.put("/produtos/{produto_id}", tags=["Produtos"])
def atualizar_produto(produto_id: int, dados: ProdutoUpdate):
    """Atualiza os dados de um produto"""
    conn = get_db()
    produto_atual = conn.execute(
        "SELECT * FROM produtos WHERE id = ?", (produto_id,)
    ).fetchone()
    if not produto_atual:
        conn.close()
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    campos = {k: v for k, v in dados.dict().items() if v is not None}
    if not campos:
        conn.close()
        raise HTTPException(status_code=400, detail="Nenhum campo para atualizar")

    set_clause = ", ".join([f"{k} = ?" for k in campos])
    valores = list(campos.values()) + [produto_id]
    conn.execute(f"UPDATE produtos SET {set_clause} WHERE id = ?", valores)
    conn.commit()

    row = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    conn.close()
    return dict(row)

@app.patch("/produtos/{produto_id}/movimentar", tags=["Estoque"])
def movimentar_estoque(produto_id: int, mov: MovimentacaoEstoque):
    """Registra entrada ou saída de estoque de um produto"""
    if mov.tipo not in ["entrada", "saida"]:
        raise HTTPException(status_code=400, detail="Tipo deve ser 'entrada' ou 'saida'")

    conn = get_db()
    produto = conn.execute(
        "SELECT * FROM produtos WHERE id = ?", (produto_id,)
    ).fetchone()
    if not produto:
        conn.close()
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    if mov.tipo == "saida" and produto["quantidade"] < mov.quantidade:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"Estoque insuficiente. Disponível: {produto['quantidade']}"
        )

    nova_quantidade = (
        produto["quantidade"] + mov.quantidade
        if mov.tipo == "entrada"
        else produto["quantidade"] - mov.quantidade
    )

    conn.execute(
        "UPDATE produtos SET quantidade = ? WHERE id = ?",
        (nova_quantidade, produto_id)
    )
    conn.commit()
    row = conn.execute("SELECT * FROM produtos WHERE id = ?", (produto_id,)).fetchone()
    conn.close()

    return {
        "mensagem": f"{mov.tipo.capitalize()} registrada com sucesso",
        "produto": dict(row),
        "movimentacao": {
            "tipo": mov.tipo,
            "quantidade": mov.quantidade,
            "motivo": mov.motivo,
            "quantidade_anterior": produto["quantidade"],
            "quantidade_atual": nova_quantidade
        }
    }

@app.delete("/produtos/{produto_id}", tags=["Produtos"])
def deletar_produto(produto_id: int):
    """Remove um produto do estoque"""
    conn = get_db()
    produto = conn.execute(
        "SELECT * FROM produtos WHERE id = ?", (produto_id,)
    ).fetchone()
    if not produto:
        conn.close()
        raise HTTPException(status_code=404, detail="Produto não encontrado")

    conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))
    conn.commit()
    conn.close()
    return {"mensagem": f"Produto '{produto['nome']}' removido com sucesso"}

@app.get("/categorias", tags=["Geral"])
def listar_categorias():
    """Lista todas as categorias cadastradas"""
    conn = get_db()
    rows = conn.execute(
        "SELECT DISTINCT categoria, COUNT(*) as total FROM produtos GROUP BY categoria ORDER BY categoria"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/resumo", tags=["Geral"])
def resumo_estoque():
    """Retorna um resumo geral do estoque"""
    conn = get_db()
    total_produtos = conn.execute("SELECT COUNT(*) as total FROM produtos").fetchone()["total"]
    total_itens = conn.execute("SELECT SUM(quantidade) as total FROM produtos").fetchone()["total"] or 0
    estoque_baixo = conn.execute(
        "SELECT COUNT(*) as total FROM produtos WHERE quantidade <= quantidade_minima"
    ).fetchone()["total"]
    valor_total = conn.execute(
        "SELECT SUM(quantidade * preco) as total FROM produtos WHERE preco IS NOT NULL"
    ).fetchone()["total"] or 0
    conn.close()

    return {
        "total_produtos": total_produtos,
        "total_itens_em_estoque": total_itens,
        "produtos_com_estoque_baixo": estoque_baixo,
        "valor_total_estoque": round(valor_total, 2)
    }
