"""Sistema de Salão de Cabeleireiro — Flask + SQLite."""
import math
import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import validacoes as v

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("SALAO_DB", os.path.join(BASE, "salao.db"))
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-troque-esta-chave")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@salao.com")
ADMIN_SENHA = os.environ.get("ADMIN_SENHA", "Admin@123")


# ---------- Banco de dados ----------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")  # ativa as chaves estrangeiras
    return g.db


@app.teardown_appcontext
def fechar_db(_):
    conexao = g.pop("db", None)
    if conexao:
        conexao.close()


def init_db():
    with sqlite3.connect(DB) as c:
        c.executescript(open(os.path.join(BASE, "schema.sql"), encoding="utf-8").read())
        cols = [r[1] for r in c.execute("PRAGMA table_info(usuarios)")]
        if "perfil" not in cols:  # banco criado antes dos perfis
            c.execute("ALTER TABLE usuarios ADD COLUMN perfil TEXT NOT NULL DEFAULT 'usuario'")
        if not c.execute("SELECT 1 FROM usuarios WHERE perfil = 'admin'").fetchone():
            c.execute("INSERT OR IGNORE INTO usuarios (nome, email, senha_hash, perfil) VALUES (?, ?, ?, 'admin')",
                      ("Administrador", ADMIN_EMAIL, generate_password_hash(ADMIN_SENHA)))


# ---------- Autenticação ----------
def login_required(f):
    @wraps(f)
    def interna(*a, **k):
        if "user_id" not in session:
            flash("Faça login para acessar o sistema.", "erro")
            return redirect(url_for("login"))
        return f(*a, **k)
    return interna


# ---------- Regras de cada módulo ----------
def val_usuario(d, id):
    e = []
    if len(d["nome"]) < 3: e.append("Nome deve ter ao menos 3 caracteres.")
    if not v.email_valido(d["email"]): e.append("E-mail inválido.")
    if d["perfil"] not in ("usuario", "admin"): e.append("Perfil inválido.")
    if id and id == session.get("user_id") and d["perfil"] != "admin":
        e.append("Você não pode remover o seu próprio perfil de administrador.")
    if d["senha"]: e += v.senha_forte(d["senha"])
    return e


def norm_usuario(d):
    r = {"nome": d["nome"], "email": d["email"].lower(), "perfil": d["perfil"]}
    if d["senha"]:  # senha NUNCA é gravada em texto puro: só o hash
        r["senha_hash"] = generate_password_hash(d["senha"])
    return r


def val_cliente(d, id):
    e = []
    if not v.cpf_valido(d["cpf"]): e.append("CPF inválido.")
    if not v.email_valido(d["email"]): e.append("E-mail inválido.")
    if not v.telefone_valido(d["telefone"]): e.append("Telefone inválido.")
    return e


def norm_cliente(d):
    return {"nome": d["nome"], "cpf": v.so_digitos(d["cpf"]),
            "email": d["email"].lower(), "telefone": v.so_digitos(d["telefone"])}


def val_servico(d, id):
    e = []
    try:
        preco = float(d["preco"].replace(",", "."))
        if not math.isfinite(preco) or preco <= 0: raise ValueError
    except ValueError:
        e.append("Preço deve ser um número maior que zero.")
    if not (d["duracao_min"].isascii() and d["duracao_min"].isdigit()) or int(d["duracao_min"]) <= 0:
        e.append("Duração deve ser um número inteiro de minutos maior que zero.")
    return e


def norm_servico(d):
    return {"nome": d["nome"], "preco": float(d["preco"].replace(",", ".")),
            "duracao_min": int(d["duracao_min"])}


def val_agend(d, id):
    e = []
    if not (d["cliente_id"].isascii() and d["cliente_id"].isdigit() and d["servico_id"].isascii() and d["servico_id"].isdigit()):
        return ["Cliente e serviço inválidos."]
    if not db().execute("SELECT 1 FROM clientes WHERE id=?", (d["cliente_id"],)).fetchone():
        e.append("Cliente inexistente.")
    if not db().execute("SELECT 1 FROM servicos WHERE id=?", (d["servico_id"],)).fetchone():
        e.append("Serviço inexistente.")
    try:
        datetime.strptime(d["data_hora"], "%Y-%m-%dT%H:%M")
    except ValueError:
        e.append("Data/hora inválida.")
    return e


