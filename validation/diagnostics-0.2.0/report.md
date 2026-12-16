# TR Generator 0.2.0: relatório técnico

Data: **16/12/2026**. Branch: `development/diagnostics-and-symbolic-requirements`.

**Os 65 alvos conhecidos foram preservados: 61 concretos e quatro simbólicos.
Nove lacunas de schema agora possuem diagnóstico específico. A extração permanece
incompleta. A identidade recursiva continua sendo caminho de instância.**

## 1. Escopo e preservação

Esta etapa modifica exclusivamente o TR Generator e suas evidências. Não acessa
a implementação da API, executa HTTP, avalia suítes executadas ou introduz novos
critérios. O comparador desta pasta compara catálogos com o oráculo congelado;
não constitui um TR Evaluator.

| Referência | Commit |
|---|---|
| main / implementação 0.1.0 preservada | `e8a9318a0f46eb5bc6b2cd62b32e5bf43e312fd4` |
| Validação publicada, base da nova branch | `d41ac7cbde378d9395149428b2b98835cee5bd8a` |
| Primeiro oráculo congelado | `56c46d74f5892657f924432aaedb30acfacb60ed` |
| Implementação 0.2.0 verificada | `1f2d974e79195aefada0b577debcb7db76edcb6c` |

Os **30 arquivos** de `validation/mini-experiment/` foram comparados byte a byte
com a base publicada; as **29 entradas** de seu SHA256SUMS foram conferidas.
Nenhum foi modificado. Não houve merge na main ou na branch anterior. Os commits
desta etapa usam Gabriel Sorensen como autor, sem coautor.

A publicação foi confirmada no GitHub no commit de evidências
`58a83aa856ea1d9012e1e2d77f8e84206d1a7c0c`; as referências remotas main e
validation continuaram nos commits acima. Veja remote-verification.json.

Reutilizamos a especificação preservada, sem buscar uma versão móvel:

- Arquivo: `../mini-experiment/input/openapi.original.json`, **4.932 bytes**, OpenAPI 3.0.1.
- SHA-256: `ee95543b218862e1f30e0864ed51a8378d08930cf075043aee283ccaa42c3dda`.
- Origem: `SorensenG/llm-rest-api-test-evaluation`, commit registrado
  `b381e6c6f7c95a88139b8864298ece9b0af4d11a`.
- Última alteração do arquivo registrada: `a07372bb22e59d2002f61db2137ac13e6a179900`.

A [proveniência original](../mini-experiment/provenance.json) continua intacta.
Esta é uma regressão contra o **mesmo oráculo congelado**, não um novo experimento
cego nem uma revisão independente por outro pesquisador.

## 2. Melhorias implementadas

### 2.1 Ausência de nomes não significa objeto vazio

Exemplo real: GET `/api/project/{code}`, resposta 200/application/json:

```json
{"type":"object"}
```

Não existem nomes para gerar TRs, mas também não há restrição que obrigue o objeto
a ter zero campos. Agora emitimos `response_object_properties_undetermined`, com
operação, status, mídia e caminho de instância. O critério fica incompleto.
Não inferimos Project pelo endpoint ou por sua existência em components.

Casos distintos, definidos manualmente nos novos testes:

| Schema/constructo | Tratamento |
|---|---|
| `type: object`, `{}`, schema 3.1 `true` | Propriedades indeterminadas; warning que afeta completude |
| `additionalProperties: false`, sem nomes/padrões permitidos | Ramo objeto restrito a zero propriedades; informação response_object_restricted_empty |
| `maxProperties: 0` | Restrição de zero campos; não cria teste de valor-limite |
| Restrição vazia com required/minProperties contraditório | response_object_constraints_conflict; não afirmar objeto vazio viável |
| Propriedade id documentada com maxProperties:0 | TR de id mantido; response_declared_properties_unobtainable e incompletude |
| Schema ausente no Media Type Object | response_schema_missing agora afeta completude |
| Array 3.1 sem items | response_array_items_undetermined, salvo maxItems:0 |
| Tipo primitivo | Sem obrigação de propriedade de objeto |
| Schema 3.1 `false` | Diagnóstico anterior preservado: não admite instância; não é chamado objeto vazio |

