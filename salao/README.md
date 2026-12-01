# Sistema de Salão de Cabeleireiro

Aplicação web (Flask + SQLite) com login, CRUD de Usuários, Clientes, Serviços e Agendamentos.

## Como executar
```bash
python -m venv venv
venv\Scripts\activate        # Windows  (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```
Acesse http://127.0.0.1:5000 (o banco `salao.db` é criado automaticamente a partir de `schema.sql`).

**Administrador padrão:** `admin@salao.com` / `Admin@123`. Troque a senha depois do primeiro acesso (Usuários → Editar). O botão **Cadastre-se** cria usuários comuns.

## Estrutura
- `app.py` — rotas, sessões, regras de negócio, gravação no banco
- `validacoes.py` — CPF (dígitos verificadores), e-mail, telefone, senha forte
- `schema.sql` — tabelas, PK, FK, UNIQUE
- `templates/` e `static/` — front-end (HTML, CSS, JS com máscaras e validação)
- `DOCUMENTACAO.md` — RF, RNF, RN, caso de uso, DER e fluxograma
