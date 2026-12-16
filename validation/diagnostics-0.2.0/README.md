# Development validation — 0.2.0

Leia [report.md](report.md) para resultados e decisões pendentes. Esta pasta
contém evidências novas; `../mini-experiment/` permanece integralmente preservada.

| Arquivo | Finalidade |
|---|---|
| actual/catalog.json | Catálogo completo: 65 alvos, 61 concretos e quatro simbólicos |
| actual/summary.txt | Resumo legível com contextos dos diagnósticos |
| comparison.json / counts.csv | Comparação integral contra o oráculo congelado e catálogo anterior |
| expected-additions.json | Expectativas manuais dos novos relatos, baseadas na auditoria anterior |
| execution.json / actual/*tests* | Ambiente, comandos, códigos de saída e logs |
| packaging.json / public-comparison.json | Verificações executadas do wheel e corpus fixado |
| remote-verification.json | Referências remotas preservadas e CI aprovado nas três versões de Python |
| run_validation.py | Repete testes e CLI; escreve somente esta pasta |
| compare_evidence.py | Compara catálogos; não importa o extrator nem avalia testes de API |
| SHA256SUMS | Hashes dos arquivos novos, excluindo o próprio manifesto |

Não há revisão humana adicional concluída. Extração incompleta continua sendo um
resultado esperado, com exit 1 na CLI. Não foi alterada a identidade recursiva.
