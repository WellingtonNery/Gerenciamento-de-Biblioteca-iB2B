# Registro de uso de LLM

Exigido pelo enunciado: registro dos pedidos feitos ao modelo e do que foi aceito, corrigido ou descartado. Também serve como diário detalhado de tudo que o assistente produziu no projeto.

Formato de cada entrada: data, ferramenta, pedido, o que foi produzido (arquivo por arquivo), validação e decisões.

---

## 15/11/2026, Claude (claude.ai), sessão com Wellington

### Pedido 1: visão geral do trabalho e plano em sprints

**Pedido:** com o enunciado, o PDF de soluções do professor e o zip do repositório em mãos, dar a visão geral do projeto (a história), os rumos e uma descrição de cada funcionalidade como sprints.

**Produzido:** análise do estado do repositório (só esqueleto de pastas, nenhum padrão implementado) e proposta de 8 sprints (0 a 7) ordenadas por dependência: State como fundação, Abstract Factory antes da Facade, trio da devolução (Observer, Strategy, Adapter) junto, independentes (Template Method, Composite, Decorator) depois, MySQL e web por último.

**Aceito:** a ordem das sprints foi adotada no planejamento (Pedido 2).

### Pedido 2: planejamento completo de engenharia

**Pedido:** "faça todo o planejamento do projeto. Quero que seja um projeto de engenharia coeso, e não só um projeto que vai mascarar tudo mas estar podre por dentro."

**Produzido:** `docs/planejamento.md`, contendo:
- Visão do produto (narrativa do fluxo de circulação)
- Tabela dos 10 requisitos com padrão e nome do teste
- Premissas adotadas (numRenovacoes < 2, +30 dias por renovação, laudo irrecuperável leva REPARANDO a INCINERADO)
- Arquitetura em camadas (web, tratadores, fachada, domínio, persistência) com 7 regras de coesão:
  1. regra de dependência (domínio não importa nada de fora)
  2. toda operação devolve Resultado, exceção crua não atravessa a fachada
  3. dinheiro sempre Decimal criado de string
  4. fábrica de persistência escolhida uma única vez (composition root)
  5. regra de negócio só no domínio
  6. idempotência por id de solicitação (UUID do cliente)
  7. eventos de devolução síncronos e em processo
- Mapa de pacotes (qual requisito mora em qual pasta)
- Processo: definition of done por sprint (teste passando, rastreabilidade preenchida, registro de LLM, commit)
- Cronograma 15 a 26/11 com divisão entre Wellington e João Pedro (sprints 0 a 3 em par, 4 e 5 em paralelo)
- Tabela de riscos (autorização de Python pendente, arguição cruzada, MySQL na demo, atrasos, State descaracterizado)
- Roteiro da demonstração de 5 minutos

### Pedido 3: executar a Sprint 0

**Pedido:** realizar a Sprint 0 na pasta `C:\Projetos\Gerenciamento de Biblioteca iB2B`.

**Produzido, arquivo por arquivo:**

| Arquivo | Conteúdo |
|---------|----------|
| `biblioteca/dominio/modelos.py` | Entidades `Livro` (id, titulo, autor), `Membro` (id, nome, email), `Emprestimo` (id, ids de livro e membro, datas, num_renovacoes) como dataclasses. `Emprestimo.novo()` calcula a data prevista somando `PRAZO_EMPRESTIMO_DIAS` (30). Constante `MAX_RENOVACOES = 2`. Comentário marca onde o State entra na Sprint 1. |
| `biblioteca/dominio/resultado.py` | `Resultado` (dataclass congelada: sucesso, mensagem, dados) com construtores `ok()` e `recusado()`. É o retorno uniforme de todos os casos de uso. |
| `tests/test_sprint0_fundacoes.py` | 4 testes: Resultado.ok carrega dados, Resultado.recusado tem motivo, Emprestimo.novo calcula prazo de 30 dias, entidades básicas instanciam. |
| `conftest.py` (raiz) | Vazio com docstring; faz o pytest incluir a raiz no sys.path para importar `biblioteca`. |
| `run.py` | Substituído o exemplo do PyCharm por um aviso de que a web chega na Sprint 6. |
| `.gitignore` | Estava vazio; preenchido com `__pycache__/`, `.pytest_cache/`, `.venv/`, `.env`, `.idea/`, `.vscode/`. |
| `__init__.py` novos | `dominio/estados`, `dominio/organizacao`, `circulacao/tratadores`, `circulacao/eventos`, `circulacao/solicitacoes`, `financeiro/multa`, `financeiro/bancos`, `consulta` (faltava). Cada um com docstring de uma linha dizendo qual requisito mora ali. |

**Validação:** suíte executada no ambiente do assistente antes de gravar: 4 testes, todos passando (`4 passed`).

**Decisões tomadas:**
- Entidades como dataclasses simples nesta sprint; comportamento entra junto com os padrões.
- `conftest.py` na raiz em vez de configurar PYTHONPATH ou pacote instalável: solução mais simples que funciona no PyCharm e no terminal.
- Docstrings nos `__init__.py` para cada pacote declarar seu requisito (ajuda na arguição e na rastreabilidade).

**Pendências deixadas para o Wellington:**
- Rodar `pytest` na máquina local para confirmar.
- `git rm -r --cached .idea` (a pasta já estava rastreada antes do .gitignore) e commit.
- Confirmar com o professor, por escrito, a autorização para Python.

### Pedido 4: registro contínuo

**Pedido:** documentar em arquivo, detalhadamente, tudo o que o assistente fizer no projeto.

**Produzido:** este arquivo, preenchido retroativamente com a sessão de hoje. As próximas sessões devem adicionar uma entrada no mesmo formato.

### Pedido 5: executar a Sprint 1 (R1, State)

**Pedido:** "pode começar a Sprint 1".

**Fonte consultada:** páginas 1 a 8 do PDF "Soluções dos problemas de aplicação dos padrões GoF" (Problema 1). O código segue o desenho do professor: 7 estados LIVRE, RESERVADO, EMPRESTADO, RENOVADO, DEVOLVIDO, REPARANDO, INCINERADO (enum `Situacao`); recusa padrão na classe base via `OperacaoInvalidaException` lançada antes de qualquer alteração; `RenovacaoNegadaException` na guarda `numRenovacoes < 2`; estados sem atributos como instâncias únicas (`INSTANCIA`); `Renovado` herda de `Emprestado` para a regra de renovação morar em um único método; `limparCiclo()` zera contador, reservante e vencimento.

