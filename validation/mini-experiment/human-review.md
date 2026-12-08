# Roteiro de revisão humana

Situação: **pendente**. Este documento não registra aprovação pelo pesquisador
ou orientador. A concordância de conjuntos foi conferida automaticamente; a
interpretação científica precisa de julgamento humano.

## Material para abrir

1. [Relatório didático](report.md).
2. [OpenAPI original preservado](input/openapi.original.json).
3. [Oráculo manual congelado](expected-requirements.json) e [protocolo](protocol.md).
4. [Matriz de requisitos](review-matrix.csv), com 65 linhas e campos vazios.
5. [Catálogo original do gerador](actual/catalog.json) e [auditoria dos diagnósticos](diagnostic-audit.json).

Na matriz, filtre por criterion ou manual_id e confira o caminho, método e alvo.
O campo manual_evidence_json aponta para a justificativa no OpenAPI.
generator_sources_json contém a trilha preservada pelo algoritmo. O campo
set_comparison indica correspondência mecânica; não é uma decisão científica.

## Decisões por requisito

Preencha human_review_decision com uma das opções: **aceitar**, **rejeitar** ou
**indeterminado**. Use human_review_comment para explicar a decisão e referenciar
o ponteiro do OpenAPI ou a seção do artigo que a sustenta. Não substitua o arquivo
do oráculo congelado: registre correções propostas em uma cópia versionada.

## Decisões metodológicas essenciais

- [ ] Confirmar os cinco caminhos e as nove combinações caminho/método.
- [ ] Aprovar onze parâmetros: sete ocorrências de code e quatro corpos únicos.
- [ ] Confirmar ausência de enum/booleano e classificar Parameter Value como sem domínio aplicável.
- [ ] Aprovar o escopo por operação das quatro mídias de entrada.
- [ ] Decidir se nove classes de sucesso documentadas são uma referência suficiente diante de erros desconhecidos.
- [ ] Confirmar os nove códigos 200, sem inferir 201 ou erros não descritos.
- [ ] Conferir cada um dos oito caminhos de propriedades e a obrigatoriedade condicional de Project.title.
- [ ] Escolher a interpretação científica da recursão: declaração de propriedade ou caminho de instância com corte.
- [ ] Reconhecer os nove schemas genéricos como informação insuficiente, sem inferir modelos pelo endpoint.
- [ ] Aprovar a separação entre seis pares de mídia concreta e quatro padrões de saída.
- [ ] Revisar individualmente os cinco avisos de incompletude e os nove avisos informativos de erro não documentado.
- [ ] Registrar que nenhuma taxa de cobertura de suíte ou precisão/recall geral foi calculada.

## Ata a preencher pelo revisor

| Campo | Preenchimento humano |
|---|---|
| Nome do revisor | |
| Data | |
| Revisão dos arquivos utilizada | |
| Decisão sobre o conjunto conhecido de 65 entradas | |
| Decisão sobre uso como denominador | |
| Tratamento aprovado para schemas genéricos | |
| Tratamento aprovado para recursão | |
| Tratamento aprovado para curinga de mídia | |
| Tratamento aprovado para erros não documentados | |
| Propostas de correção e referências | |
| Pendências antes de APIs maiores | |

Se houver rejeições, mantenha a evidência original e registre as divergências.
Uma mudança de política ou do algoritmo deve ser uma etapa posterior aprovada,
com novo versionamento e comparação, sem ajustar esta evidência retroativamente.
