# Guia de arguição e demonstração

Uso interno da equipe. A nota individual multiplica a da equipe por 1,0 / 0,7 / 0,4 / 0, conforme a segurança na explicação de QUALQUER parte do código. Este guia resume, por padrão, onde está cada papel e os porquês que costumam ser perguntados.

## Os porquês por padrão

**R1 State** (`dominio/estados/`)
- Por que a recusa fica na classe base? Para o proibido ser impossível por omissão: um estado só sobrescreve o que é válido nele; "reservar em reparo" nem existe como código.
- Por que `Renovado` herda de `Emprestado`? A guarda `num_renovacoes < 2` mora em UM método; renovar de novo e devolver funcionam igual nos dois estados.
- Por que a guarda vem antes de qualquer alteração? Recusa deixa o livro intacto (teste da terceira renovação confere vencimento e contador).
- Por que instância única por estado? Estados não têm atributos; `__deepcopy__` devolve `self` para o snapshot da persistência não duplicá-los.

**R2 Strategy** (`financeiro/multa/`)
- Por que a `Multa` grava valor E política? Não retroatividade: trocar a política vigente não recalcula multas emitidas.
- Por que `Decimal` criado de string? Float carrega imprecisão binária; dinheiro exige escala 2 exata (`quantize` com ROUND_HALF_UP).
- Onde a política vigente é escolhida? `ConfiguracaoAdministrativa`; id inexistente é recusado AO SALVAR, nunca no cálculo.

**R3 Adapter** (`financeiro/bancos/`)
- O que é cada papel? Target: `GatewayDeCobranca` e `ReceptorDePagamento`; Adaptee: `ApiBancoA`/`ApiBancoB`; Adapter: `AdaptadorBancoA`/`B`.
- Onde mora a conversão? Só no adaptador (centavos x decimal, nosso número x txid, vocabulário de status, webhook x notificação). O Financeiro não tem if por banco.
- Onde fica a idempotência da quitação? No `ServicoDeQuitacao` (`quitar_se_aberta`), não no adaptador: é regra institucional, vale para qualquer banco.

**R4 Facade** (`circulacao/fachada.py`)
- O que a fachada NÃO faz? Regra de domínio: ela coordena (busca, delega ao `Livro`, grava, confirma). A regra fica no State.
- Por que devolve comprovantes (DTOs)? Nenhuma entidade ou coleção atravessa a fronteira; a web não consegue burlar a fachada.
- Como é a atomicidade? Uma unidade de trabalho por operação; qualquer exceção leva a `desfazer()` (teste: membro inexistente não grava nada).

**R5 Observer** (`circulacao/eventos/`)
- Por que publicar DEPOIS do commit? Reação nunca roda para devolução que não foi gravada.
- Por que o evento carrega tudo (modelo push)? O empréstimo ativo é encerrado na devolução; o ouvinte não teria onde consultar depois.
- O que acontece se o e-mail cair? O publicador isola cada ouvinte: a falha vai para a fila de reenvio e os demais são notificados.

**R6 Command** (`circulacao/solicitacoes/`)
- De onde vem o id? Do cliente (UUID), para o REENVIO carregar o mesmo id; é isso que torna o reenvio detectável.
- Por que a recusa de regra é resultado FINAL? Terceira renovação recusada continua recusada no reenvio, sem reexecutar; falha TÉCNICA, ao contrário, libera o id para nova tentativa.
- Por que não há desfazer? Entrega física de livro não é revertida por software (decisão do material).

**R7 Template Method** (`cadastros/`)
- Onde mora a ordem dos passos? Só em `CadastroBase.incluir()`; teste confere que nenhum concreto o sobrescreve. `@typing.final` documenta o combinado (o Python não tem final de verdade).
- Qual é o gancho? `verificar_pre_requisitos`, vazio por padrão; `CadastroDeMembro` o sobrescreve exigindo Pessoa cadastrada (cenário do CPF 999).
- Por que EXISTENTE não revalida? Idempotência do cadastro: dados repetidos devolvem o registro, sem regravar.

**R8 Abstract Factory** (`persistencia/`)
- Onde a família é escolhida? UMA vez, no composition root (`create_app` / fixture), pelo `ConfiguradorDePersistencia`; perfil ausente interrompe, nunca há escolha por omissão.
- Por que os repositórios recebem a unidade de trabalho? Para escreverem pela MESMA conexão: livro + movimentação num único COMMIT.
- Como a família em memória simula o ROLLBACK? Snapshot da base na criação; `desfazer()` restaura.

**R9 Decorator** (`consulta/`)
- Por que decorator e não herança? Medição e cache são combináveis em qualquer ordem e quantidade sem alterar a consulta básica; a composição é por configuração (montador).
- Por que o cache não guarda disponibilidade? `MetadadosLivro` só tem id e título; reserva consulta a fonte autoritativa (sequência 9.2: cache respondeu, e a reserva ainda foi recusada pelo State).
- O que acontece se métrica/cache falharem? Nunca derrubam a consulta: métrica é engolida, cache delega direto à fonte.

**R10 Composite** (`dominio/organizacao/`)
- Onde moram as invariantes? No composto (`GrupoDoAcervo.adicionar/remover`): ciclo e pai duplicado são recusados lá; `mover` com falha devolve o componente à origem.
- Por que o item referencia o Livro pelo id? Mover de seção não toca id, estado nem empréstimos; organização e circulação são separadas.
- Como a profundidade cresce sem novas classes? O tipo (UNIDADE/SECAO/SUBSECAO) é atributo, e a recursão trata grupo e folha pela mesma interface.

## Alteração ao vivo (treinar ANTES, com cronômetro)

1. **Nova política de multa** (a mais provável): criar `MultaEmDobro` em `politicas.py` (id "DOBRO", `calcular = 2.00 * dias`), acrescentar a instância na tupla do `SeletorDePolitica.__init__`. Nada mais muda; `/admin/politica {"id": "DOBRO"}` já funciona.
2. **Novo ouvinte de devolução**: classe com `ao_devolver(evento)` em `ouvintes.py` e um `publicador.registrar(...)` no `create_app`. O tratador não muda.
3. **Novo estado do livro** (menos provável): classe em `concretos.py` + valor no enum + transição no estado de origem.
4. **Nova política de validação de cadastro**: sobrescrever `validar` ou o gancho no cadastro concreto.

## Roteiro da demonstração (5 min)

1. `pytest` (meio minuto): 73 verdes.
2. Página web (perfil PRODUCAO; plano B: PERFIL=TESTE): cadastrar pessoa, membro, livro; reservar, emprestar, renovar, consultar situação.
3. Devolver e inspecionar; mostrar `/metricas`: devolução, inspeção agendada, e-mail; trocar política e simular multa com 5 dias.
4. Consultar o catálogo duas vezes e mostrar cache_acertos em `/metricas`.
5. Encerrar citando a rastreabilidade e o REGISTRO_LLM.

## Checklist do UML (Astah)

- Diagrama de classes por padrão (10), espelhando os nomes do código: as figuras do PDF de soluções são a referência, trocando Estudante por Membro e os pontos registrados na rastreabilidade.
- Máquina de estados do `Livro` (7 estados, eventos do código).
- Sequências: terceira renovação recusada; devolução com reações; consulta com cache + reserva recusada.
- Exportar .asta e PDF para `docs/uml/`.
