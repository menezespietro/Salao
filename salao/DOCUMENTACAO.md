# Documentação — Sistema de Salão de Cabeleireiro

## 1. Requisitos Funcionais
- **RF01** Cadastro de usuário (nome, e-mail, senha forte).
- **RF02** Login e logout; telas internas só para autenticados.
- **RF03** CRUD de Clientes (nome, CPF, e-mail, telefone).
- **RF04** CRUD de Serviços (nome, preço, duração em minutos).
- **RF05** CRUD de Agendamentos (cliente, serviço, data/hora).
- **RF06** CRUD de Usuários, restrito ao administrador (senha opcional na edição).
- **RF07** Painel inicial com total de registros por módulo.
- **RF08** Perfis de acesso: Administrador (gerencia também os usuários) e Usuário comum.

## 2. Requisitos Não Funcionais
- **RNF01** Back-end em Python 3 + Flask; front-end em HTML, CSS e JavaScript.
- **RNF02** Banco SQLite (`salao.db`), com chaves estrangeiras ativadas (`PRAGMA foreign_keys = ON`).
- **RNF03** Senhas armazenadas apenas como hash (`werkzeug.security`, scrypt).
- **RNF04** Máscaras de CPF e telefone e mensagens de sucesso/erro na interface.
- **RNF05** Código versionado no GitHub; execução local conforme o README.

## 3. Regras de Negócio
- **RN01** Rotas internas exigem sessão ativa; caso contrário, redireciona ao login.
- **RN02** Senha forte: mínimo 8 caracteres, com maiúscula, minúscula e número/símbolo.
- **RN03** Nenhum campo obrigatório pode ficar vazio (validado no front-end e no back-end).
- **RN04** CPF validado pelo cálculo dos dígitos verificadores (rejeita 111.111.111-11).
- **RN05** E-mail e telefone (10 ou 11 dígitos, DDD válido) validados antes de gravar.
- **RN06** CPF e e-mail de clientes, e-mail de usuários e nome de serviços não podem se repetir (checagem no back-end + `UNIQUE` no banco).
- **RN07** Preço e duração devem ser maiores que zero.
- **RN08** Cliente ou serviço com agendamentos não pode ser excluído (FK).
- **RN09** O usuário logado não pode excluir a si mesmo.
- **RN10** O módulo Usuários é restrito ao perfil Administrador; o cadastro público sempre cria o perfil Usuário.
- **RN11** Um administrador padrão é criado automaticamente (admin@salao.com); o administrador não pode remover o próprio perfil.

## 4. Diagrama de Caso de Uso
```mermaid
flowchart LR
  U["👤 Usuário"]
  AD["🛠 Administrador"]
  subgraph Sistema
    C((Cadastrar-se))
    L((Fazer Login))
    GC((Gerenciar Clientes))
    GS((Gerenciar Serviços))
    GA((Gerenciar Agendamentos))
    GU((Gerenciar Usuários))
  end
  U --> C
  U --> L
  U --> GC
  U --> GS
  U --> GA
  AD --> GU
  AD -->|"é um"| U
  GC -. "«include»" .-> L
  GS -. "«include»" .-> L
  GA -. "«include»" .-> L
  GU -. "«include»" .-> L
```

## 5. DER
```mermaid
erDiagram
  USUARIOS {
    INTEGER id PK
    TEXT nome
    TEXT email UK
    TEXT senha_hash
    TEXT perfil "usuario ou admin"
    TEXT criado_em
  }
  CLIENTES {
    INTEGER id PK
    TEXT nome
    TEXT cpf UK
    TEXT email UK
    TEXT telefone
  }
  SERVICOS {
    INTEGER id PK
    TEXT nome UK
    REAL preco
    INTEGER duracao_min
  }
  AGENDAMENTOS {
    INTEGER id PK
    INTEGER cliente_id FK
    INTEGER servico_id FK
    TEXT data_hora
  }
  CLIENTES ||--o{ AGENDAMENTOS : "possui"
  SERVICOS ||--o{ AGENDAMENTOS : "é realizado em"
```

## 6. Fluxograma — validação e gravação de um cadastro
```mermaid
flowchart TD
  A([Início]) --> B{Usuário logado?}
  B -- Não --> B1[Redireciona ao login] --> Z([Fim])
  B -- Sim --> C[Envia formulário]
  C --> D{Campos obrigatórios preenchidos?}
  D -- Não --> E[Mostra erro] --> Z
  D -- Sim --> F{CPF, e-mail e telefone válidos?}
  F -- Não --> E
  F -- Sim --> G{CPF/e-mail já existe?}
  G -- Sim --> E
  G -- Não --> H[Grava no SQLite]
  H --> I{Banco aceitou? UNIQUE/FK}
  I -- Não --> E
  I -- Sim --> J[Mensagem de sucesso] --> Z
```
