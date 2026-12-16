# Validação RTC / Receita Federal — TR Generator 0.2.0

Data: **16/12/2026**. Branch: `validation/receita-federal-rtc-0.2.0`.
Base: `development/diagnostics-and-symbolic-requirements`, commit
`108b6c95223451b550067c2e14250a675cc69a59`.

**Resultado principal: o documento oficial obtido foi rejeitado na validação
estrutural, antes dos nove extratores. O catálogo real tem zero requisitos,
status `invalid` e quatro diagnósticos referentes a dois headers incompletos.
A acurácia de extração em maior escala não pôde ser avaliada nesta entrada.**

Isso não significa que a API não possua requisitos ou que os 866 alvos planejados
sejam falsos negativos do extrator. A etapa anterior à extração interrompeu o
processamento conforme a política atual. Preservamos o documento, o resultado
negativo e as expectativas congeladas. Não corrigimos o contrato nem o algoritmo.

## 1. Procedência e aquisição

| Item | Evidência |
|---|---|
| Fonte oficial | ReceitaFederal/calculadora-rtc-regime-regular |
| Commit compilado | `0d4b073da96db8d015e50736d1552bbc7623224e` |
| Release/aplicação | 1.7.3, obtida do POM |
| Tag 1.7.3 | `354241487cc78173aa4836084b4a29c4da29d353`; mesma árvore do commit compilado |
| Árvore de fontes | `fcec9bc5cbd62b2c32cd4d5ecce46362b14e0410` |
| Spring Boot / SpringDoc | 4.1.2 / 3.2.0 |
| Formato OpenAPI efetivo | **3.1.0**; não confundir com a versão 3.2.0 da biblioteca |
| info.title / info.version | OpenAPI definition / v0, preservados |
| Perfil | offline, conforme procedimento oficial do repositório |
| Documento | `input/openapi.original.json`, **170.058 bytes** |
| SHA-256 | `a27d8ecbd22037e3246b4679c0450599ddb7c7f3d888d6cceb8677fd5dd45123` |
| Endpoint consultado | `http://127.0.0.1:18081/api/api-docs` |
| Segunda captura | Idêntica byte a byte |

Não havia um arquivo OpenAPI JSON/YAML versionado na árvore consultada. O ADR006
documenta geração code-first por SpringDoc. Compilamos as fontes sem alterações,
com Java 25.0.2 e Maven 3.10.0. Foram aplicadas 74 migrações SQLite para permitir
inicialização. O build terminou com exit 0 e os testes Java foram pulados.

A aplicação foi vinculada a loopback. Seu perfil offline consulta uma versão
remota na inicialização: antes da subida, redirecionamos essa configuração para
127.0.0.1:9, com conexão recusada localmente, e desabilitamos exportação de
telemetria. Não executamos testes ou chamadas de negócio em servidores públicos
da RFB. As duas requisições deliberadas à API local foram somente ao OpenAPI.
A aplicação foi encerrada após a captura, com shutdown gracioso por SIGTERM.

A primeira resposta usou gzip, descomprimido pelo transporte HTTP. A segunda
pediu identity e confirmou os mesmos 170.058 bytes. Não houve reserialização,
mudança de servers, inserção de schema ou normalização do documento.

Essa procedência identifica o contrato da **distribuição oficial em perfil
offline**, inclusive GET /versao/status. Não demonstramos identidade com uma
implantação pública, outro perfil ou outra release. info.version:v0 não foi
substituído pela versão do POM; ambos os identificadores são registrados.

Veja [provenance.json](provenance.json), [procedimento completo](acquisition/procedure.md),
[comandos](acquisition/commands.json), logs e arquivos oficiais preservados em
acquisition/source/. A licença MIT original foi mantida.

## 2. Desenho da verificação independente

O [protocolo](protocol.md) foi commitado em **4d95933**, antes da aquisição completa
e antes de observar qualquer catálogo desta API. O documento, inventário, amostra,
transcrição e expectativas foram congelados no commit **310c6db**, também antes
da primeira execução. [oracle-freeze.json](oracle-freeze.json) registra seus hashes.