O fechamento descreve uma restrição do ramo objeto, não prova geral de
satisfatibilidade ou existência de resposta. Nenhum requisito original é apagado
para melhorar contagens.

Referências e allOf são combinados no mesmo ponto de instância, inclusive em
propriedades aninhadas. Em oneOf/anyOf, um ramo genérico não é ocultado por outro
ramo com nomes. additionalProperties fecha seu próprio Schema Object, não a união
de allOf. As diferenças de `$ref` entre OpenAPI 3.0 e 3.1 são preservadas.

Em 3.1, unevaluatedProperties:false recebe a inferência limitada de zero chaves
quando não existem declarações ou outros avaliadores de propriedades. Não há
solver geral de satisfatibilidade ou de anotações JSON Schema. Const/enum/exemplos
não são usados para inventar propriedades. A análise de diagnóstico possui um
limite explícito de 256 passos por schema de resposta; atingi-lo não trunca o
extrator de TRs e gera response_shape_analysis_limit, com incompletude.

### 2.2 Partições concretas e simbólicas

Cada requisito permanece na sua posição original em `requirements[criterion]`.
Acrescentamos `kind: concrete|symbolic` e `symbolic_reasons`, sem alterar campos
anteriores. `counts_by_kind`, `totals_by_kind` e `requirement_ids_by_kind` expõem
partições disjuntas/exaustivas referenciando os mesmos IDs.

| Elemento | Classificação |
|---|---|
| Media key com `*` | Simbólica: wildcard_media_type |
| Seletor 2XX/4XX/etc. | Simbólico: status_range, sem inventar 100 códigos |
| default | Simbólico: default_response, sem inferir automaticamente classe de erro |
| Propriedade sob seletor/mídia simbólicos | Herda os motivos do seu escopo |
| Mídia concreta documentada sob range/default | Continua concreta em Output Content-Type, cujo escopo é a operação |
| Classes successful/erroneous | Categorias semânticas concretas; evidência assumed/documented preservada |

Concreto significa alvo não simbólico nesta classificação, não observado, viável
ou plenamente documentado. Os símbolos não foram descartados ou expandidos e
não foi escolhido um denominador de avaliação.

Os quatro símbolos reais são `*/*` em DELETE `/api/project/{code}`, POST e DELETE
`/api/problem/{code}`, DELETE `/api/problem/{code}/all`. Esta API não tem
ranges/default; uma fixture independente testa esses casos, incluindo razões
combinadas: **20 TRs, 12 concretos e oito simbólicos**, esperados manualmente.

### 2.3 Ciclo contextualizado

O aviso anterior apontava apenas `/components/schemas/Problem`. Agora acrescenta:

| Campo | Valor efetivamente extraído |
|---|---|
| Operação | GET `/api/problem/{code}` |
| Resposta / mídia | 200 / application/json |
| Caminho interrompido | `[].project.problem[]` |
| Uso da referência | `/components/schemas/Project/properties/problem/items/$ref` |
| Destino | `/components/schemas/Problem` |

O JSON usa tokens tipados; `[]` acima é uma abreviação didática. Os oito TRs
visitados continuam intactos e incompletos. Contextos diferentes participam da
deduplicação, preservando usos da mesma definição em operações/respostas/mídias
ou caminhos distintos. O diagnóstico de profundidade também recebe contexto.

### 2.4 Ausência documental de erros continua distinta de impossibilidade

As nove operações só documentam 200. Mantemos nove classes successful e não
sintetizamos erroneous. Os nove avisos informativos agora registram a operação,
`documented_response_selectors: ["200"]`, `runtime_error_possibility: unknown`
e `error_class_synthesized: false`.

O catálogo declara `runtime_behavior_assessed: false`. A completude documental
de classes não demonstra que 4XX/5XX sejam impossíveis ou que nove classes sejam
o universo real de resultados. Não executamos HTTP nem acrescentamos erros ao
contrato. Continuam apenas duas categorias: 2XX e a união 4XX/5XX.

