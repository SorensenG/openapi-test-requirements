# Propriedades recursivas: estudo para decisão metodológica

Data: 16/12/2026. Software 0.2.0, política de extração/relato 1.1.0,
identidade 1.0.0. **A identidade implementada continua sendo caminho de instância.**
Este estudo não implementa um novo modo e não autoriza uma mudança definitiva.

## O que o artigo estabelece

Martin-Lopez, Segura e Ruiz-Cortés (2019), §3.2 e Figura 2, definem Response Body
Properties Coverage considerando propriedades obtidas nas respostas e o universo
de propriedades dos objetos retornáveis. O exemplo de Song exige também a
propriedade opcional album. Os autores permitem aplicar o critério a respostas
específicas. O texto não formaliza identidade para ciclos, reúso de declarações,
aliases ou profundidade de expansão. Portanto as duas formalizações abaixo são
**interpretações a revisar**, não regras que atribuímos aos autores.

Referência: [artigo completo, §3.2](https://personal.us.es/sergiosegura/files/papers/martin-lopez19-atest.pdf),
[DOI](https://doi.org/10.1145/3340433.3342822).

## Escopo comum às duas propostas

Fixamos a operação `(path, method)`, o seletor de resposta e a chave de mídia.
Assim, uma declaração reutilizada em respostas 200/400 ou JSON/XML continua em
escopos diferentes. Essa segmentação e a contagem dos containers são políticas
do gerador. Não contamos objetos efetivamente retornados, índices individuais de
arrays, combinações de campos, valores ou ausência de campos como novos TRs.

`[]` nos exemplos representa o token tipado `{"kind":"items"}`. Um nome de
propriedade literal `[]` usa um token property e não colide com esse marcador.

## A. Identidade por caminho de instância

Identidade conceitual: `(operação, resposta, mídia, sequência de tokens)`.
Uma mesma declaração reutilizada em `left.id` e `right.id` produz dois alvos.

Vantagens:

- Preserva a posição de cada campo e sua relação com containers da resposta.
- Distingue defeitos de serialização em posições diferentes do mesmo recurso.
- Mantém IDs quando uma definição é extraída para components sem mudar o alvo.

Limitações:

- Um ciclo alcançável pode permitir caminhos de profundidade arbitrária. O
  universo de caminhos é potencialmente infinito, mesmo com poucas declarações.
- O prefixo finito depende da política de corte e do limite de profundidade.
  Não se deve apresentá-lo como enumeração completa do universo irrestrito.
- Um limite arbitrário pode aumentar o denominador e penalizar suítes conforme
  a profundidade escolhida, não apenas conforme a variedade de campos cobertos.

Implementação atual: o stack ativo é local a cada ramo. Ao retornar a um schema
ativo, o gerador mantém a propriedade da aresta de retorno, interrompe a expansão
e informa incompletude. Não usa visited global para apagar o reúso em outra
posição. A etapa 0.2.0 apenas torna esse corte mais auditável.

## B. Identidade por declaração de propriedade no escopo da resposta

Proposta conceitual: `(operação, resposta, mídia, JSON Pointer da declaração)`.
Percorrer o grafo alcançável de schemas contando cada declaração nomeada uma vez
por escopo permite um conjunto finito em documentos finitos, inclusive com ciclos.
O nome isolado não basta: `Problem.title` e `Project.title` são declarações distintas.

Vantagens:

- O ciclo não exige infinitos alvos: percorrer novamente a mesma declaração não
  aumenta o denominador.
- O reúso explícito de modelos não multiplica campos apenas pela profundidade.
- Oferece uma interpretação baseada nas propriedades descritas dos recursos.

Limitações:

- Um campo obtido numa posição pode satisfazer a declaração sem aparecer em
  outra posição em que ela é reutilizada. Perde-se discriminação estrutural.
- Refatorar components, duplicar schemas inline ou mover declarações altera os
  ponteiros e pode mudar IDs/denominadores sem mudar os JSONs admitidos.
- Em allOf/oneOf/anyOf, o mesmo caminho pode ter várias declarações: decidir
  se são obrigações distintas exige uma regra aprovada. A proposta simples por
  ponteiro as separaria, diferentemente da deduplicação atual por caminho.
- É necessário associar um campo observado à declaração correta. Repetição de
  nomes, alternativas, visibilidade condicional e referências exigem contexto;
  apenas buscar a chave `id` no JSON seria inadequado.

Um grafo finito não elimina schemas genéricos, padrões de propriedades, ramos
inviáveis ou semântica não suportada. A adoção dessa identidade tampouco provaria
que a extração é completa em todos os outros aspectos.

## Exemplo discriminante, definido manualmente

Para uma única resposta 200/application/json:

```yaml
type: object
properties:
  left: { $ref: '#/components/schemas/Node' }
  right: { $ref: '#/components/schemas/Node' }
# components.schemas.Node:
# type: object
# properties:
#   id: {type: integer}
#   child: {$ref: '#/components/schemas/Node'}
```

O trecho é uma ilustração; o documento válido completo é construído manualmente
em `tests/test_contextual_cycles.py` e exercitado em oito escopos de resposta.

| Interpretação | Alvos de um escopo | Denominador nesse exemplo |
|---|---|---:|
| Caminho atual, corte na primeira repetição | left; left.id; left.child; right; right.id; right.child | 6 conhecidos, incompleto |
| Caminho sem corte ou limite | Todos os anteriores, left.child.id, left.child.child, etc. | Potencialmente infinito |
| Caminho limitado a k níveis de Node por lado | Dois containers + quatro alvos por nível | 2 + 4k |
| Declaração por ponteiro, proposta | Wrapper.left; Wrapper.right; Node.id; Node.child | 4 declarações |

Os quatro alvos da proposta são uma enumeração manual, **não saída de um extrator
alternativo executado**. O teste implementado confirma os seis alvos atuais por
escopo e 16 cortes distintos em dois métodos × dois status × duas mídias × dois
caminhos. A política B continua sem implementação.

Se uma futura suíte obtivesse `left.id` e o container `right`, mas nunca
`right.id`, a interpretação por declaração poderia considerar Node.id satisfeito;
a identidade por caminho manteria `right.id` pendente. Isso muda a pergunta
respondida pela métrica. Não há cálculo de cobertura de testes nesta etapa.

## Aplicação ao mini-experimento preservado

Resposta tipada: GET `/api/problem/{code}`, 200, application/json, array de Problem.
O ciclo é `Problem.project → Project.problem.items → Problem`.

| Modelo | Declarações | Caminhos conhecidos atuais |
|---|---|---|
| Problem | idx, title, project, problemCode | [].idx; [].title; [].project; [].problemCode |
| Project | idx, code, title, problem | [].project.idx; [].project.code; [].project.title; [].project.problem |

As duas contagens são oito nesta amostra porque cada declaração aparece uma vez
antes do primeiro retorno. Isso **não demonstra equivalência das identidades**.
Continuar a expansão acrescentaria, por exemplo, `[].project.problem[].idx`,
sem introduzir uma nova declaração de Problem.idx. A política atual permanece
incompleta e informa exatamente esse caminho de retorno interrompido.

Além disso, nove outros pares resposta/mídia só declaram `type: object`. A política
B não permite associá-los a Project pelo nome do endpoint, e não supre esses
campos ausentes. Quatro content-types wildcard continuam sem formatos concretos
enumerados. O catálogo total nominal 65 não se torna um denominador aprovado.

## Consequências para um futuro avaliador, sem implementá-lo

Antes de usar qualquer catálogo como referência, será necessário fixar a mesma
identidade no numerador e no denominador. Para caminhos, um campo exige a posição
correta, preservando os tokens de array; para declarações, seria necessário mapear
a ocorrência a seu schema, seletor efetivo de resposta e mídia. Corpos vazios ou
arrays sem elementos não evidenciam propriedades de objetos não observados.

Campos opcionais continuam como obrigações positivas, conforme o exemplo de
album do artigo. `required` no pai imediato não prova presença global quando
um ancestral é opcional. Ramos de composição podem ser condicionais ou inviáveis.
Nenhuma das duas identidades, isoladamente, resolve essas questões.

Os catálogos e políticas devem acompanhar qualquer comparação futura. Misturar
suítes avaliadas com denominadores de versões diferentes impediria comparação
direta. Se houver mudança aprovada, ela deverá ter versão de identidade explícita,
evidências paralelas e uma tabela de migração, preservando os catálogos antigos.

## Decisões a submeter ao orientador

| Decisão | Proposta para discussão | Estado nesta branch |
|---|---|---|
| Unidade de identidade recursiva | Escolher caminho, declaração, ou uma formalização híbrida; justificar a pergunta científica | Caminho preservado; nenhuma alternativa ativada |
| Universo finito se caminho for escolhido | Definir limite/corte e se o resultado é um prefixo conhecido ou um universo deliberadamente limitado | Corte atual continua incompleto |
| Reúso, inline e composição na identidade por declaração | Definir aliases, refatorações e múltiplas declarações para o mesmo campo | Apenas análise; não implementado |
| Escopo por operação/resposta/mídia | Confirmar que declarações reutilizadas entre esses escopos contam separadamente | Política atual preservada |
| Denominador diante de símbolos/lacunas | Definir divulgação de contagens conhecidas, símbolos e indeterminações; não tratar remoção de símbolos como completude | Partições explícitas, sem métrica de cobertura |
| Matching futuro de status/mídia | Definir precedência código explícito/range/default, complemento de default e regras de wildcard | Seletores originais preservados, sem expansão |
| Classes e documentação incompleta | Confirmar sucesso assumido e universo de erros somente documentado, sempre distinto de erros possíveis | Regra atual preservada com contexto explícito |

Até essa revisão, recomenda-se manter as evidências paralelas e não apresentar
percentuais do catálogo recursivo como cobertura completa do comportamento da API.