**Produzido, arquivo por arquivo:**

| Arquivo | Conteúdo |
|---------|----------|
| `biblioteca/dominio/regras.py` | Constantes `PRAZO_EMPRESTIMO_DIAS`, `PRAZO_RENOVACAO_DIAS`, `MAX_RENOVACOES` em módulo sem dependências (evita import circular entre estados e modelos). |
| `biblioteca/dominio/situacao.py` | Enum `Situacao` com os 7 valores. É o que as camadas externas enxergam; as classes de estado são detalhe interno. |
| `biblioteca/dominio/excecoes.py` | `ErroDeDominio` (base), `OperacaoInvalidaException` (situacao + operacao) e `RenovacaoNegadaException` (id do livro). |
| `biblioteca/dominio/estados/base.py` | `EstadoLivro`: declara os 8 eventos com implementação padrão que recusa sem alterar o livro; `situacao()` abstrato; `_recusa()` monta a exceção. |
| `biblioteca/dominio/estados/concretos.py` | Os 7 estados concretos, cada um sobrescrevendo só o que é válido. Transições via `livro._mudar_para(X.INSTANCIA)`. Tudo em um módulo só porque as transições se referenciam mutuamente (módulos separados dariam import circular). Instâncias únicas criadas no fim do módulo. |
| `biblioteca/dominio/modelos.py` | `Livro` virou o Context: ganhou `vencimento`, `num_renovacoes`, `reservante`, `_estado` (inicia em `Livre.INSTANCIA`) e os métodos de evento que só delegam. Internos `_mudar_para`, `_definir_vencimento_inicial` (hoje + 30), `_prorrogar`, `_limpar_ciclo`. Reexporta as constantes de `regras.py` para os testes da Sprint 0 continuarem passando. |
| `tests/test_R01_ciclo_de_vida_do_livro.py` | 7 testes: fluxo feliz completo; terceira renovação recusada sem alterar vencimento nem contador (cenário do enunciado); reserva recusada em DEVOLVIDO sem inspeção (Figura 1.4); empréstimo por outro membro recusado; laudo irrecuperável leva REPARANDO a INCINERADO; INCINERADO recusa todos os 8 eventos; reparo concluído volta a LIVRE com ciclo limpo. |
| `docs/rastreabilidade.md` | Tabela criada com a linha do R1 preenchida (classes por papel GoF) e os demais requisitos marcados como pendentes com a sprint prevista. |
| `docs/planejamento.md` | Linha do mapa de pacotes ajustada: estados em `base.py` + `concretos.py` em vez de um módulo por estado (motivo: import circular). |

**Decisões tomadas:**
- Nomes de estado idênticos aos do professor (Livre, não "Disponível"; Devolvido cobre o aguardo de inspeção, sem estado "Em Inspeção" separado) para a coerência código x UML valer 15% sem atrito.
- `Membro` mantido no lugar de `Estudante` do modelo do professor (alternativa justificada: papel idêntico de reservante; o enunciado aceita alternativas justificadas).
- Validação "membro cadastrado" ficará no tratador (Sprint 3), como no material; o estado só mantém a defesa contra membro nulo.
- `date.today()` dentro de `_definir_vencimento_inicial`; os testes calculam o esperado a partir de `date.today()` também.
- Correção durante a sessão: `Reparando.situacao()` saiu com uma expressão sem sentido (`INCINERADO if False else REPARANDO`) na primeira versão gerada; corrigido para `return Situacao.REPARANDO` antes de gravar.

**Validação:** `pytest` no ambiente do assistente: 11 testes (4 da Sprint 0 + 7 do R1), todos passando.

**Pendências para a dupla:**
- Rodar `pytest` na máquina local e commitar a sprint.
- Desenhar no Astah o diagrama de classes do State e a máquina de estados (Figuras 1.1 e 1.2 servem de referência).
- Estudar para a arguição: por que a recusa padrão fica na base, por que Renovado herda de Emprestado, por que a guarda vem antes de qualquer alteração.

## 16/11/2026, Claude (claude.ai), continuação

### Pedido 6: executar a Sprint 2 (R8, Abstract Factory)

**Pedido:** "Pode começar a 2" (15/11) e "pode continuar as sprints" (16/11).

**Fonte consultada:** páginas 36 a 39 do PDF de soluções (Problema 8). O código segue o desenho do professor: `FabricaDePersistencia` declara a criação da unidade de trabalho e dos repositórios; cada fábrica concreta só cria produtos da própria família; os repositórios recebem a unidade de trabalho na criação e escrevem por ela (empréstimo grava livro e movimentação em um único COMMIT); `ConfiguradorDePersistencia.fabrica_para(perfil)` escolhe a fábrica uma única vez e interrompe em perfil ausente ou desconhecido; unidade de outra família gera `FamiliaIncompativelException`; erro antes de `confirmar()` leva a `desfazer()`.

**Produzido, arquivo por arquivo:**

| Arquivo | Conteúdo |
|---------|----------|
| `biblioteca/persistencia/contratos.py` | Interfaces (abc.ABC): `UnidadeDeTrabalho` (confirmar, desfazer), `RepositorioLivros`, `RepositorioMembros`, `RepositorioMovimentacao` (registrar, buscar, listar_por_livro) e `FabricaDePersistencia` com os quatro métodos de criação. |
| `biblioteca/persistencia/excecoes.py` | `ErroDePersistencia` (base), `FamiliaIncompativelException`, `PerfilDesconhecidoException`. |
| `biblioteca/persistencia/familia_memoria.py` | `BaseEmMemoria` (dicts de livros, membros, empréstimos); `UnidadeDeTrabalhoEmMemoria` com transação por snapshot (captura cópia profunda na criação, desfazer restaura, confirmar descarta o snapshot; unidade encerrada recusa novas chamadas); `_RepositorioEmMemoria` com a verificação de família; os três repositórios concretos; `FabricaEmMemoria`. |
| `biblioteca/persistencia/familia_mysql.py` | `FabricaMySQL` implementa a interface, mas os produtos lançam `NotImplementedError` com aviso de Sprint 6 (o configurador já a devolve no perfil PRODUCAO). |
| `biblioteca/persistencia/configurador.py` | Enum `Perfil` (PRODUCAO, TESTE) e `ConfiguradorDePersistencia`: aceita Perfil ou string, normaliza, e lança `PerfilDesconhecidoException` para None, vazio ou valor desconhecido. |
| `biblioteca/dominio/estados/base.py` | Acréscimo: `__copy__` e `__deepcopy__` devolvendo a própria instância, para o snapshot da base em memória não duplicar os estados singleton do R1. |
| `tests/test_R08_familias_de_persistencia.py` | 7 testes: configurador escolhe pela string e pelo enum; perfil ausente/desconhecido interrompe; família completa trabalha junta (salvar e reler após confirmar); desfazer descarta livro e empréstimo juntos (atomicidade); unidade encerrada recusa reuso; unidade de outra família recusada; desfazer restaura livro com `_estado is Emprestado.INSTANCIA` (singleton intacto). |