A revisão usa somente o OpenAPI. O código da aplicação foi consultado para
aquisição/configuração e, depois, para rastrear a origem das anotações dos headers;
não foi usado para complementar requisitos ou inferir comportamento tributário.
Os instrumentos de inventário/oráculo não importam o TR Generator nem leem seu
resultado para construir expectativas.

Oito critérios possuíam menos de 500 alvos cada e receberam censo de identidades
semânticas, fontes e metadados relevantes. Para propriedades, o inventário
instrumental estimou 1.489 ocorrências nomeadas em 178 pares resposta/mídia,
superando o limite prévio de 200. Aplicamos então amostragem estratificada.

| Estrato, definido pelo grafo do documento | População de escopos | Seleção inicial |
|---|---:|---:|
| Mapa aberto/indeterminado | 124 | 3 |
| Objeto aninhado | 16 | 3 |
| Objeto simples | 35 | 3 |
| Primitivo, sem propriedades de objeto | 3 | 3 |
| Ciclo / composição / array de objeto sem aninhamento | 0 | 0 |

Selecionamos as menores chaves SHA-256 de
`["rtc-validation-v1", hash_da_entrada, estrato, path, method, response, media]`.
O protocolo acrescentou um escopo wildcard e três com enum ainda não representado.
Esses casos também cobrem booleans e a profundidade máxima. A seleção final tem
**16/178 escopos (9,0%)**, com **268 caminhos de propriedade transcritos**.

Os 268 alvos equivalem a 18,0% da estimativa instrumental de 1.489. Essa proporção
não é uma cobertura comprovada do universo completo. Incluímos três conjuntos
vazios esperados para corpos primitivos; a ausência de linhas não deve escondê-los.
O maior caso revisado contém 174 alvos, com sete níveis de propriedade.

[manual-property-groups.json](manual-property-groups.json) contém os grupos e
prefixos escritos manualmente. O materializador apenas converte essa transcrição
em tokens e verifica fontes. Os **598 alvos censitários + 268 da amostra** estão
em [expected-requirements.json](expected-requirements.json). A revisão prévia
está em [independent-review.md](independent-review.md).

Limites: o mesmo agente que implementou o gerador realizou a transcrição; não
houve revisão humana independente adicional. O inventário auxiliar não é um
segundo extrator cientificamente validado. A amostra determinística não permite
intervalos de confiança ou estimativas de taxa de erro, e vários casos reutilizam
os mesmos modelos. As demais propriedades não receberam enumeração manual.

## 3. Complexidade documental, independente da saída do gerador

| Medida na especificação | Resultado |
|---|---:|
| Caminhos / operações | 51 / 53 |
| Métodos | 42 GET, 11 POST |
| Caminhos com dois métodos | xml/generate e xml/validate |
| Parâmetros externos | 56 query, nove path |
| Corpos de requisição | 11, todos required |
| Obrigatoriedade dos 76 parâmetros incluindo corpos | 66 obrigatórios, dez opcionais |
| Schemas em components | 106 |
| Referências locais / destinos distintos | 260 / 106 |
| Referências externas | 0 |
| Propriedades nomeadas declaradas nos componentes | 525 |
| Ocorrências de items | 14 |
| Declarações com enum | 16 |
| Schemas boolean | 34: 31 em components, um corpo de resposta e dois headers |
| Arrays required nos schemas | 15; nenhum em schemas de resposta alcançados |
| allOf / oneOf / anyOf | 0 / 0 / 0 |
| Ciclos no grafo de componentes | 0 |
| Maior profundidade de propriedade / referências nas respostas | 7 / 7 |
| Status range/default | 0 |
| Media type wildcard | Um escopo: /versao/status, 200, `*/*` |
| Herança/override de parâmetros | 0 / 0 |
| Parâmetros header/cookie | 0 / 0 |
| writeOnly/readOnly | Nenhuma declaração |

