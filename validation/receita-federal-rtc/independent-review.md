# Revisão da especificação antes do catálogo

Esta revisão antecede a execução do TR Generator sobre o OpenAPI da RTC. O
protocolo foi commitado em `4d95933`. A mesma pessoa/agente que implementou o
gerador realiza a transcrição; não houve ainda revisão por um segundo pesquisador.

## Censo dos oito critérios menores

A matriz operations.csv foi conferida a partir das declarações do documento:

| Critério | Expectativa antes da execução | Base documental |
|---|---:|---|
| Path | 51 | Chaves literais de paths |
| Operation | 53 | 42 GET e 11 POST; xml/generate e xml/validate têm ambos os métodos |
| Parameter | 76 | 56 query + nove path + 11 corpos únicos |
| Parameter Value | 20 | tipo: oito valores em cada um dos dois POST XML; subtipo: dois; papel: dois |
| Input Content-Type | 11 | Dez application/json e um application/xml, em 11 corpos |
| Status Code Class | 105 | 53 successful documentados; 52 erroneous, reunindo 4XX e 5XX |
| Status Code | 178 | 53×200 + 44×400 + 19×404 + 13×422 + 49×500 |
| Output Content-Type | 104 | União por operação; 103 pares concretos e um `*/*` |

Dos parâmetros externos, 46 query e nove path são obrigatórios; dez query são
opcionais. Os 11 requestBody são required. Não existem parâmetros header/cookie,
herança de path ou overrides nesta entrada. Os domínios finitos são somente quatro
parâmetros query; nenhum parâmetro inteiro ou corpo tem domínio boolean/enum na
raiz. As propriedades booleanas de respostas e enums internos de corpos não
acrescentam Parameter Value TRs pela política atual.

Cada linha semântica do censo está materializada em expected-requirements.json.
O materializador independente usa acesso direto às declarações e exige os formatos
encontrados nesta API; não importa o gerador nem pretende ser um segundo extrator
geral validado. O alcance da revisão é o universo documentado da política, não a
correção tributária ou o comportamento real da implementação.

## Amostra de propriedades: 16 escopos, 268 alvos conhecidos

O perfil da especificação estimou 1.489 ocorrências de propriedades nomeadas nos
178 escopos resposta/mídia. Essa estimativa organiza a amostragem; não é um oráculo
independente para o conjunto completo do critério.

A seleção por hash prevista no protocolo produziu três unidades por estrato
presente (ou todas se menos de três). Os estratos ciclo e composição estão vazios;
o de array de objeto sem aninhamento também está vazio. Arrays de primitivos
dentro de um objeto simples não são classificados como arrays de objetos.

| Estrato | População | Seleção inicial |
|---|---:|---:|
| Indeterminado/mapa aberto | 124 | 3 |
| Objeto aninhado | 16 | 3 |
| Objeto simples | 35 | 3 |
| Primitivo, sem propriedades de objeto | 3 | 3 |

Foram adicionados um escopo wildcard e três escopos com enum ainda não
representado. Esses acréscimos também cobrem a profundidade máxima (sete
propriedades) e booleans. Não existem writeOnly, composições, ciclos ou status
range/default para selecionar. Nenhum schema de resposta usa required; portanto
esta amostra não testa propriedades de resposta obrigatórias.

manual-property-groups.json contém a transcrição manual completa de todos os
caminhos dos 16 escopos. O maior caso, POST /calculadora/observabilidade/regime-geral,
200/application/json, contém 174 alvos transcritos. Grupos com prefixes repetidos
mantêm os diferentes caminhos mesmo quando compartilham a mesma declaração,
como DiferimentoDomain em gIBSUF, gIBSMun e gCBS. O materializador apenas converte
essa transcrição em tokens e verifica suas fontes; não descobre propriedades
percorrendo o grafo do OpenAPI para produzir o oráculo.

Os demais casos cobrem seis propriedades de ProblemDetail em três respostas de
erro; 22 propriedades de ClassificacaoTributariaDadosAbertosOutput em dois usos;
modelos simples; o wildcard de /versao/status; e três conjuntos vazios para
schemas de resposta primitivos. Todos os alvos transcritos têm required:false
no pai imediato. Não existe afirmação de viabilidade ou cobertura de campos não
documentados dentro dos mapas abertos.

## Constatações independentes relevantes

- ProblemDetail possui seis propriedades nomeadas. A sexta, literalmente
  `properties`, é um objeto com additionalProperties:{}. Esse é um mapa aberto
  de extensões, não um objeto proibido de ter campos. A documentação permite
  chaves dinâmicas e não fornece um universo finito de nomes para elas.
- GET /versao/status usa mídia `*/*` e VersaoOfflineOutput, com nove campos
  nomeados. Esperam-se nove TRs de propriedade com escopo simbólico, além do
  requisito simbólico da própria mídia.
- O documento informa info.version:v0, embora o POM da aplicação esteja em 1.7.3.
  Não corrigir esse metadado.
- GET /calculadora/dados-abertos/classificacoes-tributarias/nbs, 200, declara
  type:string. Consequentemente o conjunto esperado de propriedades é vazio;
  não inferir uma coleção pelo nome da operação.
- BaseCalculoUnificadaNfseInput.opSimpNac referencia um enum integer [1,2,3,4],
  mas seu irmão enum contém strings ["1","2","3","4"]. No OpenAPI 3.1 ambos
  restringem o mesmo valor, sugerindo interseção vazia. Isso é uma possível
  inconsistência documental, não uma obrigação adicional de teste. O gerador
  não prova satisfatibilidade de schemas de campos de corpo.

## Limitações

O censo cobre os oito critérios menores; propriedades cobrem 16/178 escopos e
268 alvos transcritos. O algoritmo de inventário não constitui uma validação
manual de todos os restantes. A seleção é determinística, não probabilística;
não extrapolar taxas de erro ou inferir ausência de falsos positivos/negativos
fora da amostra. Parte expressiva da seleção reutiliza modelos; documentar essa
dependência. Comparar também os conjuntos vazios, não apenas linhas existentes.