**Decisões tomadas:**
- `RepositorioMembros` no lugar do `RepositorioRelacionamento` do professor (coerente com a troca Estudante -> Membro registrada na Sprint 1); `RepositorioMovimentacao` mantém o nome.
- Transação por snapshot na família em memória, espelhando o atributo `-snapshot: Map` da Figura 8.1; é o equivalente didático do ROLLBACK.
- Repositórios em memória devolvem o próprio objeto (sem cópia defensiva); o isolamento fica a cargo da unidade de trabalho. Decisão registrada para a arguição.
- A API de `RepositorioMovimentacao` ficou mínima (registrar, buscar, listar_por_livro); métodos novos só quando a Facade (Sprint 3) precisar, para não inventar interface sem uso.

**Validação:** `pytest`: 18 testes (4 fundações + 7 R1 + 7 R8), todos passando.

### Pedido 7: executar a Sprint 3 (R4 Facade + R6 Command)

**Fontes consultadas:** páginas 19 a 22 (Problema 4) e 28 a 31 (Problema 6) do PDF de soluções.

**Produzido, arquivo por arquivo:**

| Arquivo | Conteúdo |
|---------|----------|
| `circulacao/comprovantes.py` | DTOs imutáveis da fronteira: ComprovanteReserva, ComprovanteEmprestimo, ComprovanteRenovacao, ComprovanteDevolucao, SituacaoDTO. |
| `circulacao/excecoes.py` | LivroNaoEncontradoException e MembroNaoEncontradoException, derivadas de ErroDeDominio. |
| `circulacao/fachada.py` | `ICirculacao` (contrato, iCirculacao no UML) e `ServicoDeCirculacao`. Cada operação abre unidade de trabalho, valida, delega a regra ao Livro (R1), grava e confirma; qualquer exceção leva a desfazer() e nada é gravado. efetivar_emprestimo grava livro e movimentação no mesmo commit (sequência 4.2 do professor). consultar é somente leitura. registrar_inspecao traduz o laudo (aprovado, reparo, reparo_concluido, irrecuperavel) nos eventos do State. |
| `circulacao/solicitacoes/base.py` | `SolicitacaoDeCirculacao` (Command): id, autor, criada_em somente leitura, executar() abstrato, receptor ICirculacao. Sem desfazer, como no material (entrega física não é revertida). |
| `circulacao/solicitacoes/concretas.py` | SolicitacaoDeReserva e SolicitacaoDeRenovacao chamam o receptor e devolvem Resultado. |
| `circulacao/solicitacoes/registro.py` | Contrato RegistroDeSolicitacoes (reservar_execucao, concluir, resultado_de, liberar) e versão em memória com threading.Lock (a atomicidade vira chave única no MySQL na Sprint 6). |
| `circulacao/solicitacoes/executor.py` | `ExecutorDeSolicitacoes.submeter()` transcrito do pseudocódigo da página 29: reserva o id (repetição devolve o resultado gravado ou "em processamento"), executa, recusa de domínio vira resultado FINAL gravado, falha técnica libera o id e propaga. |
| `circulacao/tratadores/emprestimo.py` | TratadorDeEmprestimo: f1 reservar e f3 renovar via Command (id vem do cliente, fallback uuid4), f2 efetivar_emprestimo, f4 consultar. Converte ErroDeDominio em Resultado.recusado e ErroDePersistencia em "erro interno de circulação" (sem detalhes internos na fronteira). |
| `circulacao/tratadores/devolucao.py` | TratadorDeDevolucao: f5 registrar_devolucao (com o ponto de publicação do evento R5 marcado para a Sprint 4) e f6 registrar_inspecao. |
| `tests/test_R04_fachada_de_circulacao.py` | 5 testes: fluxo completo (reserva, empréstimo, renovação, devolução, inspeção, volta a LIVRE); recusa vira Resultado (Figura 1.4); membro inexistente não grava nada (desfazer); livro e movimentação gravados juntos; fronteira só devolve primitivos. |
| `tests/test_R06_solicitacoes_idempotentes.py` | 4 testes: reenvio de S42 devolve o resultado gravado sem segunda renovação (Figura 6.2); ids diferentes executam; terceira renovação recusada é resultado final repetido no reenvio; falha técnica libera o id para nova tentativa. |

**Decisões tomadas:**
- Os repositórios do R8 fazem o papel das classes de subsistema Acervo, Relacionamento e Movimentacao do UML do professor (alternativa justificada: mesmas responsabilidades, uma indireção a menos).
- A fachada guarda apenas a fábrica e abre uma unidade de trabalho por operação, em vez de um GerenciadorDeTransacao separado.
- Reserva não cria registro próprio em Movimentacao: o reservante fica no Livro (como na Sprint 1); o histórico registra os empréstimos.
- `efetivar_emprestimo` fica fora do registro de solicitações (operação de balcão); reserva e renovação, que vêm de telas e podem ser reenviadas, passam pelo Command, como no material.

**Validação:** `pytest`: 27 testes (18 anteriores + 5 do R4 + 4 do R6), todos passando.

### Pedido 8: executar a Sprint 4 (R5 Observer + R2 Strategy + R3 Adapter)

**Fontes consultadas:** páginas 10 a 13 (Problema 2), 14 a 18 (Problema 3) e 23 a 27 (Problema 5) do PDF de soluções.

**Produzido, arquivo por arquivo:**