def norm_agend(d):
    return {"cliente_id": int(d["cliente_id"]), "servico_id": int(d["servico_id"]),
            "data_hora": d["data_hora"]}


# campos: (nome_do_input, rótulo, tipo_html) — todos obrigatórios
MODULOS = {
    "clientes": dict(
        titulo="Clientes", icone="🧔", tabela="clientes",
        campos=[("nome", "Nome", "text"), ("cpf", "CPF", "text"),
                ("email", "E-mail", "email"), ("telefone", "Telefone", "text")],
        colunas=[("nome", "Nome"), ("cpf", "CPF"), ("email", "E-mail"), ("telefone", "Telefone")],
        sql="SELECT * FROM clientes ORDER BY nome",
        unicos=[("cpf", "CPF"), ("email", "E-mail")],
        validar=val_cliente, normalizar=norm_cliente),
    "servicos": dict(
        titulo="Serviços", icone="✂️", tabela="servicos",
        campos=[("nome", "Nome do serviço", "text"), ("preco", "Preço (R$)", "number"),
                ("duracao_min", "Duração (minutos)", "number")],
        colunas=[("nome", "Serviço"), ("preco", "Preço"), ("duracao_min", "Duração (min)")],
        sql="SELECT * FROM servicos ORDER BY nome",
        unicos=[("nome", "Serviço")],
        validar=val_servico, normalizar=norm_servico),
    "agendamentos": dict(
        titulo="Agendamentos", icone="📅", tabela="agendamentos",
        campos=[("cliente_id", "Cliente", "select"), ("servico_id", "Serviço", "select"),
                ("data_hora", "Data e hora", "datetime-local")],
        colunas=[("cliente", "Cliente"), ("servico", "Serviço"), ("data_hora", "Data/Hora")],
        sql="""SELECT a.id, c.nome AS cliente, s.nome AS servico, a.data_hora
               FROM agendamentos a JOIN clientes c ON c.id = a.cliente_id
               JOIN servicos s ON s.id = a.servico_id ORDER BY a.data_hora""",
        unicos=[], validar=val_agend, normalizar=norm_agend),
    "usuarios": dict(
        titulo="Usuários", icone="🔑", tabela="usuarios",
        campos=[("nome", "Nome", "text"), ("email", "E-mail", "email"),
                ("perfil", "Perfil", "select"), ("senha", "Senha", "password")],
        colunas=[("nome", "Nome"), ("email", "E-mail"), ("perfil", "Perfil")],
        sql="SELECT id, nome, email, perfil FROM usuarios ORDER BY nome",
        unicos=[("email", "E-mail")], validar=val_usuario, normalizar=norm_usuario),
}
FONTES = {"cliente_id": "SELECT id, nome FROM clientes ORDER BY nome",
          "servico_id": "SELECT id, nome FROM servicos ORDER BY nome",
          "perfil": [{"id": "usuario", "nome": "Usuário"}, {"id": "admin", "nome": "Administrador"}]}


@app.context_processor
def contexto():
    return {"modulos": MODULOS}


@app.template_filter("fmt")
def fmt(valor, chave):
    if valor is None: return ""
    if chave == "cpf" and len(valor) == 11:
        return f"{valor[:3]}.{valor[3:6]}.{valor[6:9]}-{valor[9:]}"
    if chave == "telefone":
        return f"({valor[:2]}) {valor[2:-4]}-{valor[-4:]}"
    if chave == "perfil": return "Administrador" if valor == "admin" else "Usuário"
    if chave == "preco": return f"R$ {valor:.2f}".replace(".", ",")
    if chave == "data_hora":
        return datetime.strptime(valor, "%Y-%m-%dT%H:%M").strftime("%d/%m/%Y %H:%M")
    return valor


# ---------- Lógica comum (validação + duplicidade + gravação) ----------
def get_mod(nome):
    m = MODULOS.get(nome)
    if not m: abort(404)
    if nome == "usuarios" and session.get("perfil") != "admin":
        abort(403)  # módulo de usuários: somente administrador
    return m


def coletar(m):
    return {c[0]: request.form.get(c[0], "").strip() for c in m["campos"]}


def validar(m, d, id):
    erros = []
    for nome, label, tipo in m["campos"]:  # obrigatoriedade (back-end)
        if not d[nome] and not (tipo == "password" and id):  # senha opcional ao editar
            erros.append(f"{label} é obrigatório.")
    return erros or m["validar"](d, id)


