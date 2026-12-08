# Protocolo prévio de validação científica — mini-experimento

## Escopo e congelamento

Este protocolo e o oráculo manual são registrados **antes da primeira execução
do gerador sobre este arquivo nesta etapa**. A implementação não será modificada.
Os produtos desta validação ficam apenas na branch
`validation/mini-experiment-openapi`, sem alterações na `main`.

- Gerador congelado: `e8a9318a0f46eb5bc6b2cd62b32e5bf43e312fd4`.
- Versão do software: `0.1.0`; política existente: `1.0.0`.
- Configuração previamente escolhida: `max_schema_depth=64`.
- Fonte: `SorensenG/llm-rest-api-test-evaluation`, arquivo `api/openapi.json`.
- Commit da branch de origem: `b381e6c6f7c95a88139b8864298ece9b0af4d11a`.
- Último commit que modificou o arquivo: `a07372bb22e59d2002f61db2137ac13e6a179900`.
- Git blob: `978ddc85d7500d6d8491cdec422c7afaa3c0fc0d`.
- SHA-256 dos 4.932 bytes originais:
  `ee95543b218862e1f30e0864ed51a8378d08930cf075043aee283ccaa42c3dda`.

Não consultar implementação da API, testes gerados anteriormente, logs de
execução ou respostas HTTP. Não chamar `localhost:8080` nem servidores do SUT.
Os únicos dados de domínio utilizados são os bytes do OpenAPI preservado.

## Independência e seus limites

A enumeração esperada resulta da leitura do OpenAPI e das definições do artigo
de 2019, §§3.1–3.2; a classificação 2XX versus 4XX/5XX também consta no §5.2.
Para comparar identidades, utilizamos a política **já publicada**, sem lê-la da
saída do algoritmo e sem reajustá-la para esta API.

O agente que realiza esta análise também participou da implementação. Portanto,
há independência **da saída observada nesta execução**, mas não independência de
autoria, cegamento completo ou uma segunda revisão humana. Os resultados serão
evidências para revisão pelo pesquisador e orientador; não substituem essa revisão.

Primeiro são escritos conjuntos explícitos de alvos, suas evidências e contagens.
Não gerar o esperado mediante um percurso recursivo da especificação, nem importar
funções de `tr_generator` para construir esse esperado. Registrar seu hash e
commit antes de executar o CLI. O script posterior somente compara conjuntos
congelados e confere arquivos; não é um avaliador de suítes de testes.

## Universo esperado pré-registrado

| Critério | Contagem nominal esperada | Justificativa independente |
|---|---:|---|
| Path | 5 | Cinco chaves literais em `paths` |
| Operation | 9 | Três métodos em /api/project/{code}, três em /api/problem/{code} e uma operação em cada um dos outros três caminhos |
| Parameter | 11 | Sete ocorrências de `path/code` e quatro corpos, cada corpo como um parâmetro |
| Parameter Value | 0 | Não há enum nem parâmetro booleano; flags como `required` e `uniqueItems` não são tipos de parâmetros |
| Input Content-Type | 4 | Quatro operações com corpo, todas com application/json |
| Status Code Class | 9 | Uma classe successful sustentada por 200 em cada operação; nenhuma classe erroneous documentada |
| Status Code | 9 | Somente 200, uma ocorrência por operação |
| Response Body Properties | 8 | Quatro propriedades de Problem e quatro de Project no GET de problemas, com corte do primeiro retorno circular |
| Output Content-Type | 10 | Seis pares operação/tipo concreto e quatro pares operação/padrão `*/*` |
| **Total nominal** | **65** | Catálogo finito sob a política existente; não equivale a universo comportamental completo |

O detalhe integral está em `expected-requirements.json`. Linhas contêm
`[id_manual, caminho, método, alvo, ponteiros_de_evidência]`. Métodos usam maiúsculas;
o critério Path usa método nulo. IDs manuais não são IDs produzidos pelo software.

## Ambiguidades reconhecidas antes da execução

1. Quatro seletores de saída são `*/*`, portanto não há quatro formatos concretos
   determinados. A política os mantém simbolicamente e deve marcar o critério
   Output Content-Type como incompleto.
2. `Problem.project → Project.problem.items → Problem` cria recursão. Pela política
   existente, o catálogo conhecido contém oito caminhos de propriedades até o
   primeiro retorno; Response Body Properties deve ser incompleto.
3. Nove dos dez pares resposta/mídia usam apenas `{"type":"object"}`. Não há nomes
   suficientes para enumerar suas propriedades, e não podemos associar modelos a
   esses corpos pelo nome do endpoint. Zero nomes documentados não significa
   resposta vazia ou ausência de propriedades no serviço.
4. Todas as respostas documentadas são 200. A ausência de 4XX/5XX não demonstra
   que o serviço não possa retornar erros. O oráculo usa o universo documentado
   da política e registra essa limitação, sem inventar respostas ou 201.
5. Project.title é obrigatório em seu objeto imediato. Isso não torna obrigatória
   a propriedade ancestral opcional Problem.project. Ambas as declarações
   opcionais e obrigatórias devem entrar no critério de propriedades.

## Comparação planejada

- Comparar **identidades semânticas completas**, nunca somente totais.
- Identidade semântica: critério, caminho, método e JSON ordenado do alvo.
- Listar `extraído − esperado` como potenciais falsos positivos da política.
- Listar `esperado − extraído` como potenciais falsos negativos da política.
- Conferir cada fonte JSON Pointer, ID determinístico, duplicata e anotação
  de obrigatoriedade relevante.
- Distinguir ausência de divergências no conjunto conhecido de comprovação de
  completude, correção comportamental ou validade científica geral.
- Examinar cada diagnóstico individual e relatar limitações não diagnosticadas.
- Repetir o CLI com outro hash seed, verificar igualdade byte a byte e registrar
  os códigos de saída. Saída 1 é esperada para extração incompleta.
- Manter a implementação, política, testes existentes e dependências intactos.

## Critérios para revisão humana

Confirmar a identidade do corpo como um parâmetro; o universo de classes de
status; a representação simbólica das mídias; o escopo de propriedades por
operação/resposta/mídia e o tratamento da recursão. Antes de usar denominadores
para comparar LLMs, revisar as propriedades não descritas e a ausência de erros.
Qualquer proposta de alteração permanecerá uma proposta fundamentada, sem
aplicação ao gerador nesta etapa.