| Arquivo | Conteúdo |
|---------|----------|
| `circulacao/eventos/evento.py` | `EventoDevolucao`: objeto de valor imutável (modelo push) com id_devolucao, id_livro, id_membro, vencimento, devolvido_em, ocorrido_em e `dias_atraso()` (dias corridos, nunca negativo). |
| `circulacao/eventos/publicador.py` | `OuvinteDeDevolucao` (Observer) e `PublicadorDeDevolucao` (Subject): registrar, remover, publicar. Cada ouvinte é isolado: exceção vira `FalhaDeOuvinte` na fila de reenvio e os demais seguem notificados. |
| `circulacao/eventos/ouvintes.py` | Os quatro ConcreteObserver (inspeção agenda, multa só se atraso > 0, indicadores, e-mail) e os colaboradores simulados (AgendaDeInspecao, PainelDeIndicadores, ServicoDeEmail com modo fora_do_ar). |
| `circulacao/tratadores/devolucao.py` | f5 agora publica o `EventoDevolucao` DEPOIS da confirmação, montado a partir do comprovante; devolução recusada não publica nada. |
| `financeiro/multa/politicas.py` | `PoliticaDeMulta` (Strategy) e as três fórmulas do material: ORIGINAL d x 1,00; TETO min(d x 1,00; 20,00); TOLERANCIA max(0; d - 2) x 1,00. Decimal escala 2, ROUND_HALF_UP, defesa max(0, dias). |
| `financeiro/multa/selecao.py` | `SeletorDePolitica` e `ConfiguracaoAdministrativa`; `definir_politica` recusa id inexistente ao salvar (`PoliticaInexistenteException`). |
| `financeiro/multa/servico.py` | `Multa` (grava dias, valor, política aplicada e instante: não retroatividade) e `ServicoDeMulta.gerar_multa`: só cria e emite quando valor > 0, emitindo pelo contrato `GatewayDeCobranca` (nenhum if por banco). `ServicoDeSimulacao.simular` calcula com todas as políticas sem criar Multa nem emitir. |
| `financeiro/bancos/contratos.py` | Contratos institucionais (R3): `GatewayDeCobranca` (saída), `ReceptorDePagamento` (entrada), `SolicitacaoCobranca`, `Cobranca`, `ConfirmacaoPagamento`, enum `SituacaoCobranca`, `ValorInvalidoException`. |
| `financeiro/bancos/apis.py` | APIs simuladas e incompatíveis: `ApiBancoA` (centavos int, nosso número, status EM_ABERTO/LIQUIDADO) e `ApiBancoB` (Decimal, txid, situação ativa/concluida). |
| `financeiro/bancos/adaptadores.py` | `AdaptadorBancoA` (para_centavos via scaleb(2) com recusa antes de chamar o banco; webhook JSON de entrada) e `AdaptadorBancoB` (documento "CPF:", notificação de entrada); ambos traduzem o vocabulário de situação de cada banco. |
| `financeiro/quitacao.py` | `RegistroDeCobrancas` com `quitar_se_aberta` (atualização condicional atômica) e `ServicoDeQuitacao`: notificação repetida não gera segunda quitação; cobrança desconhecida vai para conciliação manual. |
| `tests/test_R02_politicas_de_multa.py` | 7 testes, incluindo o cenário do enunciado (d=5: 5,00 / 5,00 / 3,00; d=0: tudo 0,00), teto em d=25, dias negativos, simulação sem emissão, não retroatividade e id inexistente. |
| `tests/test_R03_adaptadores_de_banco.py` | 5 testes, incluindo os cenários do enunciado: 7,00 vira 700 centavos no A e 7.00 decimal no B; valor de 3 casas falha antes de chamar o banco; tradução de situações; notificação repetida sem segunda quitação; conciliação manual. |
| `tests/test_R05_reacoes_a_devolucao.py` | 6 testes, incluindo o cenário do enunciado (atraso de 3 dias dispara as 4 reações, multa R$ 3,00), devolução no prazo sem multa, falha do e-mail isolada na fila de reenvio, nova reação sem tocar no tratador, integração com f5 (publica após commit, livro fica DEVOLVIDO) e recusa sem publicação. |

**Decisões tomadas:**
- `OuvinteMulta` chama `ServicoDeMulta` diretamente (sem a interface iFinanceiro do UML): uma indireção a menos, registrada como alternativa justificada.
- Identificação do membro no financeiro usa o id do membro no lugar do CPF do modelo (coerente com a troca Estudante -> Membro).
- Publicação síncrona e em processo, como já previsto no planejamento; a fila de reenvio é uma lista no publicador (suficiente para o escopo e visível nos testes).
- Idempotência da quitação no serviço (quitar_se_aberta), não no adaptador, exatamente como o material destaca.

**Validação:** `pytest`: 45 testes (27 anteriores + 7 R2 + 5 R3 + 6 R5), todos passando.

### Pedido 9: executar a Sprint 5 (R7 Template Method + R9 Decorator + R10 Composite)

**Fontes consultadas:** páginas 32 a 35 (Problema 7), 40 a 43 (Problema 9) e 44 a 47 (Problema 10) do PDF de soluções.

**Produzido, arquivo por arquivo:**