## 3. Comparação integral antes/depois

| Critério | Oráculo = antes = depois | Concretos | Simbólicos | Completude antes → depois |
|---|---:|---:|---:|---|
| Path | 5 | 5 | 0 | completa → completa |
| Operation | 9 | 9 | 0 | completa → completa |
| Parameter | 11 | 11 | 0 | completa → completa |
| Parameter Value | 0 | 0 | 0 | completa → completa |
| Input Content-Type | 4 | 4 | 0 | completa → completa |
| Status Code Class | 9 | 9 | 0 | completa → completa |
| Status Code | 9 | 9 | 0 | completa → completa |
| Response Body Properties | 8 | 8 | 0 | incompleta → incompleta |
| Output Content-Type | 10 | 6 | 4 | incompleta → incompleta |
| **Total nominal** | **65** | **61** | **4** | **incompleta → incompleta** |

O comparador, que não importa o extrator, verificou os conjuntos semânticos contra
o oráculo: **65 coincidências, zero extras e zero ausentes no universo conhecido**.
Também comparou integralmente id, criterion, path, method, target, sources e
metadata de cada registro: todos idênticos. As **90 ocorrências de ponteiros de
origem** continuam válidas.

Isso demonstra preservação dos alvos conhecidos, não ausência de falsos negativos
em partes indeterminadas. O contrato não permite enumerar os campos dos nove
schemas genéricos nem, sob a identidade atual, todos os caminhos recursivos.

| Estrutura/metadado | Antes | Depois |
|---|---|---|
| generator_version | 0.1.0 | 0.2.0 |
| extraction_policy_version | 1.0.0 | 1.1.0 por diagnóstico/relato |
| Identidade usada no hash | política 1.0.0 | mesma; campo requirement_identity_policy_version explícito |
| catalog_format_version | Ausente | 1.1.0 |
| Configuração | max_schema_depth:64 | Mesmo limite; instance_path e limite diagnóstico 256 explícitos |
| Registro de TR | Campos originais | Mesmos campos + kind + symbolic_reasons |
| Partições e contagens por tipo | Ausentes | Presentes, sem alterar counts/total |
| Metadados antigos de TR | Originais | Idênticos, inclusive required e basis |
| Completude | status/flags | Mesmos valores nesta API + escopo e runtime não avaliado |

O catálogo completo em bytes muda pelas adições acima. Seus IDs não incluem a
política de relato 1.1.0: o objeto do hash mantém policy_version:1.0.0. Assim,
uma melhoria de relato não é tratada como mudança de identidade científica.

## 4. Auditoria de todos os diagnósticos

| Código | Antes | Depois | Investigação |
|---|---:|---:|---|
| circular_schema_reference | 1 | 1 | Mesmo ciclo; contexto e ponteiro de uso conferidos |
| wildcard_media_type | 4 | 4 | Mesmos quatro `*/*`; nenhum formato concreto inferido |
| error_response_undocumented | 9 | 9 | Mesmo limite documental; contexto runtime desconhecido |
| response_object_properties_undetermined | 0 | 9 | Cada origem é exatamente `{"type":"object"}` |
| **Total** | **14** | **23** | **14 preservados, dez enriquecidos, nove adicionados** |

Warnings: cinco → 14. Informações: nove → nove. Erros: zero → zero.
Os campos antigos dos 14 diagnósticos continuam idênticos; nenhum foi removido.

Todos os nove novos avisos ocorrem na raiz do schema da resposta:

| Operação | Status | Mídia |
|---|---|---|
| GET `/api/project/{code}` | 200 | application/json |
| GET `/api/project/{code}` | 200 | application/xml |
| PUT `/api/project/{code}` | 200 | application/json |
| DELETE `/api/project/{code}` | 200 | `*/*` |
| POST `/api/subproblem` | 200 | application/json |
| POST `/api/project` | 200 | application/json |
| POST `/api/problem/{code}` | 200 | `*/*` |
| DELETE `/api/problem/{code}` | 200 | `*/*` |
| DELETE `/api/problem/{code}/all` | 200 | `*/*` |

