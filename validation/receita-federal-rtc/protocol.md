# Protocolo prévio de validação — Receita Federal RTC

Data: 16/12/2026. Base imutável do gerador:
`108b6c95223451b550067c2e14250a675cc69a59` (software 0.2.0).
Branch exclusiva: `validation/receita-federal-rtc-0.2.0`.

Este protocolo é registrado antes de executar o gerador sobre a nova API ou
observar seu catálogo. A especificação ainda está sendo obtida. O repositório
oficial foi fixado em `0d4b073da96db8d015e50736d1552bbc7623224e`, release 1.7.3.

## Restrições

- Não modificar produção, testes existentes, políticas ou evidências anteriores.
- Preservar o documento obtido byte a byte, com SHA-256 e procedência.
- Extrair documentação por execução local se não houver um arquivo oficial
  versionado. Registrar build, configuração e limites dessa procedência.
- Não executar testes ou requisições de negócio em servidores públicos da RFB.
  Requisições locais devem limitar-se à obtenção da documentação, sem validar
  cálculos tributários. Impedir consultas de versão/telemetria externas.
- Não corrigir o contrato nem o gerador. Registrar divergências como resultados.

## Verificação independente antes da extração

1. Inspecionar somente o OpenAPI preservado; não importar módulos tr_generator
   nos instrumentos de inventário ou construção das expectativas.
2. Produzir um inventário de paths, operações, parâmetros efetivos, corpos,
   seletores de resposta, mídias e schemas. Listar referências, enum/boolean,
   composição, arrays, profundidade, objetos genéricos e ciclos alcançáveis.
3. Para path, operation, parameter, parameter_value, input_content_type,
   status_code_class, status_code e output_content_type, revisar censitariamente
   as identidades semânticas e suas fontes se houver até 500 alvos por critério.
   Acima desse limite, revisar por operação: até três operações por estrato de
   localização/obrigatoriedade, domínio finito, corpo, seletores e mídia.
4. Para response_body_property, usar respostas/mídias como unidades de amostragem.
   Se todo o conjunto tiver até 200 propriedades conhecidas estimadas no
   inventário, revisar todas. Caso maior, aplicar os estratos abaixo.
5. Construir conjuntos esperados completos para cada unidade selecionada, com
   caminhos tipados, nomes, evidências e observações de required/writeOnly.
   A revisão manual deve preceder o congelamento do oráculo e a execução.

## Amostragem estratificada de propriedades

Estratos mutuamente exclusivos, na seguinte prioridade para cada resposta/mídia:

1. Schema com ciclo alcançável.
2. Schema com allOf/oneOf/anyOf alcançável.
3. Schema ausente, genérico ou com construção que impede determinar seus nomes.
4. Schema com propriedades em objetos aninhados (incluindo dentro de arrays).
5. Array de objetos ou referência, sem aninhamento anterior.
6. Objeto com propriedades simples.
7. Corpo primitivo/sem propriedades de objeto.

Selecionar até três unidades de cada estrato não vazio pela menor chave SHA-256
de JSON compacto `["rtc-validation-v1", input_sha256, estrato, path, method,
response, media_type]`. Ordenar chaves lexicograficamente. Não escolher com base
nos TRs ou diagnósticos do gerador. Em cada unidade selecionada, comparar todo
o conjunto esperado, incluindo ausência de alvos, não apenas contagens.

Acrescentar até três unidades ainda não selecionadas para cada fator presente
e não coberto: wildcard, range/default, writeOnly, required/optional, boolean,
enum, parâmetros herdados/sobrescritos e maior profundidade observada. Usar a
mesma ordenação por hash com o nome do fator. Documentar todos os acréscimos.
Fatores ausentes não serão substituídos por construções inventadas.

Os estratos são definidos pelo grafo da especificação. O stack de visita do
inventário pode identificar a primeira aresta circular para tornar o trabalho
finito, mas isso não valida completude do universo irrestrito de caminhos.

## Congelamento e comparação

Comitar entrada, inventário, seleção, expectativas e seus hashes antes do primeiro
catálogo da RFB. Registrar que o mesmo agente implementador realiza esta revisão;
não há independência entre pesquisadores nem revisão humana adicional concluída.
Scripts de leitura/inventário não são um segundo algoritmo cientificamente
validado. Separar revisão manual de contagens automatizadas e informar seu alcance.

Depois do congelamento, executar a CLI sem alterar regras, repetir com dois
PYTHONHASHSEED, comparar bytes, verificar fontes e partições concreto/simbólico.
Executar a suíte existente e registrar códigos de saída, versões e hashes dos
arquivos do gerador. Investigar todos os diagnósticos, por grupos com todas as
ocorrências listadas, atribuindo causa ao contrato, à política ou ao algoritmo.

## Limites da inferência

A seleção por hash é determinística e estratificada, não uma amostra probabilística
com estimativa de taxa de erro. Não calcular intervalos de confiança nem extrapolar
ausência de divergências da amostra para todo o catálogo. Relatar separadamente:
universo conhecido, fração de escopos/TRs revisados, partes não revisadas, elementos
simbólicos e indeterminações. Zero divergência em amostra não prova ausência de
falsos positivos/negativos no universo completo ou no comportamento da API.
