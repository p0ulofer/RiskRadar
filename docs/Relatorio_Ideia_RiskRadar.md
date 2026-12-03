# RiskRadar
## Mapa de risco rodoviário e alertas de proximidade para rodovias federais brasileiras

**Relatório de ideia**

Proposta de aplicativo móvel que transforma dados públicos de acidentes da Polícia Rodoviária Federal (PRF) em informações visuais e úteis para motoristas, com foco inicial nas rodovias federais do Nordeste.

## 1. Resumo da proposta

O RiskRadar é uma ideia de aplicativo que apresenta no mapa trechos de rodovias federais com concentração histórica de acidentes. O usuário poderá consultar os locais de maior risco, visualizar informações resumidas de cada trecho e receber alertas de proximidade enquanto o aplicativo estiver aberto.

A proposta é facilitar a interpretação dos dados públicos da PRF, normalmente disponibilizados em arquivos extensos, convertendo-os em uma experiência visual simples e acessível.

## 2. Problema e motivação

- Os registros públicos de acidentes são volumosos e difíceis de interpretar rapidamente por motoristas.
- Quem percorre uma rodovia desconhecida pode não saber quais trechos possuem histórico de acidentes graves.
- Aplicativos de navegação tradicionais priorizam rotas e condições de trânsito; o RiskRadar destacaria o histórico de acidentes e sua gravidade.

## 3. Público-alvo

- Motoristas e motociclistas que utilizam rodovias federais, especialmente em viagens por trajetos desconhecidos.
- Motoristas profissionais, como caminhoneiros, entregadores e motoristas de aplicativo.
- Estudantes e pesquisadores interessados em segurança viária e análise de dados.

## 4. Funcionalidades propostas

### Mapa de hotspots

Exibe trechos com concentração de acidentes usando cores para diferenciar os níveis de risco: verde (baixo), amarelo (médio), laranja (alto) e vermelho (crítico).

### Filtros

Permite filtrar os pontos por estado, rodovia e nível mínimo de risco.

### Detalhes do trecho

Mostra localização, quantidade de acidentes, mortes, feridos, causas e tipos mais comuns, além de informações disponíveis sobre a infraestrutura próxima.

### Perto de mim

Lista os trechos de risco mais próximos da localização do usuário, mediante autorização de GPS.

### Alertas de proximidade

Apresenta avisos no aplicativo e notificações locais ao se aproximar de um trecho classificado como de alto risco. A voz poderá ser opcional.

### Modo offline

Mantém os dados principais disponíveis no aparelho mesmo sem conexão com a internet.

### Sobre e segurança

Explica a origem dos dados, a metodologia e as limitações das informações apresentadas.

## 5. Fonte dos dados e metodologia

A principal fonte prevista são os [Dados Abertos da PRF](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf), especialmente os registros de acidentes agrupados por ocorrência. A proposta considera dados dos anos de 2022 a 2026, observando que o ano de 2026 pode estar incompleto no momento da coleta.

O processamento dos dados pode seguir estas etapas:

1. **Limpeza:** padronizar campos e remover registros sem coordenadas válidas ou fora do território brasileiro.
2. **Agrupamento espacial:** identificar concentrações de acidentes por estado e rodovia, evitando misturar trechos de rodovias diferentes.
3. **Cálculo de risco:** atribuir pesos diferentes aos acidentes conforme a gravidade, com maior peso para ocorrências com mortes.
4. **Classificação:** separar os hotspots em níveis baixo, médio, alto e crítico.
5. **Exportação:** gerar um arquivo compacto para o aplicativo consultar os dados sem depender de um servidor próprio.

## 6. Tecnologias previstas

- **Aplicativo:** React Native com Expo e TypeScript.
- **Mapa:** `react-native-maps`.
- **Recursos do dispositivo:** GPS, notificações locais, síntese de voz e armazenamento local.
- **Processamento de dados:** Python, pandas, NumPy e scikit-learn.
- **Testes:** testes automatizados para o processamento dos dados e para a lógica de localização e alertas.

## 7. Escopo inicial e evolução

A primeira versão prioriza o mapa, os filtros, os detalhes dos trechos, a lista de locais próximos, os alertas em primeiro plano, as configurações e o funcionamento offline. Depois que essa base estiver estável, poderão ser avaliadas a atualização remota dos dados e a automação periódica do processamento.

Como extensões futuras, a ideia poderá considerar incidentes recentes de trânsito, relatos colaborativos, alertas em segundo plano e ampliação da cobertura para todos os estados brasileiros.

## 8. Limitações e cuidados

- O aplicativo apresenta histórico de acidentes; não prevê acidentes futuros e não informa ocorrências em tempo real na versão inicial.
- Os dados podem conter lacunas ou estar incompletos, e a ausência de informação sobre infraestrutura não significa que ela não exista.
- A localização deve ser processada no aparelho na versão inicial, sem envio a servidores.
- O aplicativo não substitui a atenção do motorista, a sinalização viária ou os aplicativos de navegação. A interface não deve exigir interação durante a condução.
- Os dados e mapas de terceiros devem ser apresentados com as atribuições e licenças pertinentes.

## 9. Etapas sugeridas

1. **Base funcional:** revisar o protótipo e consolidar mapa, filtros, detalhes e consulta de locais próximos.
2. **Alertas e segurança:** implementar e validar alertas de proximidade, configurações e informações de segurança.
3. **Robustez:** garantir funcionamento offline, tratamento de falhas e possibilidade de atualização dos dados.
4. **Validação e apresentação:** testar em dispositivo físico, revisar acessibilidade, documentar e preparar demonstração.

## 10. Resultado esperado

Espera-se desenvolver uma ferramenta móvel que torne os dados históricos de acidentes rodoviários mais compreensíveis e acessíveis, ajudando o usuário a reconhecer trechos que merecem atenção redobrada. O resultado também pode servir como demonstração acadêmica de integração entre desenvolvimento mobile, processamento de dados e análise espacial.

---

**Observação:** este documento apresenta a ideia e o escopo proposto para discussão acadêmica; não representa uma afirmação de que todas as funcionalidades já estejam implementadas.
