# Obtenção local do documento oficial

O repositório adota geração code-first por SpringDoc, conforme ADR006. Não foi
encontrado um JSON/YAML OpenAPI versionado na árvore fixada. A release consultada
não possui assets binários. Foi necessário compilar e executar a aplicação local.

Fonte: ReceitaFederal/calculadora-rtc-regime-regular, commit
`0d4b073da96db8d015e50736d1552bbc7623224e`. A tag 1.7.3 aponta para
`354241487cc78173aa4836084b4a29c4da29d353`; ambos possuem a mesma árvore
`fcec9bc5cbd62b2c32cd4d5ecce46362b14e0410`. A árvore de fontes não foi alterada.
Somente calculadora/ e target/ foram criados como saídas locais do build.

Ambiente observado: macOS arm64, OpenJDK 25.0.2, Maven 3.10.0. O Maven instalado
foi usado diretamente, com cache dedicado ao experimento. O POM fixa aplicação
1.7.3, Spring Boot 4.1.2 e biblioteca SpringDoc 3.2.0. Esse último número não é a
versão do formato OpenAPI, que é **3.1.0** no documento efetivamente obtido.

## Comandos reproduzíveis

Executar em uma pasta de trabalho separada do TR Generator:

```bash
git clone https://github.com/ReceitaFederal/calculadora-rtc-regime-regular.git
cd calculadora-rtc-regime-regular
git checkout --detach 0d4b073da96db8d015e50736d1552bbc7623224e
mkdir -p calculadora/db
```

Configurar JAVA_HOME para um JDK 25 instalado. O comando real, com todos os
argumentos e caminhos, está em commands.json. A forma portátil é:

```bash
mvn -B -ntp -Dmaven.repo.local=/caminho/para/cache-dedicado \
  -Dmaven.test.skip=true flyway:migrate \
  -Dflyway.configFiles=./flyway/flyway-pro.conf package
```

Foram aplicadas **74 migrações**, o build terminou em exit 0 e os testes Java
foram explicitamente pulados. Não se afirma que os testes da calculadora passaram.
O banco SQLite foi gerado apenas para permitir a inicialização; o perfil offline
o abre em modo somente leitura.

```bash
OTEL_SDK_DISABLED=true java -jar target/api-regime-geral.jar \
  --spring.profiles.active=offline \
  --server.address=127.0.0.1 --server.port=18081 \
  --management.server.address=127.0.0.1 --management.server.port=19081 \
  --versao.url=http://127.0.0.1:9/unavailable \
  --versao.connect-timeout=100ms --versao.read-timeout=100ms \
  --management.tracing.enabled=false \
  --management.otlp.tracing.export.enabled=false \
  --management.otlp.metrics.export.enabled=false
```

O perfil offline possui uma consulta de versão no ApplicationReadyEvent cujo
destino padrão é um servidor público da RFB. O override acima foi aplicado **antes
da inicialização**. O log confirma três tentativas somente para 127.0.0.1:9,
recusadas localmente. Observabilidade/exportação externa foi desabilitada.

Foram feitas duas requisições de documentação, ambas exclusivamente para:

```text
GET http://127.0.0.1:18081/api/api-docs
```

Uma reprodução com curl pode solicitar bytes JSON sem compressão:

```bash
curl --fail --silent --show-error -H 'Accept: application/json' \
  -H 'Accept-Encoding: identity' \
  http://127.0.0.1:18081/api/api-docs --output openapi.original.json
```

Na captura realizada, o cliente foi fetch do Node: a primeira resposta teve
Content-Encoding:gzip, descomprimido automaticamente pelo transporte. A segunda
pediu identity e retornou Content-Length:170058. Os documentos JSON foram
**idênticos byte a byte**, sem normalização, pretty-print, ajuste de servers ou
correção de conteúdo. A primeira cópia foi mantida integralmente.

SHA-256 do documento de 170.058 bytes:
`a27d8ecbd22037e3246b4679c0450599ddb7c7f3d888d6cceb8677fd5dd45123`.

O documento declara info.version:v0. Essa identificação foi preservada e registrada
separadamente da versão 1.7.3 do aplicativo. O endereço de servers reflete a
instância local. Não houve comparação com a implantação pública.

A aplicação foi encerrada por SIGTERM depois da segunda captura; exit 143 e
shutdown gracioso constam dos registros. Não foram chamados endpoints de cálculo,
de negócio ou de versão pelo experimento. A consulta automática de versão ficou
restrita ao destino local recusado. Os testes existentes executados nesta etapa
são os testes Python do TR Generator.

## Alcance da procedência

Trata-se do OpenAPI gerado pela distribuição oficial, com perfil **offline**.
Esse perfil expõe inclusive GET /versao/status. Não se presume identidade com o
contrato de uma instalação online, outro perfil ou outra release. Não filtramos
esse endpoint nem alteramos mídia wildcard para torná-lo mais conveniente.

Logs, cabeçalhos HTTP, comandos e cópias dos arquivos oficiais de configuração
estão nesta pasta. A licença MIT original está preservada em source/LICENSE.
O código foi consultado para aquisição/configuração e rastreamento de anotações;
os conjuntos de requisitos esperados foram derivados somente do OpenAPI capturado.
