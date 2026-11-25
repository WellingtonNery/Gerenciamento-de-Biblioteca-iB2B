# Gerenciamento de Biblioteca iB2B

Sistema de cadastro, reserva, empréstimo, renovação e devolução de livros, implementado com padrões de projeto GoF.
Trabalho prático de **Modelagem de Sistemas Computacionais** (PUCPR, Prof. Edson Emílio Scalabrin, Turma A, 2S/2026), continuação do Trabalho 02 e da lista "Problemas de aplicação dos padrões GoF".

> **Status:** os dez requisitos estão implementados e cobertos por testes (94 passando; 3 de integração MySQL opcionais). Diagramas UML de referência gerados do código em `docs/uml/`. Pendências: modelos no Astah (.asta) e validação da família MySQL na máquina da equipe (ver [Status dos requisitos](#status-dos-requisitos)).

## Sumário

1. [Equipe](#equipe)
2. [Visão geral](#visão-geral)
3. [Requisitos e padrões GoF](#requisitos-e-padrões-gof)
4. [Status dos requisitos](#status-dos-requisitos)
5. [Arquitetura](#arquitetura)
6. [Estrutura do repositório](#estrutura-do-repositório)
7. [Premissas do domínio](#premissas-do-domínio)
8. [Como executar](#como-executar)
9. [Testes](#testes)
10. [Documentação e modelos UML](#documentação-e-modelos-uml)
11. [Uso de LLMs](#uso-de-llms)
12. [Prazos](#prazos)
13. [Referências](#referências)

## Equipe

| Integrante | Matrícula |
|---|---|
| Wellington Nery Gonçalves da Costa | _a preencher_ |
| João Pedro Muller Spielmann | _a preencher_ |

Equipe de até 4 integrantes.

## Visão geral

A empresa iB2B utiliza um sistema desenvolvido pela BCC2022. Os componentes **Acadêmico, RH, Biblioteca e Financeiro** comunicam-se por interfaces; o banco é externo. Este projeto implementa o componente de biblioteca e sua integração com o financeiro, preservando os tratadores, a delegação e os pontos internos de acesso **Acervo**, **Relacionamento** e **Movimentacao** definidos no Trabalho 02.

Funcionalidades cobertas:

- Cadastro de livros, pessoas, estudantes e atendentes.
- Reserva, empréstimo, renovação e devolução de livros, com inspeção posterior.
- Cálculo de multa por atraso, com políticas configuráveis.
- Cobrança e quitação junto a dois bancos com APIs incompatíveis (simulados).
- Consulta ao acervo com medição e cache opcionais.
- Organização hierárquica do acervo (unidades, seções e subseções).

## Requisitos e padrões GoF

Cada requisito aplica um padrão na situação para a qual foi proposto. Cada um é comprovado por um cenário de verificação automatizado.

| Nº | Situação | Padrão | Cenário de verificação |
|---|---|---|---|
| 1 | Ciclo de vida do livro | **State** | A terceira renovação é recusada sem alterar o vencimento; um livro devolvido e ainda não inspecionado não pode ser reservado. |
| 2 | Políticas de cálculo de multa | **Strategy** | Com 5 dias de atraso: R$ 5,00 (original) e R$ 3,00 (tolerância); sem atraso: zero. |
| 3 | Integração com bancos incompatíveis | **Adapter** | A mesma cobrança de R$ 7,00 gera 700 centavos no banco A e 7,00 no banco B; notificação repetida não gera segunda quitação. |
| 4 | Entrada única para as operações de circulação | **Facade** | A efetivação de empréstimo valida a reserva, remove a reserva ativa, cria o empréstimo e atualiza o livro, sem expor coleções à interface. |
| 5 | Reações independentes à devolução | **Observer** | Devolução atrasada alimenta inspeção, multa e indicadores; devolução no prazo não gera multa; o livro permanece DEVOLVIDO até a inspeção. |
| 6 | Solicitações de circulação como objetos | **Command** | Renovação executada duas vezes com o mesmo identificador soma apenas 30 dias; solicitações distintas seguem sujeitas ao limite de duas renovações. |
| 7 | Rotina comum para cadastros | **Template Method** | Estudante duplicado retorna o cadastro existente; estudante com CPF não cadastrado falha antes de qualquer gravação. |
| 8 | Famílias compatíveis de acesso aos dados | **Abstract Factory** | Perfil de teste fornece apenas objetos em memória; perfil de produção fornece repositórios MySQL com a mesma unidade de trabalho. |
| 9 | Serviço de consulta com recursos opcionais | **Decorator** | A segunda consulta usa o cache e ainda gera medição; resultado antigo do cache nunca autoriza reserva de livro que deixou de estar LIVRE. |
| 10 | Organização hierárquica do acervo | **Composite** | Unidade com duas seções (3 e 2 livros) informa 5; mover um livro entre seções não altera id, estado nem empréstimo. |

### Resumo de decisões por padrão

Baseado na proposta de solução (ver [Referências](#referências)); alternativas justificadas são aceitas pelos critérios de avaliação.

- **State:** uma classe por estado (LIVRE, RESERVADO, EMPRESTADO, RENOVADO, DEVOLVIDO, REPARANDO, INCINERADO); eventos não aceitos pelo estado são recusados sem alterar o livro. A guarda de renovação (`numRenovacoes < 2`) é avaliada antes de qualquer alteração.
- **Strategy:** `PoliticaDeMulta` com três implementações; a política vigente vem da configuração administrativa. A multa grava o valor e a política aplicada na emissão e não é recalculada depois.
- **Adapter:** o Financeiro depende apenas de um contrato institucional de cobrança; cada banco tem seu adaptador, que converte valores, documentos, identificadores, situações e notificações. A idempotência da quitação fica no serviço de quitação.
- **Facade:** `iCirculacao` coordena Relacionamento, Movimentacao, Acervo e Livro em operações transacionais, devolvendo comprovantes (DTOs). A efetivação valida a reserva, remove a reserva ativa, registra o tomador e cria o empréstimo. Os tratadores delegam a ela; a data de "hoje" vem de um relógio injetado.
- **Observer:** o evento de devolução carrega vencimento, data de devolução, estudante e seu e-mail, e é publicado após a confirmação. A falha de um ouvinte não afeta os demais nem desfaz a devolução; fica em uma fila que pode ser reprocessada.
- **Command:** solicitações com identificador, autor e instante de criação; o executor garante, por registro com chave única, que o mesmo identificador não execute duas vezes. Não há operação de desfazer.
- **Template Method:** método-modelo de inclusão não sobrescrevível, na ordem: buscar existente, validar, verificar pré-requisitos (gancho), criar, armazenar e apresentar. Livro, Pessoa, Membro (papel de Estudante) e Atendente implementam os passos variáveis (`iLivro`, `iPessoa`, `iEstudante`, `iAtendente`); Membro e Atendente usam o gancho para exigir a Pessoa.
- **Abstract Factory:** uma fábrica por família (memória e relacional), escolhida uma única vez pelo perfil de execução. O Oracle permanece como réplica e não recebe escritas da aplicação.
- **Decorator:** contrato de consulta, implementação original inalterada e decoradores de medição e cache combináveis. O cache guarda apenas metadados; a reserva sempre consulta o estado atual do Livro.
- **Composite:** grupos e itens respondem às mesmas operações de contagem e listagem. O grupo recusa ciclos, componentes que já têm pai e livros (pelo id) que já estão em outro grupo da árvore.

## Status dos requisitos

| Nº | Padrão | Implementação | Teste | UML |
|---|---|---|---|---|
| 1 | State | Concluída | `test_R01` (7) | Referência gerada; Astah pendente |
| 2 | Strategy | Concluída | `test_R02` (7) | Referência gerada; Astah pendente |
| 3 | Adapter | Concluída | `test_R03` (5) | Referência gerada; Astah pendente |
| 4 | Facade | Concluída | `test_R04` (7) | Referência gerada; Astah pendente |
| 5 | Observer | Concluída | `test_R05` (7) | Referência gerada; Astah pendente |
| 6 | Command | Concluída | `test_R06` (4) | Referência gerada; Astah pendente |
| 7 | Template Method | Concluída | `test_R07` (9) | Referência gerada; Astah pendente |
| 8 | Abstract Factory | Concluída | `test_R08` (10) + MySQL opcional (3) | Referência gerada; Astah pendente |
| 9 | Decorator | Concluída | `test_R09` (7) | Referência gerada; Astah pendente |
| 10 | Composite | Concluída | `test_R10` (10) | Referência gerada; Astah pendente |

Além dos cenários por requisito: 4 testes de fundações, 14 da API web, 3 de arquitetura (regras de dependência entre pacotes) e 3 de integração MySQL (opcionais, ver [Testes](#testes)). A tabela de rastreabilidade completa (requisito, padrão, classes de cada papel e teste) está em [`docs/rastreabilidade.md`](docs/rastreabilidade.md); o plano de engenharia, em [`docs/planejamento.md`](docs/planejamento.md).

## Arquitetura

A interface chama apenas os tratadores e não contém regras de domínio. Direção das dependências:

```
web -> tratadores (circulação, cadastro, consulta, administração) -> fachada / cadastros / consulta -> domínio
                                                                      \-> persistência (contratos do R8)
```

- **Persistência:** duas famílias, criadas pela fábrica do requisito 8: em memória (testes) e relacional MySQL (produção). O perfil de execução (`TESTE` ou `PRODUCAO`) é escolhido uma única vez na inicialização; perfil ausente ou desconhecido interrompe a inicialização.
- **Bancos A e B:** simulados por classes que imitam as APIs incompatíveis; o adaptador realiza a conversão.
- **Falhas:** exceções de domínio são convertidas em resultado de recusa pelos tratadores; operações transacionais desfazem todas as escritas se um passo falhar, sem mascarar o erro original. O código HTTP vem do tipo da recusa (registro inexistente 404, regra 409, falha técnica 500), nunca do texto da mensagem.
- **Configuração:** perfil, banco e parâmetros da consulta são validados na partida; valor inválido interrompe a aplicação.
- **Administração:** as rotas `/admin/*` exigem o cabeçalho `X-Admin-Token` quando `ADMIN_TOKEN` está definido.
- **Dependências entre pacotes:** o domínio não importa nenhum outro pacote do sistema; a circulação não depende do financeiro (o ouvinte da multa mora no financeiro). Essas regras são verificadas por `tests/test_arquitetura.py`.

## Estrutura do repositório

```
Gerenciamento de Biblioteca iB2B/
├── biblioteca/
│   ├── web/                  # interface; chama apenas tratadores
│   ├── administracao/        # tratador: política de multa, relógio da demonstração, reprocessar reações
│   ├── cadastros/            # Template Method + tratador de cadastro
│   ├── circulacao/
│   │   ├── fachada.py        # ICirculacao, ServicoDeCirculacao (Facade)
│   │   ├── relogio.py        # relógio da circulação (data de "hoje" injetável)
│   │   ├── comprovantes.py   # DTOs da fronteira
│   │   ├── tratadores/       # TratadorDeEmprestimo (f1 a f4), TratadorDeDevolucao (f5, f6)
│   │   ├── eventos/          # Observer: evento, publicador, ouvintes
│   │   └── solicitacoes/     # Command: base, concretas, registro (memória e MySQL), executor
│   ├── dominio/
│   │   ├── modelos.py        # Livro (Context do State), Pessoa, Membro, Atendente, Emprestimo
│   │   ├── estados/          # State: base (contrato) e concretos (7 estados)
│   │   └── organizacao/      # Composite: componentes e organizador
│   ├── consulta/             # Decorator: contrato, básica, decoradores, montador, tratador
│   ├── financeiro/
│   │   ├── multa/            # Strategy: políticas, seleção, serviço; ouvinte da multa (R5)
│   │   ├── bancos/           # Adapter: contratos, APIs simuladas, adaptadores
│   │   └── quitacao.py       # quitação idempotente
│   └── persistencia/         # Abstract Factory: contratos, configurador,
│                             # famílias memória e MySQL, schema.sql
├── tests/                    # um teste por cenário de verificação
├── docs/
│   ├── uml/                  # UML de referência (PDF + fontes Mermaid); modelos Astah
│   ├── planejamento.md       # plano de engenharia (arquitetura, sprints, riscos)
│   └── rastreabilidade.md
├── conftest.py               # permite ao pytest importar o pacote biblioteca
├── .env.example
├── README.md
├── REGISTRO_LLM.md
├── requirements.txt
└── run.py
```

As entidades ficam em `biblioteca/dominio/modelos.py`; os papéis `Acervo`, `Relacionamento` e `Movimentacao` do Trabalho 02 são exercidos pelos repositórios da persistência (decisão registrada em `docs/rastreabilidade.md` e no `REGISTRO_LLM.md`).

## Premissas do domínio

Conforme a lista de problemas:

- **Renovação:** guarda `numRenovacoes < 2` (no máximo duas renovações), cada uma com +30 dias sobre o vencimento atual.
- **Devolução:** conduz o livro a DEVOLVIDO antes da inspeção.
- **Laudo irrecuperável:** o evento `registrarLaudoIrrecuperavel()` leva REPARANDO a INCINERADO.
- **Livro** guarda vencimento, número de renovações, reserva ativa (reservante) e tomador do ciclo atual.
- **Movimentacao** guarda reservas, empréstimos e devoluções em associações distintas.
- **Multa:** dias corridos de atraso; valores monetários com precisão decimal (nunca ponto flutuante).

## Como executar

**Pré-requisitos:** Python 3.11+; MySQL 8.0.19 ou mais novo apenas para o perfil de produção.

```bash
# 1. criar e ativar o ambiente virtual
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Linux/macOS

# 2. instalar dependências
pip install -r requirements.txt

# 3. configurar o ambiente (perfil de produção)
mysql -u root -p < biblioteca/persistencia/schema.sql      # cmd
# PowerShell: Get-Content biblioteca\persistencia\schema.sql | mysql -u root -p
cp .env.example .env          # preencher PERFIL, DB_*, BANCO e, se quiser, ADMIN_TOKEN

# 4. iniciar a aplicação (página de demonstração em http://127.0.0.1:5000)
python run.py
```

O perfil de testes não exige banco de dados: `PERFIL=TESTE` em `.env` (ou no ambiente) sobe a aplicação com a família em memória, o plano B da demonstração.

Se uma versão anterior do schema já tiver sido criada, rode `DROP DATABASE biblioteca;` antes de executar o `schema.sql` de novo (há tabelas e colunas novas: `pessoas`, `atendentes`, `livros.tomador_id`).

**Devolução atrasada na demonstração:** na seção Administração da página, "Avançar o relógio" adianta a data usada pela circulação (63 dias = 30 do empréstimo + 30 de uma renovação + 3 de atraso). Nenhuma regra muda, só a data que entra nelas; "Voltar o relógio ao normal" desfaz.

## Testes

Um teste automatizado por cenário de verificação, com nome que identifica o requisito (por exemplo, `test_R01_terceira_renovacao_recusada`).

```bash
pytest
```

Os testes rodam inteiros na família em memória (94 testes), inclusive a família MySQL com um conector simulado, que comprova que os repositórios de produção compartilham a mesma unidade de trabalho. A integração com o MySQL real é opcional e explícita:

```bash
# com o schema criado e o .env preenchido
set IB2B_TESTAR_MYSQL=1       # Windows (PowerShell: $env:IB2B_TESTAR_MYSQL="1")
pytest tests/test_mysql_opcional.py
```

Os dez cenários devem passar na demonstração.

## Documentação e modelos UML

Entregáveis em `docs/`:

- `docs/uml/uml-referencia.pdf`: diagramas gerados a partir do código (máquina de estados de `Livro`, classes de cada padrão e sequência de cada cenário), com as fontes Mermaid em `docs/uml/fontes/`.
- Modelos no Astah (`.asta`) e exportados em PDF: a atualizar pela equipe a partir dos diagramas de referência.
- Tabela de rastreabilidade em `docs/rastreabilidade.md`.

O código deve corresponder aos modelos UML, incluindo a máquina de estados.

## Uso de LLMs

O uso de LLM foi uma exigência do professor: em sala, ele orientou explicitamente que o sistema fosse implementado com o apoio de uma LLM (vibecoding), a partir dos modelos UML produzidos pela equipe ao longo do semestre. O enunciado complementa a orientação: o uso é livre, mas a responsabilidade é da equipe, e todo código deve ser explicável por qualquer integrante na arguição individual.

| Ferramenta e modelo | Partes do sistema | Finalidade |
|---|---|---|
| Claude (Anthropic), via claude.ai | Planejamento, implementação dos 10 padrões, testes, documentação | Vibecoding a partir dos PDFs do enunciado e das soluções; cada sprint revisada e validada pela equipe |

O resumo dos pedidos feitos ao modelo e do que foi aceito, corrigido ou descartado está em [`REGISTRO_LLM.md`](REGISTRO_LLM.md).

## Prazos

| Marco | Data |
|---|---|
| Entrega do repositório | 27/11/2026, 09h40 |
| Demonstração (5 minutos por equipe) | 27/11/2026 |

Demonstração: execução dos dez testes, fluxo completo pela interface (reserva, empréstimo, renovação, devolução atrasada e multa), arguição individual e alteração ao vivo.

## Referências

- Trabalho: *Implementação do sistema de empréstimo de livros com padrões GoF*. Prof. Edson Emílio Scalabrin, PUCPR, 2S/2026.
- *Soluções dos problemas de aplicação dos padrões GoF*: sistema de empréstimo de livros, dez situações derivadas do Trabalho 02.
- Gamma, E.; Helm, R.; Johnson, R.; Vlissides, J. *Design Patterns: Elements of Reusable Object-Oriented Software*. Addison-Wesley, 1994.