# Evidências do mini-experimento

**65 entradas conferidas; catálogo incompleto; revisão humana pendente.**
Esta pasta existe somente na branch `validation/mini-experiment-openapi`.
O gerador 0.1.0, política 1.0.0 e a `main` foram preservados.

Comece pelo [relatório didático](report.md), depois use a
[matriz de revisão](review-matrix.csv) e o [roteiro humano](human-review.md).

| Arquivo | Uso |
|---|---|
| [input/openapi.original.json](input/openapi.original.json) | Original preservado byte a byte |
| [provenance.json](provenance.json) | Commits, Git blob, SHA-256 e hashes do algoritmo congelado |
| [protocol.md](protocol.md) | Critérios e limites definidos antes de observar a extração |
| [expected-requirements.json](expected-requirements.json) | 65 alvos explícitos definidos por leitura independente da saída |
| [expected-counts.json](expected-counts.json) | Contagens pré-registradas |
| [oracle-freeze.json](oracle-freeze.json) | Hashes dos arquivos antes da execução |
| [actual/catalog.json](actual/catalog.json) | Catálogo completo, sem editar a saída do software |
| [actual/summary.txt](actual/summary.txt) | Resumo legível e diagnósticos |
| [actual/counts.json](actual/counts.json) | Contagens e completude extraídas |
| [execution.json](execution.json) | Comandos, ambiente, códigos de saída e hashes das duas execuções |
| [comparison.json](comparison.json) | Comparação de conjuntos completos por critério |
| [comparison-counts.csv](comparison-counts.csv) | Contagens esperadas/extraídas, extras e ausentes |
| [diagnostic-audit.json](diagnostic-audit.json) | Investigação dos 14 diagnósticos e dos nove schemas genéricos |
| [verification.json](verification.json) | Conferência de IDs, ponteiros, metadados e preservação |
| [baseline-checks.json](baseline-checks.json) | Resultado dos 112 testes existentes, lint e formatação |
| [SHA256SUMS](SHA256SUMS) | Integridade dos arquivos de evidência; caminhos relativos à raiz do repositório |

Não há avaliador de suítes, cálculo de cobertura ou integração com LLMs nesta
validação. O único script novo compara arquivos de evidência deste caso e confere
seus hashes; não extrai novos requisitos da especificação.

## Reprodução

Na raiz do repositório, com as dependências já instaladas:

```bash
python validation/mini-experiment/verify_evidence.py
```

O script não importa o gerador e não altera o oráculo. Confere hashes,
identidades, fontes e metadados e reexporta a comparação/matriz desta evidência.
As colunas de revisão humana são inicializadas vazias: para não perder anotações,
revise uma **cópia** da matriz e não use o original para preenchimento.

Para conferir os arquivos preservados antes de qualquer reprodução:

```bash
shasum -a 256 -c validation/mini-experiment/SHA256SUMS
```

Para repetir a extração sem sobrescrever a evidência original:

```bash
PYTHONHASHSEED=0 python -m tr_generator generate \
  validation/mini-experiment/input/openapi.original.json \
  --output /tmp/mini-catalog.json --summary /tmp/mini-summary.txt \
  --max-schema-depth 64
```

O código de saída esperado é **1**, por incompletude. Compare:

```bash
cmp validation/mini-experiment/actual/catalog.json /tmp/mini-catalog.json
cmp validation/mini-experiment/actual/summary.txt /tmp/mini-summary.txt
```

As duas comparações devem terminar com código 0. O resultado não depende da
disponibilidade de `localhost:8080`. Não execute o serviço para esta conferência.

Para confirmar que o código e os testes do produto não mudaram:

```bash
git diff --exit-code e8a9318a0f46eb5bc6b2cd62b32e5bf43e312fd4 -- \
  tr_generator pyproject.toml requirements-dev.lock tests
```

Uma igualdade de conjuntos nesta pasta não deve ser interpretada como aprovação
do universo completo do artigo: as limitações e propostas não implementadas
estão no relatório.