Todas as 260 referências foram resolvidas pelo instrumento de inventário. O
grafo de 106 componentes e 70 arestas entre componentes não possui ciclos.
Esses resultados estão em [specification-profile.json](specification-profile.json)
e [schema-graph-audit.json](schema-graph-audit.json). Não são resultados dos
extratores, que foram bloqueados.

ProblemDetail declara um mapa aberto de extensões, reutilizado em **124 escopos**.
Uma grande quantidade de declarações e muitos usos de referências não significam
que esta API exercite composições ou recursão: essas construções estão ausentes.
O documento aumenta a escala e a variedade de parâmetros, mas não cobre todos
os casos metodológicos pendentes da validação anterior.

## 4. Resultado real da execução

O TR Generator 0.2.0 foi executado com as regras atuais e profundidade 64. As duas
execuções retornaram **exit 2**, validation.status:invalid e completeness.status:invalid.
Pela política existente, erros estruturais invalidam o documento e deixam todas
as listas de requisitos vazias.

| Critério | Planejamento congelado a partir das declarações | Extraído | Concreto | Simbólico |
|---|---:|---:|---:|---:|
| Path | 51, censo | 0 | 0 | 0 |
| Operation | 53, censo | 0 | 0 | 0 |
| Parameter | 76, censo | 0 | 0 | 0 |
| Parameter Value | 20, censo | 0 | 0 | 0 |
| Input Content-Type | 11, censo | 0 | 0 | 0 |
| Status Code Class | 105, censo | 0 | 0 | 0 |
| Status Code | 178, censo | 0 | 0 | 0 |
| Response Body Properties | 268, somente amostra de 16 escopos | 0 | 0 | 0 |
| Output Content-Type | 104, censo | 0 | 0 | 0 |
| **Catálogo efetivamente exportado** | **Sem oráculo integral de propriedades** | **0** | **0** | **0** |

Os números de planejamento não são uma extração alternativa aprovada. Foram
preservados como registrados, sem substituí-los por zero para criar concordância.
Não houve execução de extratores sem validação, remoção de headers, alteração da
especificação ou teste de uma variante artificialmente corrigida.

Diagnósticos emitidos: **quatro erros, zero warnings e zero informações**. Todos
afetam completude. As nove flags por critério são false, com estado global invalid.
Não há requisitos com IDs a comparar nesta entrada. O catálogo completo, inclusive
partições vazias e rastreabilidade dos erros, está em [actual/catalog.json](actual/catalog.json).
Contagens em [counts.csv](counts.csv) e [actual/counts.json](actual/counts.json).

O [comparador](compare_evidence.py) registra `blocked_by_invalid_input` e
`extraction_accuracy_assessed:false`. A matriz de 866 expectativas não as rotula
como falsos negativos. Os três conjuntos primitivos vazios tampouco são contados
como concordância bem-sucedida: a validação anterior impediu testar a regra.
Veja [comparison.json](comparison.json) e [review-matrix.csv](review-matrix.csv).

## 5. Investigação dos quatro diagnósticos

### Duas causas documentais e dois erros em cascata

Os dois Header Objects envolvidos são idênticos:

```json
{
  "description": "public, max-age=3600",
  "style": "simple"
}
```

Estão na resposta 200 dos GET:

- `/calculadora/dados-abertos/ator/grupos`;
- `/calculadora/dados-abertos/classificacoes-tributarias/cbs-ibs/por-atores`.

Ponteiros completos:

```text
/paths/~1calculadora~1dados-abertos~1ator~1grupos/get/responses/200/headers/Cache-Control
/paths/~1calculadora~1dados-abertos~1classificacoes-tributarias~1cbs-ibs~1por-atores/get/responses/200/headers/Cache-Control
```