`comparison.json` contém os registros completos. `expected-additions.json` registra
os contextos esperados, transcritos da auditoria publicada, sem derivação pelo
extrator. Não houve divergência nesses contextos.

A flag de propriedades já era falsa pelo ciclo; acrescentar nove causas não
muda seu valor nesta API. Os testes isolados confirmam que um objeto genérico,
mesmo sem ciclo, agora gera sua própria incompletude.

## 5. Investigação de identidades recursivas

O [estudo completo](../../docs/recursive-properties.md) parte do §3.2 e Figura 2
de Martin-Lopez et al. O artigo exige propriedades opcionais, como album de Song,
e admite aplicação a respostas específicas, mas não formaliza ciclos e aliases.
As alternativas seguintes são interpretações de implementação, não regras
atribuídas aos autores.

| Abordagem | Benefício | Limitação para o denominador/futuro matching |
|---|---|---|
| Caminho de instância, atual | Distingue left.id e right.id | Pode admitir infinitos caminhos; o corte mantém um prefixo conhecido |
| Declaração por ponteiro no escopo da resposta, proposta | Grafo finito; declaração contada uma vez | Colapsa posições e depende da organização do schema; precisa mapear ocorrências a declarações |

No mini-experimento, ambas as enumerações manuais têm oito propriedades porque
Problem e Project aparecem uma vez antes do retorno. Essa coincidência não prova
equivalência. No exemplo discriminante Wrapper.left/right → Node(id, child→Node),
a identidade atual retém seis caminhos e a proposta teria quatro declarações por
escopo. Sem corte, caminhos seriam potencialmente infinitos; com k níveis de
Node por lado, seriam 2 + 4k. Isso mudaria o denominador das comparações futuras.

O teste atual exercita oito escopos: **48 requisitos por caminho, 16 cortes com
contextos distintos**. Os quatro da alternativa são uma enumeração manual de
estudo, não resultado de um modo alternativo executado. Não alteramos a política
atual nem implementamos matching de respostas ou um switch de identidade.

## 6. Validação efetivamente executada

Ambiente local: Python **3.12.14**, pytest **8.4.2**, Ruff **0.14.8**,
jsonschema **4.25.1**, PyYAML **6.0.3**, macOS arm64. Comandos e logs completos
estão em execution.json e actual/.

| Verificação | Resultado observado |
|---|---|
| Testes originais, arquivos sem alterações | **112 passed** |
| Suíte completa, 50 casos novos | **162 passed** |
| Ruff check / format check | Passaram |
| CLI JSON preservado | Exit 1 esperado; catálogo incompleto exportado |
| Repetição, PYTHONHASHSEED 0 e 17 | Catálogo e resumo idênticos byte a byte |
| CLI YAML, controle de serialização da mesma especificação | Exit 1; igual ao JSON exceto SHA-256 dos bytes de entrada |
| Build do wheel e instalação offline em venv novo | Concluídos |
| CLI do wheel fora do checkout | Versão 0.2.0; catálogo idêntico ao checkout |
| Integridade anterior | 30 arquivos iguais à base; 29 hashes conferidos |
| GitHub Actions, Python 3.12 / 3.13 / 3.14 | Os três jobs passaram no commit de evidências 58a83aa |