| Arquivo | Conteúdo |
|---------|----------|
| `cadastros/base.py` | `CadastroBase` com o método-modelo `incluir()` marcado `@typing.final` (o Python não tem final de verdade; registrado como combinado verificado por ferramentas). Ordem fixa: buscar existente (EXISTENTE sem revalidar), validar, gancho de pré-requisitos, criar, armazenar, apresentar. Recusa vira `ResultadoCadastro(RECUSADO, motivo)` sem gravação parcial. |
| `cadastros/concretos.py` | DTOs de entrada (DadosPessoa, DadosLivro, DadosMembro), `RegistroDePessoas` (papel da interface iPessoa), `CadastroDePessoa` e `CadastroDeLivro` (gancho padrão vazio) e `CadastroDeMembro` (gancho sobrescrito: exige Pessoa cadastrada, espelhando Estudante/Atendente do modelo). Gravação pelos repositórios do R8. |
| `consulta/contrato.py` | `Criterio` (com chave normalizada), `MetadadosLivro` (só id e título) e `ConsultaAcervo` (Component). |
| `consulta/basica.py` | `ConsultaAcervoBasica`: lê o catálogo pela família R8 (novo método `listar()` no RepositorioLivros) e filtra por título. |
| `consulta/decoradores.py` | `DecoradorDeConsulta` (guarda o interno e delega), `DecoradorDeMedicao` (relógio injetável; falha de métrica nunca derruba a consulta) e `DecoradorDeCache` (TTL, chave normalizada, contadores de acerto/perda; erro do cache delega direto à fonte). |
| `consulta/montador.py` | `MontadorDeConsulta.montar(fabrica, ConfigConsulta)`: compõe Medicao(Cache(Basica)), só medição, só cache ou básica pura, por configuração da instalação. |
| `persistencia/contratos.py` e `familia_memoria.py` | Acréscimo do `listar()` no contrato e na implementação em memória (necessidade real do R9, como combinado na Sprint 2). |
| `dominio/organizacao/componentes.py` | `ComponenteDoAcervo` (Component com pai 0..1), `ItemDoAcervo` (Leaf: referencia o Livro pelo id, não o substitui), `GrupoDoAcervo` (Composite: tipo como atributo UNIDADE/SECAO/SUBSECAO, invariantes no adicionar: recusa ciclo e componente com pai; remover recusa grupo com filhos), `HierarquiaInvalidaException`. |
| `dominio/organizacao/organizador.py` | `OrganizadorDoAcervo.mover()`: remover + adicionar; se o destino recusar, o componente volta à origem. |
| `tests/test_R07_rotina_de_cadastro.py` | 6 testes: rotina completa com normalização; existente não revalida nem regrava; validação recusa sem gravar; gancho recusa membro sem pessoa (cenário CPF 999); gancho satisfeito cria; nenhum cadastro concreto sobrescreve incluir(). |
| `tests/test_R09_consulta_decorada.py` | 6 testes: filtro por título; segunda consulta atendida pelo cache com fonte chamada uma vez e DUAS medições (cenário da Figura 9.2); TTL expirado volta à fonte; falha de métrica não derruba; montador compõe pelas 3 configurações; metadados sem disponibilidade (cache fora da decisão de reserva). |
| `tests/test_R10_hierarquia_do_acervo.py` | 8 testes: 3 + 2 = 5 recursivo (cenário da Figura 10.2); listar_ids concatenado; mover entre seções mantém o total e não toca o Livro; subseção sem nova classe; ciclo recusado; pai duplicado recusado; mover com destino inválido devolve à origem; remoção de grupo com filhos recusada. |

**Decisões tomadas:**
- `@typing.final` + teste que verifica que nenhum cadastro concreto sobrescreve `incluir()`: é o equivalente prático do final do Java, e o teste vira prova na arguição.
- Métricas registram apenas a duração (sem a origem CACHE/FONTE do modelo); os contadores de acerto/perda ficam no próprio cache. Simplificação registrada.
- O Pessoa/RegistroDePessoas vive no pacote de cadastros (apoio do gancho), sem entrar nas famílias do R8: o modelo usa iPessoa como interface externa ao cadastro.
- Invariantes da árvore no composto (adicionar/remover), e a recuperação (voltar à origem) no organizador, exatamente como o material separa.

**Validação:** `pytest`: 65 testes (45 anteriores + 6 R7 + 6 R9 + 8 R10), todos passando.

### Pedido 10: executar a Sprint 6 (família MySQL + web Flask)

**Produzido, arquivo por arquivo:**

| Arquivo | Conteúdo |
|---------|----------|
| `persistencia/familia_mysql.py` | Família MySQL completa: `UnidadeDeTrabalhoMySQL` (uma conexão, autocommit desligado, confirmar = COMMIT, desfazer = ROLLBACK, unidade encerrada recusa reuso), `RepositorioLivrosMySQL` (SELECT com LEFT JOIN para reconstruir o reservante; o estado volta do nome da situação para a instância única do R1; UPSERT no salvar), `RepositorioMembrosMySQL`, `RepositorioMovimentacaoMySQL`, verificação de família, `config_do_ambiente()` lendo DB_* e MySQL indisponível virando `ErroDePersistencia` explícito. O import do conector é tardio para a suíte rodar sem ele. |
| `persistencia/schema.sql` | Tabelas membros, livros (FK reservante), emprestimos (FKs) e solicitacoes (chave primária = idempotência do R6), utf8mb4. |
| `circulacao/solicitacoes/registro_mysql.py` | `RegistroDeSolicitacoesMySQL`: reservar_execucao por INSERT na chave primária (IntegrityError = repetição), resultado gravado como JSON, liberar por DELETE. |
| `web/config.py` | Carregador de .env sem dependência externa (KEY=VALUE, respeita variáveis já definidas). |
| `web/app.py` | `create_app(perfil)`: composition root único. Escolhe a fábrica pelo configurador (perfil ausente interrompe), o registro de solicitações da mesma família, o banco de cobrança por variável BANCO, monta publicador com os 4 ouvintes, fachada, tratadores, cadastros por requisição (cada POST abre e confirma sua unidade de trabalho) e consulta decorada conforme CONSULTA_*. Rotas finas: traduzem Resultado em 200/404/409 e nada mais. Endpoints: página /, POST /pessoas /membros /livros, POST /livros/id/{reservar,emprestar,renovar,devolver,inspecao}, GET /livros/id, GET /consulta, POST /admin/politica, GET /admin/simulacao, GET /metricas (indicadores da demonstração). |
| `web/pagina.py` | Página única de demonstração: formulários que chamam a API via fetch e mostram o JSON; segue o roteiro dos 5 minutos. |
| `run.py` | Sobe a web com PERFIL do ambiente (padrão PRODUCAO). |
| `.env.example` | Preenchido: PERFIL, DB_*, BANCO, CONSULTA_*. |
| `tests/test_web_api.py` | 8 testes da API com perfil TESTE (pulados se o flask não estiver instalado): fluxo completo, 409 na terceira renovação, 404 em livro inexistente, reenvio idempotente pela rota, consulta com cache nas métricas, cadastro recusado + admin de multa, devolução atrasada emitindo multa de R$ 3,00 no banco A (relógio da fachada adiantado via monkeypatch), perfil ausente interrompe. |
| `tests/test_mysql_opcional.py` | 3 testes de integração real com MySQL, ligados por IB2B_TESTAR_MYSQL=1: ciclo completo pela fachada na família MySQL, ROLLBACK descartando escritas, registro de solicitações com chave única. Sem a variável, são pulados. |

**Decisões tomadas:**
- O registro de solicitações acompanha a família da persistência (memória nos testes, MySQL na produção), escolhido no composition root.
- Cadastros são montados por requisição porque cada um grava pela unidade de trabalho daquela requisição; o registro de pessoas é um apoio em memória do gancho do R7.
- O ambiente do assistente não tem MySQL nem permite instalar o conector: a família MySQL foi escrita contra o schema e NÃO foi executada aqui. Os 3 testes opcionais existem exatamente para a validação na máquina da equipe.

**Validação:** `pytest`: 73 passando + 3 pulados (MySQL opcional). A API Flask foi testada de verdade (flask disponível no ambiente do assistente).