OpenAPI 3.1.0 §4.8.21 define Header Object a partir de Parameter Object, com as
exceções de name/in/localização. Pelo §4.8.12.2 deve existir exatamente uma das
representações schema ou content. Descrição textual e style não substituem essa
definição. Essa exigência sustenta a rejeição, sem depender de uma convenção de TR.

| Diagnóstico | Objeto | Explicação |
|---|---|---|
| invalid_openapi (oneOf) | Cache-Control de ator/grupos | Nenhum dos ramos obrigatórios schema/content é satisfeito |
| invalid_openapi (unevaluatedProperties) | Mesmo header | style é avaliado no ramo de schema; sem ele, fica não avaliado |
| invalid_openapi (oneOf) | Cache-Control de cbs-ibs/por-atores | Mesma ausência de schema/content |
| invalid_openapi (unevaluatedProperties) | Mesmo header | Mesmo efeito em cascata sobre style |

Há **dois objetos problemáticos**, não quatro problemas independentes.
Baixamos uma nova cópia do schema oficial
`https://spec.openapis.org/oas/3.1/schema/2025-09-15`. Seu conteúdo JSON é idêntico
ao schema distribuído com o gerador. Uma invocação separada reproduziu os mesmos
quatro erros, com suberros que explicam os campos faltantes.

Esse controle usa a mesma biblioteca jsonschema, portanto não é uma tecnologia
de validação independente. A fundamentação é a regra normativa do Header Object;
a nova cópia também confirma que não se trata de divergência do arquivo vendorizado.
Não instalamos ou executamos outro produto validador nesta etapa.

A documentação code-first confirma a origem das duas anotações sem schema em
DadosAbertosControllerOpenApi.java, linhas 1075 e 2420 do commit oficial. Essa
rastreabilidade não foi usada para substituir o documento ou reparar o build.

[diagnostic-audit.json](diagnostic-audit.json) contém os quatro registros, valores
originais, fundamento normativo, suberros e distinção causa/cascata.

### Limitações do gerador observadas, sem correção

1. A rejeição estrutural global impede examinar inclusive critérios que não
   dependem de headers de resposta. Esse é o comportamento da política atual,
   não uma perda silenciosa de requisitos durante a travessia.
2. A mensagem mostra oneOf/unevaluatedProperties, mas não explica diretamente
   schema/content ausentes nem agrupa os efeitos em cascata. A auditoria externa
   forneceu essa explicação; o algoritmo permaneceu intacto.
3. O resumo textual usa incomplete nas linhas por critério, mesmo com estado
   global invalid. O JSON e o exit code distinguem a invalidação. Uma melhoria
   futura de apresentação poderia evitar essa ambiguidade.

Não encontramos evidência de falso positivo na rejeição dos headers. Não é
possível avaliar falsos positivos/negativos dos nove extratores nesta execução.
Esse limite não deve ser ocultado pela aprovação dos testes existentes.

## 6. Outros achados do contrato, sem diagnósticos de extração emitidos

### Mapa aberto de ProblemDetail

```json
"properties": {
  "type": "object",
  "additionalProperties": {}
}
```

Esse trecho está dentro de ProblemDetail.properties, que declara seis campos
nomeados: type, title, status, detail, instance e properties. O último é um
container de extensões. Trata-se de construção válida de mapa aberto; não significa
objeto vazio nem, isoladamente, erro de OpenAPI. As chaves extras são dinâmicas
e o contrato não oferece uma lista finita para enumerá-las.

O mapa é alcançável em 124 respostas. A política de propriedades nomeadas tem
uma limitação metodológica diante dessas extensões. Nesta execução não foi emitido
diagnóstico específico de mapa genérico, pois o documento foi rejeitado antes.
Zero avisos desse tipo não demonstra ausência dessa construção.

### Wildcard com propriedades documentadas

GET `/versao/status`, 200, possui mídia `*/*` e referencia VersaoOfflineOutput,
com nove campos. A revisão prévia espera nove alvos de propriedade com escopo
simbólico e um alvo simbólico de Output Content-Type. Eles **não foram emitidos**.
O catálogo concreto/simbólico real permanece 0/0, sem inferir application/json.