Execução remota verificada: [Actions 49845821427](https://github.com/SorensenG/openapi-test-requirements/actions/runs/49845821427).
Os logs locais e o registro remoto são evidências distintas; não atribuímos ao
ambiente local versões de Python que só foram verificadas no CI.

O primeiro lote de 33 testes novos foi executado antes da implementação: 29
falharam e quatro já passavam. Casos posteriores também reproduziram falhas
antes das correções. Os dois commits de testes precedem o commit de implementação.
Expectativas são manuais e cobrem fechamento/conflitos, genéricos, composição
aninhada, referências, visibilidade, ciclos/profundidade, símbolos e erros.

Também reexecutamos o corpus público já fixado, sem atualizar fontes:

| Entrada | Total anterior = atual | Status anterior = atual | Repetição idêntica |
|---|---:|---|---|
| OAI 3.1 mega | 4 | incompleto | sim |
| OAI Petstore expanded | 45 | incompleto | sim |
| OAI Petstore | 33 | incompleto | sim |
| Restats Petstore, Swagger 2 | 0 | inválido, rejeição esperada | sim |

Contagens e números de diagnósticos não mudaram; alguns avisos documentais
ganharam contexto. Veja public-comparison.json e actual/public-corpus.stdout.txt.
Não repetimos a comparação com o parser Restats nesta etapa, não executamos a
API e não concluímos uma nova revisão humana do oráculo.

## 7. Decisões para aprovação do orientador e limitações

- **Identidade recursiva:** escolher caminho, declaração ou outra formalização,
  tratando reúso, schemas inline e composição. Se caminho, aprovar corte/limite
  e como distinguir prefixo conhecido de universo completo.
- **Escopo:** confirmar a unidade operação/resposta/mídia e manter propriedades
  opcionais, distinguindo requiredness local de obrigatoriedade global.
- **Símbolos/denominador:** definir como relatar padrões, seletores sobrepostos
  e lacunas. Remover quatro símbolos não torna 61 um denominador completo.
  Precedência código/range/default e wildcard matching exigem formalização futura.
- **Classes documentais:** confirmar 2XX versus 4XX∪5XX, sucesso assumido e
  default, explicitando sempre a possibilidade desconhecida de erros em execução.
- **Feasibilidade:** decidir se estudos posteriores excluirão ramos inviáveis.
  A política atual retém nomes sintáticos e diagnostica contradições óbvias;
  não prova satisfatibilidade geral ou alcançabilidade.

Continuam sem suporte resolução externa, anchors/dynamicRef, rebasing de `$id`,
dialetos personalizados, vários aplicadores JSON Schema, callbacks e webhooks.
A análise de forma é conservadora e limitada explicitamente. Não recupera campos
faltantes do contrato nem fecha o universo de propriedades recursivas. Nenhuma
decisão pendente foi adotada como nova identidade nesta branch.

## 8. Arquivos e reprodução

- [Catálogo completo](actual/catalog.json) e [resumo legível](actual/summary.txt).
- [Comparação detalhada](comparison.json) e [contagens](counts.csv).
- [Expectativas desta etapa](expected-additions.json) e [oráculo anterior](../mini-experiment/expected-requirements.json).
- [Execução](execution.json), [wheel](packaging.json), [corpus público](public-comparison.json).
- [Estudo/decisões](../../docs/recursive-properties.md), [política](../../docs/methodology.md), [formato](../../docs/catalog-format.md).
- [Relatório anterior preservado](../mini-experiment/report.md).

```bash
python -m pip install -r requirements-dev.lock
python -m pip install --no-deps --no-build-isolation -e .
python validation/diagnostics-0.2.0/run_validation.py --ruff ruff
python validation/diagnostics-0.2.0/compare_evidence.py
shasum -a 256 -c validation/mini-experiment/SHA256SUMS
```

Os scripts novos escrevem somente esta pasta. O YAML é controle de serialização;
seu hash deve diferir. O verify_evidence.py anterior verifica propositalmente os
hashes do algoritmo 0.1.0 e deve ser repetido em checkout separado da validação.
Não atualize os hashes antigos para fazê-lo passar com uma implementação nova.

Referências: [Martin-Lopez et al. (2019), §3.2](https://personal.us.es/sergiosegura/files/papers/martin-lopez19-atest.pdf),
[OpenAPI 3.0.4](https://spec.openapis.org/oas/v3.0.4.html),
[OpenAPI 3.1.1](https://spec.openapis.org/oas/v3.1.1.html),
[JSON Schema Core 2020-12, §§10.3.2 e 11.3](https://json-schema.org/draft/2020-12/json-schema-core).