def processar(m, d, id=None):
    """Retorna lista de erros; lista vazia = gravado com sucesso."""
    erros = validar(m, d, id)
    if erros: return erros
    vals = m["normalizar"](d)
    for col, label in m["unicos"]:  # bloqueio de duplicidade (lógica)
        if db().execute(f"SELECT 1 FROM {m['tabela']} WHERE {col}=? AND id != ?",
                        (vals[col], id or 0)).fetchone():
            erros.append(f"{label} já cadastrado.")
    if erros: return erros
    try:
        if id:
            sets = ", ".join(f"{c}=?" for c in vals)
            db().execute(f"UPDATE {m['tabela']} SET {sets} WHERE id=?", (*vals.values(), id))
        else:
            cols = ", ".join(vals)
            db().execute(f"INSERT INTO {m['tabela']} ({cols}) VALUES ({', '.join('?' * len(vals))})",
                         tuple(vals.values()))
        db().commit()
    except sqlite3.IntegrityError:  # UNIQUE / FK do banco (segunda barreira)
        db().rollback()
        return ["Registro duplicado ou inválido (bloqueado pelo banco de dados)."]
    return []


# ---------- Rotas: autenticação ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        u = db().execute("SELECT * FROM usuarios WHERE email=?", (email,)).fetchone()
        if u and check_password_hash(u["senha_hash"], senha):
            session.clear()
            session["user_id"], session["nome"], session["perfil"] = u["id"], u["nome"], u["perfil"]
            return redirect(url_for("home"))
        flash("E-mail ou senha inválidos.", "erro")
    return render_template("login.html")


@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    m = MODULOS["usuarios"]
    dados = {}
    if request.method == "POST":
        dados = coletar(m)
        dados["perfil"] = "usuario"  # cadastro público nunca cria administrador
        erros = processar(m, dados)
        if not erros:
            flash("Cadastro realizado! Faça login.", "ok")
            return redirect(url_for("login"))
        for e in erros: flash(e, "erro")
    return render_template("cadastro.html", dados=dados)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- Rotas: sistema interno (todas protegidas) ----------
@app.route("/")
@login_required
def home():
    totais = {k: db().execute(f"SELECT COUNT(*) FROM {m['tabela']}").fetchone()[0]
              for k, m in MODULOS.items()}
    return render_template("home.html", totais=totais)


@app.route("/<modulo>")
@login_required
def listar(modulo):
    m = get_mod(modulo)
    return render_template("lista.html", m=m, modulo=modulo, linhas=db().execute(m["sql"]).fetchall())


@app.route("/<modulo>/novo", methods=["GET", "POST"], defaults={"id": None})
@app.route("/<modulo>/<int:id>/editar", methods=["GET", "POST"])
@login_required
def form(modulo, id):
    m = get_mod(modulo)
    atual = db().execute(f"SELECT * FROM {m['tabela']} WHERE id=?", (id,)).fetchone() if id else None
    if id and not atual: abort(404)
    dados = dict(atual) if atual else {}
    if modulo == "usuarios": dados.setdefault("perfil", "usuario")
    if request.method == "POST":
        dados = coletar(m)
        erros = processar(m, dados, id)
        if not erros:
            flash("Registro salvo com sucesso!", "ok")
            return redirect(url_for("listar", modulo=modulo))
        for e in erros: flash(e, "erro")
    opcoes = {c[0]: FONTES[c[0]] if isinstance(FONTES[c[0]], list) else db().execute(FONTES[c[0]]).fetchall()
              for c in m["campos"] if c[2] == "select"}
    return render_template("form.html", m=m, modulo=modulo, dados=dados, opcoes=opcoes, id=id)


@app.route("/<modulo>/<int:id>/excluir", methods=["POST"])
@login_required
def excluir(modulo, id):
    m = get_mod(modulo)
    if modulo == "usuarios" and id == session["user_id"]:
        flash("Você não pode excluir o usuário logado.", "erro")
    else:
        try:
            db().execute(f"DELETE FROM {m['tabela']} WHERE id=?", (id,))
            db().commit()
            flash("Registro excluído.", "ok")
        except sqlite3.IntegrityError:
            flash("Não é possível excluir: há agendamentos vinculados.", "erro")
    return redirect(url_for("listar", modulo=modulo))


@app.errorhandler(403)
def proibido(_):
    flash("Acesso restrito a administradores.", "erro")
    return redirect(url_for("home"))


init_db()
if __name__ == "__main__":
    app.run(debug=True)