### Dois enums incompatíveis com suas referências

BaseCalculoUnificadaNfseInput.opSimpNac contém `$ref` para um schema integer com
enum [1,2,3,4], mas seu irmão enum contém strings ["1","2","3","4"]. O campo
regApIBSCBSSN repete o problema com [1,2,3] versus ["1","2","3"].

Em JSON Schema/OpenAPI 3.1, essas restrições são conjuntas. Números e strings são
valores JSON distintos. Verificamos offline todos os candidatos dos enums
envolvidos: nenhum satisfaz o campo composto. Essa inconsistência não viola por
si só a estrutura do Schema Object, mas deixa seu domínio sem interseção.

Não testamos a API, corrigimos tipos, acrescentamos TRs de invalid types ou
alteramos Parameter Value Coverage. São campos internos de corpo, fora do domínio
finito do parâmetro como um todo na política. Os dados e resultados da verificação
de schema estão em diagnostic-audit.json, separados dos quatro erros do gerador.

## 7. Como os nove critérios seriam interpretados nesta revisão

Esta seção explica as expectativas congeladas; **não representa alvos extraídos**.
As regras seguem a política 1.1.0/identidade 1.0.0 já existente, com a base de
Martin-Lopez et al. (2019), §§3.1–3.2. Não criamos critérios de headers, limites,
combinações, autenticação ou ausência de campos.

| Critério | Exemplo real do documento e interpretação |
|---|---|
| Path | /calculadora/xml/generate é um caminho; servers:/api não altera sua chave literal |
| Operation | GET e POST nesse caminho são dois alvos diferentes |
| Parameter | Cada tipo/subtipo query é um parâmetro; um corpo complexo continua sendo somente body/$body |
| Parameter Value | tipo=nfe conta separadamente nos POST generate e validate; os quatro enums query somam 20 valores |
| Input Content-Type | POST xml/validate documenta application/xml; os dez demais corpos documentam application/json |
| Status Code Class | 400/404/422/500 sustentam uma única categoria erroneous por operação; 4XX e 5XX não viram duas classes |
| Status Code | 400,404,422 e500 são códigos distintos; há 178 pares operação/status na fonte |
| Response Body Properties | Objetos aninhados mantêm containers e campos; objetos[].tribCalc.IS.vIS é um dos caminhos manuais |
| Output Content-Type | application/problem+json repetido em várias respostas da mesma operação contribui uma vez; a união soma 104 pares documentados |

Os 34 schemas boolean do documento não geram automaticamente 68 Parameter Value
TRs: não são parâmetros de entrada booleanos na raiz do schema. Enums de propriedades
internas também não se tornam parâmetros separados. Propriedades de resposta
opcionais continuam contando conforme o critério; required ausente não as apaga.

No exemplo profundo da amostra, DiferimentoDomain.pDif aparece em gIBSUF, gIBSMun
e gCBS. A identidade atual por caminho distingue esses três lugares mesmo sem
ciclo. Uma identidade por declaração poderia agrupá-los. Portanto a discussão
metodológica anterior permanece relevante para esta API acíclica. Não calculamos
ou implementamos um catálogo alternativo por declaração.

GET `/versao/status` não documenta erro. Isso não prova impossibilidade de falha
em execução. Os 105 alvos de classe planejados vêm de 53 sucessos e 52 erros
documentados; não são uma estimativa de todos os resultados possíveis do serviço.

## 8. Comparação qualitativa com spring-rest-example