**Pendência para a dupla:** rodar `mysql -u root -p < biblioteca/persistencia/schema.sql`, copiar `.env.example` para `.env` com a senha local e validar: `IB2B_TESTAR_MYSQL=1 pytest tests/test_mysql_opcional.py`; depois `python run.py` e conferir a página.

### Pedido 11: Sprint 7 (fechamento da documentação)

**Produzido:**

| Arquivo | Conteúdo |
|---------|----------|
| `README.md` | Atualizado: status real (10 requisitos concluídos, 73 testes + 3 MySQL opcionais), equipe preenchida, tabela de status com a contagem de testes por requisito, estrutura do repositório conforme o código final, instruções de execução com schema.sql e perfis, seção de testes com a integração MySQL opcional, tabela de uso de LLMs preenchida. |
| `requirements.txt` | flask fixado em 3.1.3 (versão realmente instalada na .venv; antes dizia 3.0.3). |
| `docs/guia-arguicao.md` | Guia interno: os porquês de cada padrão (as perguntas prováveis da arguição), os 4 candidatos à alteração ao vivo com o passo a passo de cada um, o roteiro da demonstração de 5 minutos e o checklist do UML no Astah. |

**O que fica com a equipe (não é automatizável daqui):**
1. Rodar `pytest` na máquina local (73 devem passar; flask instalado).
2. Criar o schema (`mysql -u root -p < biblioteca/persistencia/schema.sql`), copiar `.env.example` para `.env` e validar `IB2B_TESTAR_MYSQL=1 pytest tests/test_mysql_opcional.py`.
3. `python run.py` e percorrer o roteiro da demonstração.
4. Desenhar os modelos no Astah (checklist no guia) e exportar para `docs/uml/`.
5. Preencher as matrículas no README.
6. Confirmar POR ESCRITO com o professor a autorização para Python.
7. Estudar o guia de arguição e treinar a alteração ao vivo com cronômetro.
8. Commits e push (sugestão: um commit por sprint, mensagens já descritas neste registro).

---

## 19/11/2026, Claude (claude.ai), explicações bloco a bloco

### Pedido 12: documentos explicando cada código bloco a bloco

**Pedido:** "fazer um documento explicando bloco por bloco cada código, dentro da pasta Claude faça uma pasta e vá separando com a mesma estrutura do projeto".

