# Validação RTC / Receita Federal

**Resultado: entrada inválida, antes da extração.** Não interpretar o catálogo
vazio como ausência de requisitos ou como 866 falsos negativos. Os quatro erros
decorrem de dois headers Cache-Control sem schema/content. A acurácia dos nove
extratores nesta API não foi avaliada.

Leia [report.md](report.md) para o relatório completo em português.

| Evidência | Arquivo |
|---|---|
| Documento oficial original, perfil offline | input/openapi.original.json |
| Commit, versões e hashes | provenance.json |
| Build, configuração local, proteção de acesso público, encerramento | acquisition/procedure.md e logs |
| Estratégia prévia e congelamento | protocol.md / oracle-freeze.json |
| Amostra de 16 escopos e transcrição manual de 268 propriedades | sampling-plan.json / manual-property-groups.json |
| Censo de 598 alvos em oito critérios + amostra | expected-requirements.json |
| Catálogo completo real, status invalid | actual/catalog.json |
| Resumo e contagens concretas/simbólicas, todas zero | actual/summary.txt / actual/counts.json / counts.csv |
| Comparação bloqueada, sem afirmação de acurácia | comparison.json / review-matrix.csv |
| Quatro erros, duas causas e inconsistências adicionais | diagnostic-audit.json |
| Complexidade e referências | specification-profile.json / schema-graph-audit.json |
| Execução do gerador e 162 testes existentes | execution.json / actual/ |
| Integridade | SHA256SUMS |
| Branches anteriores preservadas e CI aprovado nas três versões | remote-verification.json |

O algoritmo 0.2.0, os testes, a configuração e todas as evidências anteriores
permanecem iguais à base 108b6c9. Não houve chamadas de teste a servidores públicos
da RFB, correção de OpenAPI, geração de Collections, avaliador ou merge na main.

O OpenAPI e os arquivos oficiais da calculadora mantêm a procedência e a licença
MIT preservada em acquisition/source/LICENSE. A cópia adicional do schema OpenAPI
é do OpenAPI Initiative; os avisos e a licença Apache 2.0 correspondentes já estão
no diretório tr_generator/validation_schemas e em THIRD_PARTY_NOTICES.md da raiz.