| Aspecto | spring-rest-example | RTC 1.7.3, perfil offline |
|---|---|---|
| Documento | 4.932 bytes, OpenAPI 3.0.1 | 170.058 bytes, OpenAPI 3.1.0 |
| Caminhos / operações na fonte | 5 / 9 | 51 / 53 |
| Componentes de schema | 3 | 106 |
| Parâmetros documentados incluindo corpos | 11 | 76 |
| Valores finitos do parâmetro como um todo | 0 | 20, quatro enums query |
| Respostas de erro documentadas | Nenhuma | 52 operações com 4XX/5XX |
| Propriedades genéricas/dinâmicas | Nove schemas de resposta genéricos na raiz | Um mapa de extensão reutilizado em 124 respostas |
| Mídias wildcard | Quatro pares operação/mídia | Um, com nove propriedades de escopo simbólico esperadas |
| Recursão | Ciclo Problem→Project→Problem | Nenhum ciclo no grafo de componentes |
| Composição | Não sustenta validação desses casos | allOf/oneOf/anyOf ausentes |
| Resultado do gerador 0.2.0 | Válido/incompleto, 65 requisitos, 61 concretos + quatro simbólicos | Inválido, zero requisitos |
| Diagnósticos 0.2.0 | 23; extração alcançada | Quatro erros de validação, extratores não alcançados |
| Acurácia contra oráculo | Concordância dos 65 alvos conhecidos, com lacunas documentadas | Não avaliável nesta entrada |

A RTC aumenta tamanho, variedade de enums, respostas de erro e profundidade.
Entretanto, o bloqueio estrutural impede concluir que o gerador escalou
corretamente nesses aspectos. Não há motivo para reinterpretar o zero como
melhora de completude, ausência de requisitos ou regressão de contagem dos
extratores. O achado desta etapa é uma incompatibilidade documental na entrada
e o efeito observável da validação estrita atual.

## 9. Verificações executadas e preservação

| Verificação | Resultado |
|---|---|
| Build oficial local / migrações | Exit 0, 74 migrações; testes Java pulados |
| Capturas HTTP locais | Duas respostas 200 com documento idêntico |
| Gerador original 0.2.0 | Duas execuções, exit 2, mesmo catálogo invalid |
| PYTHONHASHSEED 0 e 17 | Catálogos e resumos idênticos byte a byte |
| Suíte Python existente | **162 passed**, sem editar testes |
| Ruff check / format check | Passaram |
| Auditoria com schema oficial obtido separadamente | Mesmos quatro erros em dois headers |
| Referências locais no inventário | 260 ocorrências resolvidas; nenhum ciclo |
| Oráculo prévio | Hashes conferidos; 598 expectativas censitárias e 268 de amostra intactas |
| Código/testes/configuração do gerador | Iguais ao commit-base 108b6c9 |
| Integridade anterior | 29 hashes do mini-experimento + 38 da etapa 0.2.0 conferidos |
| CI remoto, Python 3.12 / 3.13 / 3.14 | Três jobs aprovados no commit de evidências 16c57b8 |

Ambiente do TR Generator: Python 3.12.14, pytest 8.4.2, jsonschema 4.25.1,
PyYAML 6.0.3. [execution.json](execution.json) contém comandos e versões; actual/
contém stdout/stderr e o [resumo completo](actual/summary.txt).

A repetibilidade observada nesta entrada é da **rejeição estrutural**, não da
enumeração de um catálogo grande. A aprovação dos 162 testes confirma regressão
nas fixtures já existentes e não substitui a validação interrompida da RTC.

Todas as mudanças desta branch estão sob validation/receita-federal-rtc/. O
gerador, testes, configurações, relatórios e oráculos anteriores foram preservados.
Não houve merge na main. As evidências novas possuem seu próprio SHA256SUMS.