**Onde ficou:** `C:\Projetos\Claude\Gerenciamento de Biblioteca iB2B\`, espelhando a estrutura do projeto: cada `arquivo.py` virou `arquivo.md` no mesmo caminho relativo (o `schema.sql` virou `biblioteca/persistencia/schema.md`). Nenhum arquivo do projeto foi alterado.

**Conteúdo (62 documentos):**
- `LEIA-ME.md`: índice, ordem de leitura sugerida, mapa de dependências entre pacotes.
- `conceitos-python.md`: 16 seções com os recursos da linguagem usados no código (dataclass, Enum, ABC, property, Decimal, pytest etc.), referenciadas pelos demais documentos.
- Um documento por módulo de `biblioteca/` (domínio, persistência, circulação, financeiro, cadastros, consulta, web), mais `run.md` e `conftest.md`.
- `tests/LEIA-ME-testes.md` e um documento por arquivo de teste.

**Formato de cada documento:** cabeçalho (papel do arquivo, padrão GoF e papéis, de quem depende, quem usa), blocos numerados com o trecho de código exato e a explicação, e uma seção "Pontos para a arguição" com perguntas prováveis e limitações conhecidas.

**Como garanti a fidelidade ao código:**
- Os documentos foram gerados por um script que lê o código-fonte real e insere as linhas citadas em cada bloco (marcadores de intervalo de linhas), então o código mostrado é idêntico ao do PC.
- O script acusa qualquer linha não vazia do arquivo que não esteja em nenhum bloco; a geração final terminou sem pendências (todo o código está coberto).
- O script também acusa travessões; nenhum documento contém.
- Detalhes citados nas explicações (prazos, propriedades que devolvem cópia, imports da fachada) foram conferidos no código antes de escritos.

**Limitações apontadas nos documentos (para a equipe decidir se corrige):** concorrência do snapshot da família em memória; Command executado em três transações separadas; cache da consulta nunca invalidado; detecção de 404 pelo texto da mensagem; e-mail enviado ao id do membro; código MySQL não executado neste ambiente; fila de reenvio sem reprocessamento; `Emprestimo.num_renovacoes` não atualizado; falha após `confirmar` mascarando o erro original; fachada lendo a data do sistema diretamente (dificulta testes de atraso).

---

### Pedido 13: converter as explicações para PDF

**Pedido:** "Não quero MDs e sim PDFs, fica MUITO mais fácil de ler."

**O que foi feito:** os 62 documentos viraram PDFs (A4) no mesmo caminho em `C:\Projetos\Claude\Gerenciamento de Biblioteca iB2B\`. O conteúdo é o mesmo do Pedido 12.

**Como:** um script em Python converte cada `.md` para HTML (biblioteca `markdown`, com o código colorido pelo `pygments`) e imprime em PDF pelo Chromium (Playwright). No rodapé de cada página aparecem o caminho do documento e a numeração.

**Ajustes feitos na conversão:**
- Listas coladas a um parágrafo sem linha em branco saíam inline; o script passou a inserir a linha em branco antes.
- Links e menções a outros documentos de explicação agora apontam para `.pdf`. Arquivos que são de fato do projeto (`REGISTRO_LLM.md`, `docs/planejamento.md`, `docs/guia-arguicao.md`) continuam como `.md`.
- Conferi visualmente páginas de amostra (`LEIA-ME.pdf`, `fachada.pdf`) e procurei no texto extraído de todos os PDFs por travessões e por `.md` que tivessem sobrado: não havia nenhum.

**Pendente para o Wellington:** apagar os `.md` antigos dessa pasta. Não consegui apagar daqui, porque a ligação com o computador só permite gravar arquivos.

---

## 23/11/2026, Claude (claude.ai), divisão do estudo para a arguição

### Pedido 14: dividir o código entre os dois integrantes

**Regra que orienta a divisão (docs/planejamento.md e docs/guia-arguicao.md):** a arguição é individual e o fator da nota (1,0 / 0,7 / 0,4 / 0) depende da segurança ao explicar QUALQUER parte do código. Por isso a divisão define quem estuda cada metade a fundo, e não quem fica dispensado da outra metade.

**Critério:** pacotes inteiros (para não quebrar as dependências de leitura), cerca de metade das linhas para cada um e cinco ou seis padrões por pessoa.

**Wellington (cerca de 1.650 linhas):** `dominio/` (R1 State, R10 Composite, modelos, regras, resultado), `circulacao/` (R4 Facade, R5 Observer, R6 Command, tratadores), `cadastros/` (R7 Template Method) e os testes R01, R04, R05, R06, R07, R10 e sprint0.

**João Pedro (cerca de 1.700 linhas):** `persistencia/` (R8 Abstract Factory, schema.sql), `financeiro/` (R2 Strategy, R3 Adapter, quitação), `consulta/` (R9 Decorator), `web/` (composition root, rotas), `run.py`, `conftest.py` e os testes R02, R03, R08, R09, web e MySQL.

**Cronograma sugerido:**
- Seg e ter (23 e 24/11): cada um estuda a própria metade nos PDFs bloco a bloco, com o código aberto ao lado.
- Qua (25/11): cada um lê a metade do outro só pelo cabeçalho e pelos "Pontos para a arguição" de cada PDF; os dois leem `conceitos-python.pdf`.
- Qui (26/11): arguição cruzada (um pergunta sobre a metade do outro), ensaio da demonstração de 5 min e da alteração ao vivo (nova política de multa e novo ouvinte).
- Sex (27/11, 09h40): entrega.

---

### Pedido 15: tutorial de execução do sistema

**Pedido:** "me faça um tutorial de como executar o sistema."

**Onde ficou:** `C:\Projetos\Claude\Gerenciamento de Biblioteca iB2B\COMO-EXECUTAR.pdf` (5 páginas), no mesmo formato dos PDFs de explicação.

**Conteúdo:** perfis TESTE e PRODUCAO; ativação do `.venv` no PowerShell do PyCharm; `pip install -r requirements.txt`; `pytest` (esperado: 73 passed); `.env` a partir do `.env.example`; criação do banco pelo `schema.sql` (Workbench, PowerShell com `Get-Content` ou cmd); `python run.py`; roteiro da página de demonstração com os 13 botões e o padrão de cada um; cenários de recusa para a apresentação; teste opcional do MySQL; tabela de problemas comuns; resumo para o dia da entrega.

**Verificado no código antes de escrever:** comandos e versões do `requirements.txt`, `run.py` e `config.py` (leitura do `.env`), rotas do `app.py`, formulários do `pagina.py`, laudos aceitos pela fachada (`aprovado`, `reparo`, `reparo_concluido`, `irrecuperavel`) e limite de 2 renovações em `regras.py`.

**Observações incluídas no tutorial por terem saído da leitura do código:**
- No PowerShell o operador `<` não existe, por isso o comando do README (`mysql ... < schema.sql`) só funciona no cmd.
- O cadastro de pessoas (`RegistroDePessoas`) fica só em memória, mesmo no perfil PRODUCAO (o schema não tem tabela de pessoas). Depois de reiniciar o servidor, é preciso cadastrar a pessoa de novo antes de cadastrar um membro.
- A devolução com atraso não pode ser mostrada pela página sem esperar o prazo; ela é demonstrada pelo teste `test_web_devolucao_atrasada_emite_multa_pelo_banco_configurado`.

**Ocorrência:** ao abrir este registro no PC, a entrada do Pedido 14 tinha sumido. A causa foi identificada no Pedido 16: a gravação feita pelo assistente enviou uma cópia desatualizada do arquivo (a nova versão ainda não tinha sido sincronizada). A hipótese inicial, de que o editor tivesse salvado por cima, estava errada.

---

## 23/11/2026, Claude (claude.ai), revisão sob duas óticas

### Pedido 16: revisão do projeto inteiro (professor e arquiteto) e pergunta sobre site público

**Pedido:** montar uma ótica com tudo o que o professor pede e outra com os do's e don'ts de um arquiteto de software (com pesquisa), revisar o projeto sob cada uma e dizer se está suficiente para passar ao estudo e à apresentação; e responder se existe um site público para o membro emprestar.

**Onde ficou:** `C:\Projetos\Claude\Gerenciamento de Biblioteca iB2B\PARECER-REVISAO.pdf` (8 páginas, com fontes).

**Como foi feito:**
- Ótica do professor: o enunciado (`Trabalho_Implementacao_GoF_Biblioteca.pdf`) foi lido inteiro e cada exigência virou uma linha de verificação (requisitos técnicos, entregáveis, demonstração e os dez requisitos com seus cenários).
- Ótica do arquiteto: pesquisa em Microsoft (princípios de arquitetura), Clean Architecture, Fowler (ADR e pirâmide de testes), Twelve-Factor, OWASP Top 10 2025 e textos sobre excesso de padrões.
- Cada achado foi conferido no código, não suposto: a suíte foi rodada (73 aprovados, 3 pulados); o caso do R10 foi reproduzido em script (mesmo id de livro em duas seções é aceito e conta 2); importações do pacote `dominio` checadas (só importa a si mesmo); pasta `docs/uml` conferida no PC (vazia).

**Veredito:** pode passar para estudo e apresentação. Ótica do professor: sim, com três bloqueantes fora do código de domínio (autorização do Python por escrito, UML no Astah, demonstração do atraso e da multa pela interface). Ótica do arquiteto: sim; estrutura sólida para projeto acadêmico, com pontos fracos de protótipo listados como material de arguição.

**Lacunas importantes apontadas no código (não corrigidas, decisão da equipe):** R4 não remove explicitamente a reserva ativa na efetivação; R7 sem cadastro de Atendente e README afirmando `iAtendente` preservada; R8 com cenário de produção só nos testes MySQL nunca executados; R10 aceita o mesmo livro em dois grupos por itens diferentes.

**Site público:** não existe. Há um único site (a página de demonstração); TESTE e PRODUCAO são o mesmo site com persistência diferente. O enunciado não exige portal público.

**Ocorrência:** ao conferir o registro no PC, a entrada do Pedido 15 também não estava lá. A investigação mostrou que as gravações anteriores enviaram uma cópia desatualizada do arquivo. A partir deste pedido, o registro é gravado a partir de um arquivo novo e conferido relendo a cópia do PC depois de gravar.

---

### Pedido 17: corrigir no projeto tudo o que o parecer apontou

**Pedido:** "corrija tudo isso no root, não precisa criar um site público, era apenas uma pergunta."

**Aceito pela equipe e feito no projeto oficial.** Resultado: 94 testes aprovados e 3 pulados (MySQL real, opcionais); fluxo completo conferido num navegador real (Chromium, via Playwright) com a página de demonstração, inclusive devolução atrasada com multa de R$ 3,00.

**Lacunas do enunciado (ótica do professor):**
- **Atraso e multa pela interface:** criado `circulacao/relogio.py` (`RelogioDaCirculacao`). A fachada recebe a função `hoje` pelo construtor em vez de chamar `date.today()`; o `Livro.emprestar` e o estado `Reservado` recebem a data. Rota `/admin/relogio` e botões "Avançar o relógio" (63 dias) e "Voltar o relógio ao normal" na página. Nenhuma regra de prazo ou multa mudou.
- **R4, remover a reserva ativa:** `Livro` ganhou `tomador`; `Reservado.emprestar` passa o reservante para tomador e zera a reserva ativa. A devolução usa o tomador. MySQL: coluna `tomador_id` com chave estrangeira.
- **R7, Atendente:** entidade `Atendente`, `CadastroDeAtendente` (mesmo gancho de Pessoa), rota `/atendentes` e formulário na página. `Pessoa` passou para `dominio/modelos.py` e virou produto da família do R8 (`RepositorioPessoas`, `RepositorioAtendentes` nas duas famílias; tabelas `pessoas` e `atendentes` com chave estrangeira). O `RegistroDePessoas` em memória foi removido.
- **R8, cenário de produção:** novo teste com conector MySQL simulado (módulo falso em `sys.modules`) prova uma conexão, todos os comandos por ela e um único COMMIT, na suíte principal.
- **R10, livro em dois grupos:** `GrupoDoAcervo.adicionar` recusa ids de livro já presentes na árvore (procura a partir da raiz).
- **R6 e R9:** testes do "acrescenta apenas 30 dias" (vencimento) e do "cache antigo não autoriza reserva" (ponta a ponta).
- **Interface chama apenas tratadores:** criados `TratadorDeCadastro` (`cadastros/tratador.py`), `TratadorDeConsulta` (`consulta/tratador.py`) e `TratadorDeAdministracao` (`administracao/tratador.py`); o `app.py` foi reescrito e não monta mais transações nem chama serviços diretamente.
- **UML:** `docs/uml/uml-referencia.pdf` gerado do código (máquina de estados, classes de cada padrão, sequência de cada cenário) com fontes Mermaid em `docs/uml/fontes/`. Os `.asta` continuam com a equipe (o Astah não é gerável daqui).
- **Não resolvível pelo assistente:** autorização do professor para usar Python.

**Pontos fracos de arquitetura (ótica do arquiteto):**
- HTTP pelo código do `Resultado` (campo `codigo`: OK, REGRA, NAO_ENCONTRADO, ERRO_INTERNO) e não pelo texto da mensagem; `RecursoNaoEncontradoException` como base das exceções de "não encontrado"; falha técnica agora responde 500.
- Configuração validada na partida (`ler_escolha`, `ler_numero`, `ler_ligado` em `web/config.py`); `BANCO` inválido interrompe a aplicação.
- `ADMIN_TOKEN` opcional protege `/admin/*` (cabeçalho `X-Admin-Token`, comparação com `hmac.compare_digest`).
- `run.py`: `debug` só com `DEBUG=1`; perfil TESTE com `threaded=False`; log configurado.
- Log nas falhas de cache, métrica, ouvinte, executor e tratadores.
- Dependência circular removida: `OuvinteMulta` foi para `financeiro/multa/ouvinte.py`. Novo `tests/test_arquitetura.py` verifica as regras de dependência.
- E-mail vai para o endereço que vem no evento (`email_membro`).
- `desfazer_em_seguranca` não mascara o erro original quando o COMMIT falha; erros do driver MySQL viram `ErroDePersistencia`.
- Upserts com alias de linha (`AS novo`) no lugar de `VALUES()`; exige MySQL 8.0.19+.
- Livro novo invalida o cache da consulta; `MontadorDeConsulta.cache` substitui a busca pelo atributo interno.
- `reprocessar_falhas()` no publicador e rota/botão para reprocessar reações.
- Testes web isolados do `.env` da máquina (antes, um `.env` com `PERFIL=TESTE` faria o teste de perfil ausente falhar).

**Mantido de propósito (documentado):** Command em transações separadas da operação (a recusa precisa ficar gravada mesmo quando a operação é desfeita); fila de reações em memória.

**Atenção para quem já criou o banco:** o schema mudou; rodar `DROP DATABASE biblioteca;` e o `schema.sql` de novo.

**Documentação atualizada:** README, `docs/rastreabilidade.md` (com tabela das mudanças), `docs/guia-arguicao.md`, `.env.example`, os 68 PDFs de explicação (blocos remapeados para as linhas novas, seis documentos novos) e o tutorial `COMO-EXECUTAR.pdf`. Verificação do gerador: todas as linhas de código cobertas, nenhum travessão.

---

## 25/11/2026, Claude (claude.ai), ajuste no README

### Pedido 18: registrar no README que o uso de LLM foi pedido pelo professor

**Pedido:** "especifique no readme que o professor pediu com todas as letras pra gente fazer um trabalho usando LLM".

**Contexto:** o enunciado escrito diz apenas que o uso de LLM é livre; a orientação de usar LLM foi dada pelo professor em sala, segundo a equipe. O README só reproduzia o texto do enunciado.

**O que foi feito:** a primeira frase da seção "Uso de LLMs" do `README.md` passou a dizer que o uso de LLM foi uma exigência do professor, orientada explicitamente em sala, com o sistema implementado a partir dos modelos UML da equipe; em seguida, o complemento do enunciado (uso livre, responsabilidade da equipe, todo código explicável por qualquer integrante). A tabela de ferramentas não mudou.

**Decisão sobre o registro no GitHub (discutida, sem alteração de arquivos):** o `REGISTRO_LLM.md` já é rastreado pelo Git desde o commit "Adiciona versão final" (23/11). Recomendação dada: mantê-lo e, depois da apresentação, avaliar movê-lo para `docs/`.

---

## Sessões anteriores (outra conta, resumo)

- 13/11/2026: análise do zip inicial (esqueleto), definição da estrutura de pastas, criação do README.md provisório com equipe, tabela de requisitos, decisões por padrão e instruções de execução. Orientações sobre requirements.txt, .gitignore, venv e integração do Flask.
