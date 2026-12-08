# Validação científica inicial — OpenAPI do mini-experimento

**Resultado: as 65 entradas do catálogo coincidiram com os 65 alvos do oráculo
pré-registrado. A extração permanece incompleta e depende de revisão humana.**

Não foram encontrados requisitos extras ou ausentes **em relação ao conjunto
finito definido pela política 1.0.0**. Isso não comprova que o contrato descreva
todas as respostas possíveis do serviço ou que o universo completo do artigo
tenha sido recuperado. Há quatro mídias curinga, uma referência circular e nove
schemas de resposta sem propriedades nomeadas.

O algoritmo, suas regras e os testes existentes foram preservados. Esta etapa
produziu somente evidências e documentos na branch
`validation/mini-experiment-openapi`. Nenhuma alteração foi aplicada à `main`,
nenhum endpoint da API sob teste foi chamado e nenhum avaliador de suítes foi desenvolvido.

## 1. Fonte e versão preservadas

| Item | Identificação |
|---|---|
| API | Relationship Application API; project-api; versão 0.0.1 |
| OpenAPI | 3.0.1 |
| Origem | [api/openapi.json no commit preservado](https://github.com/SorensenG/llm-rest-api-test-evaluation/blob/b381e6c6f7c95a88139b8864298ece9b0af4d11a/api/openapi.json) |
| Commit da branch de origem | `b381e6c6f7c95a88139b8864298ece9b0af4d11a` |
| Última modificação do arquivo | `a07372bb22e59d2002f61db2137ac13e6a179900` |
| Git blob SHA-1 | `978ddc85d7500d6d8491cdec422c7afaa3c0fc0d` |
| Tamanho original | 4.932 bytes |
| Algoritmo congelado | Commit `e8a9318a0f46eb5bc6b2cd62b32e5bf43e312fd4`; software 0.1.0 |
| Política/configuração | 1.0.0; profundidade máxima 64 |
| Oráculo congelado antes da execução | Commit `56c46d74f5892657f924432aaedb30acfacb60ed` |

SHA-256 do OpenAPI original:

```text
ee95543b218862e1f30e0864ed51a8378d08930cf075043aee283ccaa42c3dda
```

O [arquivo preservado](input/openapi.original.json) contém os bytes originais,
incluindo espaçamento, quebras de linha e textos em coreano. Não houve conversão
ou correção do JSON. O SHA-256 e o Git blob foram conferidos separadamente.
O commit de origem identifica a revisão consultada; o commit de última
modificação informa quando esse arquivo mudou pela última vez. São informações
diferentes, ambas registradas em [provenance.json](provenance.json).

## 2. Como o esperado foi definido

Primeiro lemos a especificação e o artigo de Martin-Lopez et al. (2019), §§3.1 e
3.2. A política existente foi consultada para resolver identidades que o artigo
não formaliza completamente: corpo único, escopo operação/resposta/mídia e corte
de recursão. Esses critérios de comparação não foram alterados para esta API.

Depois escrevemos, explicitamente, os 65 alvos e seus JSON Pointers em
[expected-requirements.json](expected-requirements.json), sem gerar esse esperado
por uma rotina de extração e sem consultar o resultado desta execução. O
[protocolo](protocol.md), o oráculo e seus hashes foram commitados antes do CLI.
Só então extraímos e comparamos os conjuntos completos.

**Limite de independência:** o mesmo agente participou da implementação e desta
análise. A enumeração é independente da saída observada nesta etapa, mas não há
independência de autoria, cegamento completo ou revisão por uma segunda pessoa.
O oráculo é uma proposta verificável para Gabriel e seu orientador revisarem.

## 3. Resultado comparativo

| Critério | Esperado | Extraído | Extras | Ausentes | Interpretação |
|---|---:|---:|---:|---:|---|
| Path Coverage | 5 | 5 | 0 | 0 | Conjunto documentado conferido |
| Operation Coverage | 9 | 9 | 0 | 0 | Conjunto documentado conferido |
| Parameter Coverage | 11 | 11 | 0 | 0 | Sete parâmetros de caminho e quatro corpos |
| Parameter Value Coverage | 0 | 0 | 0 | 0 | Nenhum enum/booleano; não aplicar uma taxa com denominador zero |
| Input Content-Type Coverage | 4 | 4 | 0 | 0 | JSON em quatro operações diferentes |
| Status Code Class Coverage | 9 | 9 | 0 | 0 | Somente sucesso documentado; capacidade de erro desconhecida |
| Status Code Coverage | 9 | 9 | 0 | 0 | Somente 200 documentado, por operação |
| Response Body Properties Coverage | 8 | 8 | 0 | 0 | Prefixo conhecido; recursão e schemas subespecificados |
| Output Content-Type Coverage | 10 | 10 | 0 | 0 | Seis pares concretos e quatro padrões; incompleto |
| **Total nominal** | **65** | **65** | **0** | **0** | **Concordância do conjunto conhecido, sem aprovação científica automática** |

Os arquivos [comparison.json](comparison.json) e
[comparison-counts.csv](comparison-counts.csv) registram as diferenças de
conjuntos, não apenas essas somas. O [catálogo completo](actual/catalog.json)
preserva todos os IDs, alvos, fontes, metadados e diagnósticos do gerador.

O processo terminou com código **1**, pois `completeness.status` é `incomplete`.
Isso não foi uma falha de execução. Os critérios incompletos são
`response_body_property` e `output_content_type`; os demais são completos
**somente em relação ao universo declarado pela política**.

## 4. Aplicação dos nove critérios

### 4.1 Path Coverage — cinco caminhos

O §3.1 do artigo considera os caminhos da API. Um valor concreto de `{code}`
não cria um novo caminho no catálogo. Contamos as cinco chaves em `paths`:

| ID manual | Caminho |
|---|---|
| PATH-01 | `/api/project/{code}` |
| PATH-02 | `/api/subproblem` |
| PATH-03 | `/api/project` |
| PATH-04 | `/api/problem/{code}` |
| PATH-05 | `/api/problem/{code}/all` |

Por exemplo, PATH-01 é sustentado por `/paths/~1api~1project~1{code}`. `~1` é a
forma de representar `/` dentro de um token JSON Pointer. Não foram criados
requisitos para servidores, tags ou nomes de controllers.

### 4.2 Operation Coverage — nove operações

Ainda no §3.1, uma operação combina caminho e método. Ter GET em um caminho não
substitui seu PUT ou DELETE. A leitura independente resultou nesta lista:

| ID | Operação | operationId original |
|---|---|---|
| OP-01 | GET `/api/project/{code}` | getProject |
| OP-02 | PUT `/api/project/{code}` | updateProject |
| OP-03 | DELETE `/api/project/{code}` | deleteProject |
| OP-04 | POST `/api/subproblem` | saveSubProblem |
| OP-05 | POST `/api/project` | createProject |
| OP-06 | GET `/api/problem/{code}` | getProblemByCode |
| OP-07 | POST `/api/problem/{code}` | saveProblem |
| OP-08 | DELETE `/api/problem/{code}` | deleteProblem |
| OP-09 | DELETE `/api/problem/{code}/all` | deleteAllProblem |

Há três operações em cada um dos caminhos parametrizados principais e uma em
cada um dos outros três caminhos: `3 + 3 + 1 + 1 + 1 = 9`. O operationId ajuda a
ler a tabela, mas não faz parte da identidade do requisito.

### 4.3 Parameter Coverage — onze parâmetros

O §3.1 inclui parâmetros de cada operação; seu exemplo conta o corpo como um
parâmetro. Na política publicada, requestBody corresponde a um único `body/$body`.

| Operação | Parâmetros esperados | Quantidade |
|---|---|---:|
| OP-01 | path/code | 1 |
| OP-02 | path/code; body/$body | 2 |
| OP-03 | path/code | 1 |
| OP-04 | body/$body | 1 |
| OP-05 | body/$body | 1 |
| OP-06 | path/code | 1 |
| OP-07 | path/code; body/$body | 2 |
| OP-08 | path/code | 1 |
| OP-09 | path/code | 1 |
| **Total** | **7 ocorrências de path/code + 4 corpos** | **11** |

Este trecho real aparece nos parâmetros de GET `/api/project/{code}`:

```json
{"name":"code","in":"path","required":true,"schema":{"type":"string"}}
```

Fonte: `/paths/~1api~1project~1{code}/get/parameters/0`.
O mesmo nome `code` em outra operação constitui outro requisito. Os quatro
corpos são os de OP-02, OP-04, OP-05 e OP-07; todos são obrigatórios, assim como
os sete parâmetros de caminho. Não há parâmetros query, header ou cookie.

Os campos `Project.idx`, `Project.code`, `Project.title` e `Project.problem` não
viraram quatro parâmetros de corpo. Seu schema define o conteúdo de um corpo.
Também não foram criados requisitos de omissão de campos obrigatórios: isso
seria outro objetivo de teste, fora dos nove critérios pedidos.

### 4.4 Parameter Value Coverage — nenhum requisito aplicável

O §3.1 restringe o critério a domínios enum e booleanos. Não encontramos nenhum
desses domínios nos parâmetros ou na raiz dos corpos. Os corpos referenciam
objetos; os parâmetros de caminho são strings.

Há valores booleanos no documento, como `required: true` e este trecho real de
`/components/schemas/Project/properties/problem`:

```json
{"uniqueItems":true,"type":"array","items":{"$ref":"#/components/schemas/Problem"}}
```

`uniqueItems` é uma restrição do schema, não um parâmetro booleano. Limites de
comprimento e descrições textuais também não são enums. O conjunto esperado e o
extraído são ambos vazios. Isso não valida a capacidade positiva do extrator de
enums/booleanos, nem justifica declarar “100%” para um denominador zero.

### 4.5 Input Content-Type Coverage — quatro pares operação/mídia

Conforme §3.1, consideramos as representações aceitas para corpos. Na origem, o
requestBody de PUT `/api/project/{code}` contém:

```json
{"content":{"application/json":{"schema":{"$ref":"#/components/schemas/Project"}}},"required":true}
```

| ID manual | Operação | Mídia |
|---|---|---|
| ICT-01 | OP-02 | application/json |
| ICT-02 | OP-04 | application/json |
| ICT-03 | OP-05 | application/json |
| ICT-04 | OP-07 | application/json |

O total é quatro, embora exista um único nome de formato, porque o escopo é a
operação. Não há formato XML de entrada documentado. O XML da resposta de OP-01
não pode ser reutilizado como evidência de entrada.

### 4.6 Status Code Class Coverage — nove classes documentadas

O §3.2 distingue sucesso e erro, com no máximo duas classes por operação. A
política adotada usa 2XX como sucesso e 4XX/5XX juntos como erro, como no §5.2.

Cada operação documenta apenas uma resposta `200`; portanto SCL-01 a SCL-09
correspondem a `successful` em OP-01 a OP-09. Todos têm metadado `basis: documented`.
Não há 4XX, 5XX, ranges ou default no arquivo. Não foram sintetizadas nove classes
de erro adicionais.

O total nove é correto para o universo documentado da política. **Não prova que
as nove operações sejam incapazes de falhar.** O gerador informa a ausência de
erros documentados, mas marca o critério como completo nesse universo restrito.
Essa distinção precisa ser aprovada antes de utilizar o catálogo como referência.

### 4.7 Status Code Coverage — nove ocorrências de 200

No §3.2, o alvo é o código específico, em vez de sua classe. SC-01 a SC-09
correspondem a `200` em OP-01 a OP-09. A evidência de SC-05, por exemplo, é
`/paths/~1api~1project/post/responses/200`.

Não contamos apenas um `200` global: cada operação tem seu requisito. Também não
substituímos esse código por `201` por convenção de criação ou por conhecimento
do mini-experimento anterior. Esta análise usa exclusivamente o documento.
Uma possível divergência entre contrato e execução exigiria outra investigação.

As contagens de classes e códigos coincidirem aqui não torna os critérios
equivalentes. Isso decorre de cada operação ter um único status documentado.

### 4.8 Response Body Properties Coverage — oito propriedades conhecidas

O §3.2 inclui propriedades obrigatórias e opcionais dos objetos de resposta.
Somente uma combinação operação/resposta/mídia liga a resposta a propriedades
nomeadas: GET `/api/problem/{code}`, resposta 200, application/json. Seu schema é:

```json
{"type":"array","items":{"$ref":"#/components/schemas/Problem"}}
```

O restante do percurso está nos modelos originais:

```mermaid
flowchart TD
    R["GET de problemas: 200, JSON, array"] -->|items| A["Problem"]
    A -->|project| B["Project"]
    B -->|problem.items: retorno circular| A
```

O prefixo finito esperado pela política contém:

| ID | Caminho de instância | Declaração de origem | Obrigatório no pai imediato? |
|---|---|---|---|
| RBP-01 | `[].idx` | Problem.idx | Não |
| RBP-02 | `[].title` | Problem.title | Não |
| RBP-03 | `[].project` | Problem.project | Não |
| RBP-04 | `[].problemCode` | Problem.problemCode | Não |
| RBP-05 | `[].project.idx` | Project.idx | Não |
| RBP-06 | `[].project.code` | Project.code | Não |
| RBP-07 | `[].project.title` | Project.title | Sim |
| RBP-08 | `[].project.problem` | Project.problem | Não |

`[]` representa um elemento genérico do array, não um requisito por índice.
Contamos os containers `project` e `problem` e suas propriedades alcançadas;
o marcador items sozinho não é uma propriedade.

RBP-07 tem ID efetivamente extraído:

```text
tr:response_body_property:87d11c4cafcab0ae2aa3887b3a97606e23e3930954af8973d5a032f6faca3711
```

Suas fontes incluem `/components/schemas/Project/properties/title` e
`/components/schemas/Project/required/0`, além dos locais de uso das referências.
O metadado indica `required: true` no pai imediato. Como `Problem.project` é
opcional, isso não significa que toda resposta deva conter `project`.

O primeiro retorno a Problem ocorre em `[].project.problem[]`. A política corta
essa aresta e não enumera, por exemplo, `[].project.problem[].idx`. Esse é um
desdobramento permitido pela estrutura declarada, não um comportamento observado
da API. Sem uma identidade por declaração ou um limite explícito para caminhos
de instância, a expansão não teria um conjunto finito completo.

**Há outra lacuna importante:** os outros nove pares resposta/mídia usam somente
`{"type":"object"}`. Isso acontece até em GET `/api/project/{code}`. O gerador
não pode presumir que essa resposta use Project porque o endpoint se chama
project. A existência de um modelo em components também não o torna uma resposta
de todas as operações. Assim, não há nomes para extrair desses nove schemas,
mas também não há evidência de que suas respostas sejam vazias.

### 4.9 Output Content-Type Coverage — dez entradas, seis concretas

Pelo §3.2, o critério trata dos formatos das respostas. A política deduplica os
nomes dentro de cada operação. Nesta API cada operação tem somente uma resposta:

| IDs manuais | Operação | Mídias documentadas |
|---|---|---|
| OCT-01, OCT-02 | OP-01 | application/json; application/xml |
| OCT-03 | OP-02 | application/json |
| OCT-04 | OP-03 | `*/*` |
| OCT-05 | OP-04 | application/json |
| OCT-06 | OP-05 | application/json |
| OCT-07 | OP-06 | application/json |
| OCT-08 | OP-07 | `*/*` |
| OCT-09 | OP-08 | `*/*` |
| OCT-10 | OP-09 | `*/*` |

Temos cinco pares application/json, um application/xml e quatro padrões. O
OpenAPI permite media type ranges em content [R2, §4.7.17]. Porém `*/*` não
identifica um formato concreto retornável pelo serviço. O algoritmo preservou
os quatro padrões e emitiu quatro avisos; não inferiu JSON, XML, texto ou outro
tipo para substituí-los.

Portanto o total dez descreve entradas nominais da política, **não dez formatos
concretos conhecidos**. Também não seria correto apagar silenciosamente os
quatro padrões e apresentar seis como se fosse um universo completo.

## 5. Investigação individual dos diagnósticos

Foram examinados todos os **14 diagnósticos**. Todos possuem apoio no arquivo.
Os **cinco** que afetam completude são:

| ID da auditoria | Código | Contexto | Investigação e conclusão |
|---|---|---|---|
| D01 | circular_schema_reference | GET `/api/problem/{code}`, 200, JSON | As três referências confirmam Problem → Project → Problem. O corte é intencional; o aviso é procedente. |
| D03 | wildcard_media_type | DELETE `/api/problem/{code}`, 200 | A chave literal em content é `*/*`. O tipo concreto é indeterminado. |
| D06 | wildcard_media_type | POST `/api/problem/{code}`, 200 | A chave literal é `*/*`, não application/json. Aviso procedente. |
| D08 | wildcard_media_type | DELETE `/api/problem/{code}/all`, 200 | A chave literal é `*/*`. Não há enumeração de representações concretas. |
| D11 | wildcard_media_type | DELETE `/api/project/{code}`, 200 | A chave literal é `*/*`. Não se pode importar JSON/XML do GET da mesma rota. |

Em D01, o source do diagnóstico é `/components/schemas/Problem`. A aresta que
fecha o ciclo é `/components/schemas/Project/properties/problem/items/$ref`.
Os avisos de mídia apontam para o content do respectivo status, terminando em
`/responses/200/content/*~1*`. A auditoria preserva os ponteiros completos e o
contexto acrescentado pela análise.

Os nove diagnósticos informativos são `error_response_undocumented`:

| ID | Operação examinada | Verificação |
|---|---|---|
| D02 | OP-08 | responses contém apenas 200 |
| D04 | OP-06 | responses contém apenas 200 |
| D05 | OP-07 | responses contém apenas 200 |
| D07 | OP-09 | responses contém apenas 200 |
| D09 | OP-05 | responses contém apenas 200 |
| D10 | OP-03 | responses contém apenas 200 |
| D12 | OP-01 | responses contém apenas 200 |
| D13 | OP-02 | responses contém apenas 200 |
| D14 | OP-04 | responses contém apenas 200 |

Nenhum deles prova ausência de erro em execução. Não houve avisos de referência
externa, range/default de status, composição ou limite de profundidade: esses
casos não aparecem nesta especificação. O corte observado foi de ciclo, não do
limite 64.

O detalhamento verificável está em [diagnostic-audit.json](diagnostic-audit.json).
O mesmo arquivo lista os nove schemas genéricos. Para eles, o catálogo não emite
um diagnóstico específico de subespecificação: a incompletude atual do critério
de propriedades é sinalizada apenas pelo ciclo. Essa ausência de aviso é uma
limitação de comunicação metodológica identificada pela análise.

## 6. Falsos positivos, falsos negativos e indeterminações

| Situação | Resultado desta análise |
|---|---|
| Extraído menos esperado, sob a política congelada | Vazio: zero potenciais falsos positivos de identidade |
| Esperado menos extraído, sob a política congelada | Vazio: zero potenciais falsos negativos de identidade |
| Quatro padrões de mídia | Entradas simbólicas explicitamente incompletas; não quatro falsos positivos confirmados |
| Nove schemas genéricos | Número e nomes de propriedades reais indetermináveis; não há como quantificar falsos negativos comportamentais |
| Ramos após o corte circular | Omissão intencional diagnosticada; eventual obrigação por instância depende da definição metodológica aprovada |
| Respostas de erro ausentes | Disponibilidade de erros indeterminada, sem inventar códigos |

Seria incorreto converter esse resultado em “precisão e recall de 100%” para o
serviço ou para o algoritmo em geral. O esperado usa uma interpretação publicada
e um conjunto conhecido finito, e ainda não foi revisado por uma segunda pessoa.
Também seria incorreto associar Project às respostas genéricas para preencher
supostos falsos negativos: faltaria evidência contratual dessa associação.

## 7. Propostas fundamentadas, sem aplicação ao algoritmo

| Proposta para revisão | Fundamentação | Efeito esperado e cuidado |
|---|---|---|
| P1. Diagnosticar schema de resposta genérico sem nomes | O critério do §3.2 depende de propriedades de objetos obteníveis; `type: object` não informa seus nomes | Registrar cada um dos nove escopos indeterminados. Não inferir campos nem transformar zero nomes documentados em “objeto vazio”. |
| P2. Aprovar formalmente identidade de propriedades em modelos recursivos | O §3.2 fala de propriedades dos recursos, sem definir desdobramento infinito de caminhos | Considerar identidade por declaração do modelo dentro do escopo de resposta, ou manter caminhos com corte explicitamente incompleto. São alternativas de política, não uma correção atribuída aos autores. Uma decisão exigiria versionamento e novo oráculo. |
| P3. Separar contagens concretas de entradas simbólicas | §3.2 trata de formatos, e [R2] permite ranges de mídia | Exibir seis pares concretos e quatro padrões separadamente. Omitir os padrões ou tratá-los como formatos testáveis individualmente distorceria o denominador. |
| P4. Explicitar ausência de evidência sobre erros | No §3.2, as classes dependem das respostas que a operação pode produzir; o estudo define sucesso/erro no §5.2 | Distinguir completude das classes documentadas de conhecimento sobre comportamento. Não sintetizar nove erros nem inventar 400/404/500 para fechar uma conta. |
| P5. Enriquecer contexto do aviso de ciclo | Melhoria de rastreabilidade da política, sem regra adicional atribuída ao artigo | Informar operação, resposta, mídia e caminho interrompido além da definição referenciada; nenhuma alteração de universo é necessária para melhorar a explicação. |

Não há divergência de conjuntos que justifique um patch imediato. As propostas
respondem a lacunas epistemológicas e de formalização; não são mudanças para
forçar concordância. Nenhuma foi implementada, e nenhum critério adicional foi
introduzido.

## 8. Evidências técnicas executadas

| Verificação realizada | Resultado |
|---|---|
| Preservação do arquivo | 4.932 bytes; SHA-256 e Git blob conferidos |
| Congelamento antes da saída | Oráculo commitado em 56c46d7 e hash mantido |
| Comparação semântica | 65 alvos conferidos, não somente as contagens |
| IDs | 65 únicos; digest recalculado independentemente da implementação |
| Fontes | 90 ocorrências de ponteiros extraídos e 66 de evidência manual resolvem no original |
| Evidência manual nos requisitos | Os 65 alvos contêm suas fontes esperadas |
| Metadados | 28 verificações: 11 obrigatoriedades de parâmetro, nove bases de classe e oito anotações de propriedades |
| Diagnósticos | Todos os 14 examinados individualmente |
| Repetibilidade | Dois processos, seeds 0 e 17: JSON e resumos byte a byte idênticos |
| Status do CLI | 1 nas duas execuções: incompleto, com catálogo válido |
| Integridade da implementação | Hashes do pacote e diff de código, dependências e testes sem alteração |
| Regressão existente | 112 testes aprovados, sem adicionar testes ao produto |
| Lint e formatação | Aprovados, incluindo o script de conferência das evidências |

Os registros estão em [execution.json](execution.json),
[verification.json](verification.json) e [baseline-checks.json](baseline-checks.json).
A execução usou CPython 3.12.14 em macOS arm64. Nenhuma nova execução em Linux
ou em outras versões de Python é alegada para este caso.

## 9. Limites desta evidência e próximo julgamento humano

Este caso exercita múltiplos métodos, parâmetros de caminho, corpos, formatos de
saída, referências locais, objetos aninhados, array e ciclo. Ele não oferece um
caso positivo de enum/booleano, herança/sobrescrita de parâmetros, múltiplas
mídias de entrada por operação, composição allOf/oneOf/anyOf, erros documentados,
ranges/default, referências externas ou OpenAPI 3.1. Os testes unitários originais
não substituem uma futura validação científica dessas situações.

Antes de passar para APIs maiores, a revisão precisa decidir se aceita o escopo
declarado dos nove critérios, o corte recursivo, a contagem simbólica e os zeros
resultantes de schemas sem nomes. Deve ainda registrar o que permanece
indeterminado, especialmente erros e propriedades não descritos. Não foram
coletados dados para estimar precisão/recall gerais ou comportamento em produção.

A [matriz de 65 linhas](review-matrix.csv) reserva campos vazios para decisão e
comentário humanos. O [roteiro de revisão](human-review.md) orienta essa etapa.
Nenhum desses campos foi preenchido em nome de Gabriel ou do orientador.

## Referências

**[R1]** Martin-Lopez, A.; Segura, S.; Ruiz-Cortés, A. (2019).
*Test Coverage Criteria for RESTful Web APIs.* §§3.1–3.2, pp. 2–4; §5.2, p. 5.
[DOI](https://doi.org/10.1145/3340433.3342822) ·
[PDF dos autores](https://personal.us.es/sergiosegura/files/papers/martin-lopez19-atest.pdf).

**[R2]** OpenAPI Initiative. *OpenAPI Specification 3.0.1.*
[Parameter Object](https://spec.openapis.org/oas/v3.0.1.html#parameter-object),
[Response Object](https://spec.openapis.org/oas/v3.0.1.html#response-object),
[Schema Object](https://spec.openapis.org/oas/v3.0.1.html#schema-object).

**[R3]** [Política original 1.0.0 no commit congelado](https://github.com/SorensenG/openapi-test-requirements/blob/e8a9318a0f46eb5bc6b2cd62b32e5bf43e312fd4/docs/methodology.md).

**[R4]** OpenAPI do mini-experimento, commit e hash identificados na seção 1.
Não foram usados implementação, testes anteriores ou tráfego de rede do SUT como
evidência para enumerar os requisitos esperados.