A branch foi publicada no commit de evidências
`16c57b8d82858a693893d07597bd51fcb71e0ed2`. As referências remotas main,
validation/mini-experiment-openapi e development/diagnostics-and-symbolic-requirements
permaneceram nos commits anteriores. O [registro remoto](remote-verification.json)
inclui essa conferência e o [CI aprovado](https://github.com/SorensenG/openapi-test-requirements/actions/runs/49855785357).
O CI confirma os testes de regressão, lint, formatação e exemplos do projeto;
não transforma a rejeição do OpenAPI RTC em validação de acurácia bem-sucedida.

## 10. Decisões metodológicas e próximos passos para revisão humana

1. **Entrada oficial válida:** obter uma revisão oficial com Header Objects
   completos e repetir a validação em uma nova fotografia, preservando esta
   tentativa negativa. Não atribuir ao algoritmo a acurácia de uma entrada que
   não passou pela validação.
2. **Aceitação estrita ou extração parcial:** manter a rejeição global atual ou
   estudar futuramente uma política versionada que isole erros fora do critério.
   Essa escolha altera o significado de um catálogo e exige aprovação; não foi
   implementada nesta branch.
3. **Mapa de extensões:** definir se o universo de propriedades será somente o
   de nomes fixos ou como representar chaves dinâmicas de ProblemDetail. Não
   transformar mapa aberto em objeto vazio nem em um denominador completo.
4. **Identidade e reúso:** confirmar caminho versus declaração, agora com o caso
   concreto de pDif em três posições. A identidade atual foi preservada.
5. **Perfil e representatividade:** decidir se offline, incluindo /versao/status,
   é a distribuição desejada para os próximos estudos. Não presumir equivalência
   com a implantação pública nem filtrar endpoints para eliminar símbolos.
6. **Oráculo humano/amostra:** revisar a transcrição com o orientador e escolher
   a ampliação para modelos não amostrados após haver entrada aceita. A seleção
   atual não permite extrapolação estatística.
7. **Qualidade do contrato e dos diagnósticos:** encaminhar os dois headers e as
   duas inconsistências de enum para revisão dos responsáveis, se autorizado;
   estudar mensagens mais didáticas e distinção invalid/incomplete. Nenhum contato
   externo ou correção foi realizado nesta etapa.

Não foi desenvolvido avaliador, integração com LLMs, geração de Collections ou
novo critério. Não se calculou cobertura de testes, taxa de detecção de falhas ou
qualidade dos cálculos tributários.

## 11. Navegação e reprodução

- [Entrada original](input/openapi.original.json), [proveniência](provenance.json) e [aquisição](acquisition/procedure.md).
- [Protocolo](protocol.md), [congelamento](oracle-freeze.json), [amostra](sampling-plan.json) e [expectativas](expected-requirements.json).
- [Catálogo real](actual/catalog.json), [resumo](actual/summary.txt), [contagens](counts.csv), [execução](execution.json).
- [Comparação](comparison.json), [matriz de revisão](review-matrix.csv), [auditoria](diagnostic-audit.json) e [grafo](schema-graph-audit.json).

Com o ambiente 0.2.0 já instalado e a partir da raiz do repositório:

```bash
python validation/receita-federal-rtc/run_generation.py
python validation/receita-federal-rtc/audit_diagnostics.py
python validation/receita-federal-rtc/compare_evidence.py
shasum -a 256 -c validation/receita-federal-rtc/SHA256SUMS
```

O script de execução escreve somente os novos resultados e verifica primeiro
os hashes congelados. A auditoria usa o schema oficial já preservado, sem acesso
à rede. As ferramentas de inventário/materialização foram usadas antes do
congelamento; não devem ser executadas para reescrever as expectativas após
observar resultados. Uma reprodução em outro ambiente pode ter tempos/paths
diferentes nos logs, mas o catálogo esperado continua sendo invalid com exit 2.

Referências: [fonte oficial fixada](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular/tree/0d4b073da96db8d015e50736d1552bbc7623224e),
[OpenAPI 3.1.0, §§4.8.12.2 e 4.8.21](https://spec.openapis.org/oas/v3.1.0.html),
[schema oficial](https://spec.openapis.org/oas/3.1/schema/2025-09-15),
[Martin-Lopez et al. (2019), §§3.1–3.2](https://personal.us.es/sergiosegura/files/papers/martin-lopez19-atest.pdf).
