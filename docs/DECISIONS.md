# Decisões do projeto RiskRadar

Este documento registra as decisões tomadas durante a execução do pipeline.
Formato: **decisão**, **motivo** e **alternativas descartadas**.

## Fase 1 — Dados

### D1. Usar os arquivos reais da PRF de 2022 a 2026
- **Decisão:** baixar os CSVs oficiais "Agrupados por ocorrência" (`datatran2022.zip` a `datatran2026.zip`) a partir dos links publicados na página oficial de Dados Abertos da PRF.
- **Motivo:** os arquivos estavam acessíveis; a missão prioriza dados reais e só admite o gerador sintético como fallback.
- **Alternativas descartadas:** dados sintéticos (desnecessários) e o projeto antigo (proibido pela missão).

### D2. Arquivos já estão no nível de ocorrência
- **Decisão:** não consolidar linhas na carga real. Cada arquivo `datatranAAAA.csv` tem exatamente uma linha por `id`.
- **Motivo:** a inspeção mostrou 64.606 / 67.766 / 73.202 / 72.529 / 48.712 linhas e a mesma quantidade de `id` únicos em 2022–2026.
- **Alternativa descartada:** usar o arquivo "todas as causas e tipos" e consolidar. A consolidação continua implementada e testada para tolerar esse formato no futuro.

### D3. Encoding e delimitador
- **Decisão:** detectar automaticamente o encoding (utf-8-sig/utf-8 e fallback latin-1) e o delimitador (`;` ou `,`), com preferência por `;` quando a linha de cabeçalho tem mais ponto e vírgula.
- **Motivo:** os arquivos reais são latin-1 com `;`; a detecção evita quebrar caso a PRF publique uma variação.
- **Alternativa descartada:** fixar `latin-1` e `;` no código.

### D4. Números decimais com vírgula
- **Decisão:** converter latitude, longitude e km com uma função que troca vírgula por ponto e remove separador de milhar quando os dois separadores aparecem.
- **Motivo:** os arquivos usam `-8,0512` e `415,5`.
- **Alternativa descartada:** `pandas.read_csv(decimal=",")`, que não cobre a mistura de separadores e dificulta os testes isolados.

### D5. Chave composta (ano, id)
- **Decisão:** usar `(ano, id)` como chave de acidente, mesmo tendo sido verificado que `id` é único entre todos os anos (0 duplicatas em 326.815 registros).
- **Motivo:** segurança contra mudanças de numeração em publicações futuras, conforme a missão.
- **Alternativa descartada:** usar apenas `id`.

### D6. Vítimas em arquivos com múltiplas linhas por acidente
- **Decisão:** na consolidação, verificar por `(ano, id)` se as colunas de vítimas variam. Se não variam, usar o primeiro valor; se variam, somar. As demais colunas usam o primeiro valor.
- **Motivo:** atender aos dois formatos possíveis sem inventar dados.
- **Resultado real:** não se aplica aos arquivos de 2022–2026, que já são agrupados por ocorrência. O comportamento está coberto por testes.

### D7. Registros descartados na limpeza
- **Decisão:** descartar registros sem coordenadas, com `(0,0)`, fora do retângulo do Brasil, com UF/ano não solicitados ou com BR inválida (`BR <= 0`).
- **Motivo:** esses registros não permitem posicionamento geográfico ou não pertencem ao recorte.
- **Números do build real (NE, 2022–2026):** 1 coordenada fora do Brasil e 172 registros com BR inválida (`BR = 0`). Nenhuma coordenada ausente ou `(0,0)`.

## Fase 2 — Pipeline

### D8. `--years 2022 2026` é um intervalo inclusivo
- **Decisão:** quando dois anos são informados, expandir para todos os anos entre eles (2022, 2023, 2024, 2025, 2026).
- **Motivo:** é a leitura da interface pedida na missão e permite comparar o recorte completo.
- **Alternativa descartada:** tratar os dois valores como uma lista de apenas dois anos.

### D9. Clustering por (UF, BR), com raio de 300 m e mínimo de 5 acidentes
- **Decisão:** agrupar separadamente para cada par (UF, BR), com `haversine` e coordenadas em radianos, usando a vizinhança de 300 m e o mínimo de 5 acidentes. O método final de seleção dos trechos é o de **picos de densidade com supressão de sobreposição** (ver D24); antes, a seleção usava DBSCAN puro.
- **Motivo:** evita fundir rodovias diferentes e segue exatamente os parâmetros da missão (300 m / 5 acidentes).
- **Alternativa descartada:** clusterizar tudo de uma vez e filtrar por BR depois.

### D10. Raio do hotspot
- **Decisão:** centro pela média das coordenadas; `radius_m` = percentil 90 das distâncias haversine ao centro, limitado a `[100, 500]` m.
- **Motivo:** representa a extensão típica do trecho sem ser distorcido por outliers.
- **Alternativa descartada:** raio fixo de 300 m para todos os hotspots.

### D11. Score e níveis
- **Decisão:** pontos por acidente = 1 (sem vítimas), 4 (com feridos) ou 13 (com mortos), usando `classificacao_acidente` quando reconhecida e, na ausência, derivando de `mortos`/`feridos`. O score é a soma dos pontos do cluster. Níveis: `critico` ≥ p95, `alto` ≥ p80, `medio` ≥ p50, `baixo` abaixo.
- **Motivo:** segue a inspiração na UPS da PRF e a regra de percentis da missão.
- **Alternativa descartada:** média de pontos por acidente (perderia o volume de acidentes do trecho).

### D12. Ids dos hotspots
- **Decisão:** `UF-BR-NNNN`, com `NNNN` reiniciando em `0001` por par (UF, BR) e ordenado por score decrescente.
- **Motivo:** legível, estável dentro do mesmo build e segue o exemplo `PE-101-0007`.
- **Alternativa descartada:** hash aleatório (difícil de ler) ou sequência global (muda quando outra UF é incluída).

### D13. Hash e versão dos dados
- **Decisão:** `data_version = AAAAMMDD-<8 primeiros hex do SHA-256 do conteúdo canônico de hotspots + parâmetros>`; `generated_at` em UTC.
- **Motivo:** o app compara versões sem baixar o arquivo grande; o hash muda quando os dados mudam.
- **Alternativa descartada:** usar apenas a data (não detectaria reprocessamento no mesmo dia).

### D14. Fallback sintético
- **Decisão:** manter `synthetic.py` e acioná-lo automaticamente se não houver CSV válido; nesse caso `fonte = "sintetico"` e o app exibe "Dados de demonstração".
- **Motivo:** a missão exige o fallback, embora o download real tenha funcionado.
- **Alternativa descartada:** falhar o build sem dados.

### D15. OpenStreetMap (fase opcional)
- **Decisão:** executar a fase 8 apenas após as fases 1–7 estarem completas e commitadas; se a Overpass API falhar, registrar e seguir.
- **Motivo:** a própria missão condiciona a fase opcional.

### D16. Enriquecimento OSM por hotspot, em lotes e com cache
- **Decisão:** consultar a Overpass API para cada hotspot, mas agrupar até 150 hotspots por requisição; contar `traffic_signals`, `crossing`, `traffic_calming` e `speed_camera` dentro de `radius_m + 100 m`; gravar cada resposta em cache SHA-1 em `pipeline/data/cache/osm/`; usar pausa entre requisições e retry com backoff exponencial; gerar `schema_version = 2` e campo opcional `infra`.
- **Motivo:** 3.165 requisições individuais seriam lentas e hostis ao serviço; o cache torna reexecuções baratas. Um elemento pode ser contado em dois hotspots se os raios se sobrepuserem, o que reflete a área de cada trecho.
- **Endpoint:** `overpass-api.de` respondia 502/504 durante a execução; foi usado o espelho `https://overpass.openstreetmap.fr/api/interpreter`, configurável com `--osm-endpoint`. A falha é tratada como opcional: após 3 lotes consecutivos com erro, o build segue sem `infra` e com schema 1.
- **Alternativas descartadas:** uma requisição por hotspot (lenta) e baixar um extrato Geofabrik do Brasil (centenas de MB, fora do escopo).

## Fase 3–7 — App

### D17. Expo SDK 58 e Expo Go
- **Decisão:** usar Expo SDK 58 (`expo ^58.1.1`, React Native 0.88.1, React 19.3.0), `expo-router`, TypeScript strict e apenas dependências nativas suportadas pelo Expo Go.
- **Motivo:** o Expo Go da loja só executa um SDK por vez; quando ele atualiza para o SDK 58, projetos no 57 deixam de abrir. A migração elimina a necessidade de reinstalar uma versão antiga do Expo Go.
- **Observação:** as dependências de desenvolvimento também foram alinhadas (Jest 30, `jest-expo` 58, `eslint-config-expo` 58, `@types/react` 19.3). O `expo-doctor` passa em 20/20 checks.
- **Requisito de ambiente:** Node.js 22.13+ (o SDK 58 não suporta Node 20).
- **Ajuste local:** o `react-native-webview` 14.0.1 (versão fixada pelo SDK 58) tem um erro de tipos (`WebView<P = undefined>` gera `never`); `LeafletMap.tsx` usa um alias tipado até o upstream corrigir (feito na v16).

### D18. Dados locais: seed + cache + atualização opcional
- **Decisão:** embarcar `hotspots.json` em `app/assets/data/` como seed; na inicialização, usar cache em arquivo se válido e cair para o seed em qualquer erro; atualização remota só ocorre se `EXPO_PUBLIC_DATA_URL` estiver definida e a `data_version` remota for diferente.
- **Motivo:** o app precisa abrir offline e nunca ficar inutilizável por JSON corrompido ou falta de rede.

### D19. Alertas somente em primeiro plano
- **Decisão:** monitorar a posição com `watchPositionAsync` (precisão balanceada, `distanceInterval` de 50 m) apenas enquanto o app está aberto; notificações locais, banner e voz (opcional) ao entrar no raio configurado.
- **Motivo:** é o escopo explícito da missão; alertas em segundo plano exigiriam tarefa nativa e permissões adicionais, incompatíveis com Expo Go.
- **Regras:** cooldown de 10 minutos por hotspot e no máximo 1 alerta a cada 30 segundos; nível mínimo padrão `alto`.

### D20. Índice espacial em grade
- **Decisão:** indexar hotspots em células de 0,1° e consultar apenas as células vizinhas para filtros, mapa e “Perto de mim”.
- **Motivo:** evita varrer 3.165 hotspots a cada atualização de posição no modo alerta.
- **Alternativa descartada:** k-d tree (melhoraria consultas, mas adiciona dependência e complexidade para o volume atual).

### D21. Carregamento tardio do `expo-notifications`
- **Decisão:** não importar o `index` do pacote `expo-notifications` (que exige o módulo nativo `ExpoTopicSubscriptionModule`, ausente no Expo Go e usado só por push com tópicos). A ponte `src/lib/notifications.ts` carrega **apenas os submódulos** usados pelo app — `build/NotificationPermissions`, `build/NotificationsHandler` e `build/scheduleNotificationAsync` — sob demanda e dentro de `try/catch`; se algum não estiver disponível, o status vira `unavailable` e o app segue com banner e voz.
- **Motivo:** o `import` estático do pacote lançava `Cannot find native module 'ExpoTopicSubscriptionModule'` e derrubava o layout raiz inteiro (as rotas apareciam sem default export). Mesmo capturado, o erro virava tela vermelha do LogBox ao ativar os alertas. Os submódulos não tocam o módulo ausente: o bundle gerado não contém mais a string `ExpoTopicSubscriptionModule` e as **notificações locais passam a funcionar no Expo Go** (o que o próprio Expo Go avisa ser possível).
- **Alternativa descartada:** exigir um development build só para notificações, o que contraria o requisito de rodar no Expo Go.

### D24. Picos de densidade em vez de DBSCAN puro (anti-corrente)
- **Problema:** o DBSCAN puro conectava acidentes vizinhos por densidade-alcançável. Numa rodovia movimentada, cada acidente tem vizinhos a menos de 300 m, então a rodovia inteira virava **um** hotspot: `BR-101/PE` tinha **2.709 acidentes em 87 km** (km 1–88) e o marcador aparecia no centroide, no meio de Recife, sem relação com a concentração real. Os cortes de nível (p50/p80/p95) ficavam enviesados por esses mega-clusters.
- **Decisão:** manter a regra da missão ("mais de 5 acidentes num raio de 300 m") e trocar apenas a *seleção* dos trechos: candidatos = acidentes com ≥ 5 acidentes no raio; seleção gulosa por densidade com supressão de sobreposição (um pico é aceito só se nenhum pico aceito estiver a menos de 300 m). Cada pico vira um trecho com os acidentes a até 300 m dele.
- **Resultado:** `BR-101/PE` passou de 2.709 → 184 acidentes no trecho mais denso; o total de hotspots ficou em 3.165 (2.546 antes) e a extensão de km de um trecho desceu de até 840 km para mediana de 0,7 km. Os picos são aceitos com no mínimo 600 m de distância entre si, para que os círculos dos trechos não se sobreponham no mapa.
- **Km do trecho:** a coordenada da PRF é georreferenciada ao trecho (não ao GPS do acidente) e o `km` reportado diverge dentro do mesmo ponto (a BR-116/BA tem numeração reiniciada). Por isso `km_min`/`km_max` passam a ser os percentis 10–90 do grupo dominante de km (± 1 km do km mais frequente), com `km_mediana` como referência, e o app mostra `km ~X` quando a faixa é larga demais.
- **Alternativas descartadas:** reduzir o `eps` do DBSCAN (fragmentava trechos densos legítimos e perdiachains inteiros); atribuição exclusiva de cada acidente a um pico (uma corrente uniforme de acidentes ficava com 3 acidentes por trecho e sumia do mapa).

### D22. Mapa com Leaflet/OpenStreetMap em WebView
- **Decisão:** substituir `react-native-maps` por `react-native-webview` com Leaflet 1.9.4 e tiles do OpenStreetMap. O JS/CSS do Leaflet é gerado por `scripts/generate-leaflet-assets.js` e embutido no bundle; os marcadores e o círculo do hotspot são sincronizados por mensagens entre o app e o WebView.
- **Motivo:** o Google Maps nativo não é mais suportado no Expo Go (a área do mapa ficava em branco). WebView/Leaflet funciona em Android e iOS no Expo Go, sem chave de API, e mantém o mapa alinhado à fonte OSM já usada no enriquecimento.
- **Limitação:** os tiles do OSM exigem internet; os dados dos hotspots continuam offline. Para uso em escala, trocar por um provedor de tiles próprio.
- **Alternativa descartada:** `expo-maps` (exige development build e não roda no Expo Go) e build nativo com chave do Google Maps (fora do escopo).

### D23. “Mostrar no mapa” a partir de “Perto de mim”
- **Decisão:** o detalhe de um hotspot aberto pela aba “Perto de mim” tem o botão **Mostrar no mapa do RiskRadar**. Ele fecha a pilha de detalhes e navega para a aba Mapa com `hotspotId` e um `focusAt` (nonce), que centraliza o ponto, seleciona o card e desenha o círculo do hotspot. O marcador é incluído mesmo se os filtros atuais excluírem o nível.
- **Motivo:** mantém o usuário no app e evita depender de um app de mapas externo; o nonce permite repetir a ação para o mesmo hotspot.
- **Alternativa descartada:** botão “Ver no mapa” em cada card da lista (duplicaria a ação e aumentaria o ruído visual).

### D25. Incidentes em tempo real com TomTom Orbis v2
- **Decisão:** usar o endpoint `GET https://api.tomtom.com/maps/orbis/traffic/incidents/details` (`apiVersion=2`), com a chave no header `TomTom-Api-Key` e o parâmetro `Attributes` enxuto. A chave vem de `EXPO_PUBLIC_TOMTOM_API_KEY` no `app/.env`, por ser o caminho que funciona no Expo Go sem servidor.
- **Motivo:** é o dado de trânsito com latência de minutos que faltava ao histórico da PRF; o endpoint devolve `id`, geometria (ponto ou linha), `roadNumbers`, `from/to`, `lengthInMeters`, `lastReportTime` e atraso, o suficiente para mapa, lista e alertas.
- **Categorias:** buscar `accident`, `roadClosed`, `brokenDownVehicle`, `jam` e `roadWorks`; alertar somente `accident` e `roadClosed` para não interromper o usuário por congestionamento ou obra. No Brasil, o feed do TomTom costuma trazer só `roadClosed`, `jam` e `roadWorks`; `jam` é o "trânsito parado".
- **Cota e bbox:** o plano free de Incident Details tem **2.500 requisições/mês** e a bbox máxima é de **10.000 km²**. O app conta as chamadas no aparelho (chave `AAAA-MM`), bloqueia ao atingir o limite, mantém o último cache e pede para aproximar o mapa quando a área visível não cabe. As consultas são limitadas ao **Nordeste** (ver D27).
- **Atualização:** cache por bbox com TTL igual ao intervalo escolhido (5/10/15/20 min, padrão 15), polling apenas com `AppState === 'active'`, debounce de 1,2 s ao mover o mapa e consulta separada de 30 km ao redor do usuário para lista e alertas.
- **Alertas:** mesmas regras de primeiro plano dos hotspots, com cooldown de 30 min por incidente e 30 s global; o estado é persistido e podado após 7 dias.
- **Atribuição:** “Incidentes: © TomTom” na lista, no card e nos banners; o crédito do mapa (Leaflet/OpenStreetMap e TomTom) fica na tela "Sobre", sem o controle de atribuição sobre o mapa.
- **Idioma:** enviar `Accept-Language: pt-PT`. A API Orbis v2 recusa `pt-BR` com **HTTP 406** (“Service doesn't support language(s) listed in Accept-Language header”); `pt-PT` é aceito e mantém as descrições em português.
- **Alternativas descartadas:** chamar a API a cada minuto (estouraria a cota em menos de dois dias); consultar o Nordeste inteiro numa bbox (acima do limite); proxy próprio nesta fase (mais seguro, mas exigiria hospedar um serviço — o cliente fica pronto para ser trocado depois).

### D26. Camada de incidentes no Leaflet e navegação para o mapa
- **Decisão:** desenhar os incidentes numa `L.layerGroup` separada da camada de hotspots, com círculo para geometria de ponto e polilinha para trecho de via; o clique envia `selectIncident` ao app, que abre um card próprio (categoria, via, trecho, extensão, atraso, reporte e atribuição). A lista “Acidentes agora” navega para a aba Mapa com `incidentId` e um `focusAt`, do mesmo jeito que o hotspot. A legenda do mapa distingue acidente (vermelho), interdição (laranja) e veículo parado (azul-acinzentado).
- **Motivo:** separar as camadas permite ligar/desligar os acidentes sem reconstruir o mapa e mantém os hotspots históricos como âncora visual; o id do incidente no parâmetro permite abrir o item exato vindo da lista.
- **Limitação:** os dados do TomTom mudam de id com o tempo; se o incidente sair da resposta antes do toque, o card não abre e a lista é atualizada na próxima consulta.
- **Alternativa descartada:** misturar incidentes e hotspots num único array (perderia cor, seleção e atribuição independentes).

### D27. Consultas do TomTom restritas ao Nordeste
- **Decisão:** manter uma bbox de cobertura `TOMTOM_COVERAGE_BOUNDS` (`lat -18,5..-1,0`, `lon -48,9..-34,7`) e recortar toda consulta nela, tanto a área visível do mapa quanto o raio de 30 km ao redor do usuário. Quando a área visível ou a posição está totalmente fora da região, o app **não faz requisição**: limpa a camada e mostra “Acidentes só no Nordeste”. O cliente também recusa bbox sem interseção como segunda barreira.
- **Motivo:** com o plano gratuito de 2.500 consultas/mês, um usuário que visita São Paulo ou outra região gastaria cota com dados que não são o foco do app. Recortar em vez de apenas bloquear permite continuar vendo o pedaço do Nordeste quando a tela cruza o limite.
- **Consequência:** a área clicável/consultada pode ser menor que a tela perto das bordas e o cache é gravado com a bbox recortada; não há consulta incremental fora da região.
- **Alternativa descartada:** bloquear só pelo centro do mapa (perderia a parte visível do Nordeste quando a tela está na divisa) e restringir por estado (exigiria polígonos e ficaria mais difícil de explicar).

## Fase RENAEST — fonte complementar

### D-RENAEST-01. ZIP usado: o mais recente do portal, não a URL recebida
- **Decisão:** usar `renaest_dabertos_20260912.zip` (publicação 2026-09-12, `Last-Modified` 2026-10-09 no portal, 529.020.946 bytes, 504,5 MiB), baixado em 2026-11-19. A URL originalmente fornecida apontava para um recurso anterior; o portal publicava um ZIP mais novo.
- **Motivo:** o objetivo é medir a fonte mais atual disponível. O nome do arquivo e o `Last-Modified` foram registrados para que o estudo seja reproduzível.
- **Alternativa descartada:** usar o recurso da URL original, mais antigo e sem o mês de referência mais recente.

### D-RENAEST-02. Nomes reais, encoding e delimitador
- **Decisão:** ler os membros `Acidentes_DadosAbertos_*.csv` (tabela lógica `sinistros`), `Vitimas_DadosAbertos_*.csv`, `Localidade_DadosAbertos_*.csv` e `TipoVeiculo_DadosAbertos_*.csv`, em `utf-8-sig` e delimitador `;`. A chave `num_acidente` é única em `Sinistros` e se repete uma vez por pessoa em `Vitimas`.
- **Motivo:** os nomes foram lidos do ZIP real, não presumidos. `TipoVeiculo` não é necessário para o recorte por sinistro e ficou fora da camada.
- **Verificação:** `docs/RENAEST_ESTRUTURA.md` é gerado por `inspect.py` a partir do ZIP.

### D-RENAEST-03. Cache em blocos, fora do Git
- **Decisão:** ler o CSV de ~2,7 GB em blocos de 500 mil linhas, filtrar as 9 UFs do NE e gravar um pickle compacto por UF em `pipeline/data/cache/renaest/` (ignorado pelo Git). O ZIP e os caches nunca são commitados.
- **Motivo:** evitar carregar 2,7 GB em memória e permitir reexecutar métricas/clusters sem reler o ZIP.

### D-RENAEST-04. Coordenada válida, zero-sentinela e suspeitas
- **Decisão:** coordenada válida = latitude/longitude numéricas, diferentes de `(0, 0)`, dentro do retângulo do Brasil e do retângulo aproximado da UF. Suspeita = par `(lat, lng)` repetido ≥ 20 vezes no conjunto ou dominante (> 50%) dentro do município.
- **Motivo:** PB e BA têm 100% de valores numéricos, mas a maioria é `(0, 0)`; tratar zero como válido inflaria a cobertura. Os retângulos das UFs são generosos de propósito: servem para detectar coordenada trocada/fora do estado, não para substituir a malha do IBGE.
- **Resultado:** 55,75% dos registros do NE têm coordenada numérica, mas só 10,60% têm coordenada válida e não suspeita. PE, MA, CE e SE têm 0% de latitude numérica; PI 45,06% válida, AL 35,21%, RN 14,24%, BA 8,74%.

### D-RENAEST-05. `via_tipo` e exclusão de federais
- **Decisão:** derivar `via_tipo` de `tp_rodovia`: `ESTADUAL`→`estadual`, `FEDERAL`→`federal`, `MUNICIPAL` com logradouro urbano (RUA/AV/TRAVESSA/ALAMEDA/PRACA)→`urbana`, demais `MUNICIPAL`→`municipal`, ausente→`nao_informado`. Excluir `federal` da camada complementar.
- **Motivo:** evitar duplicar a camada PRF. A regra é simples e auditável; não tenta inferir via federal quando `tp_rodovia` está ausente.
- **Limitação:** PE, PI, RN e SE têm `tp_rodovia` ausente em 100% dos registros. Em PI e RN, que têm coordenada útil, a camada pode conter trechos federais que a PRF também cobre.

### D-RENAEST-06. Critérios de veredito
- **Decisão:** `viavel` = 3/3 critérios; `parcial` = 2/3; `inviavel` = 0–1/3. Critérios: ≥ 3 anos completos recentes com envio, ≥ 30% de coordenadas válidas e não suspeitas nos anos recentes e ≥ 3.000 registros válidos recentes. Limiares em `renaest/config.py`.
- **Resultado:** PI e AL viáveis; RN e BA parciais; MA, CE, PB, PE e SE inviáveis.
- **Motivo:** critérios explícitos e configuráveis, sem misturar os cortes de nível da PRF.

### D-RENAEST-07. DBSCAN por (UF, município) e parâmetros
- **Decisão:** DBSCAN com haversine e `ball_tree`, executado separadamente por `(uf, codigo_ibge)`, com `eps=150 m` e `min_samples=5`. Foram comparados 100/150/300 m × 3/5. Os níveis usam pesos 1/4/13 e percentis 50/80/95 calculados **somente** entre hotspots RENAEST.
- **Motivo:** com 150/5 a camada tem 1.823 hotspots e 31,27% de cobertura média; 100/5 fragmenta (1.766 hotspots, 19,53%) e 300/5 funde demais (1.268 hotspots, 54,12%). A estabilidade ano a ano é medida em `docs/renaest_metricas/cluster_estabilidade.csv`.
- **Limitação:** a estabilidade média é baixa (23,82% em 150/5), o que é esperado em vias urbanas com poucos anos e cobertura irregular; o hotspot anual não é um ativo permanente.

### D-RENAEST-08. Recife: validação só de volume, não espacial
- **Decisão:** baixar os CSVs de 2022–2024 da CTTU (`dados.recife.pe.gov.br`) e comparar apenas o volume anual do município do Recife (IBGE 2611606) com o RENAEST. Não foi feita validação espacial.
- **Motivo:** os CSVs de 2018–2024 têm endereço textual, mas não latitude/longitude; as definições também diferem (chamados administrativos × sinistros estatísticos). O resultado é descritivo: 2.159 vs 2.669 (2022), 3.870 vs 4.032 (2023) e 2.883 vs 5.315 (2024).
- **Alternativa descartada:** geocodificar endereços com um serviço externo, o que introduziria erro não medido e não seria reprodutível com os dados do repositório.

### D-RENAEST-09. Camada separada, validada e sem PII
- **Decisão:** gerar `pipeline/data/processed/hotspots_renaest.json` com schema próprio (`fonte="renaest"`, `codigo_ibge`, `via_tipo`, sem `br`/`km`), validado com `jsonschema` e falhando fechado. Incluir somente UFs viáveis/parciais; UFs parciais recebem `quality_flag="parcial"`.
- **Motivo:** a camada não deve ser confundida com a PRF nem copiada para o app sem decisão de produto. Nenhum identificador de vítima (`num_acidente`, `faixa_idade`, `genero`) é exportado.
- **Resultado:** 1.454 hotspots (PI 938, BA 220, AL 173, RN 123), 343 com `quality_flag="parcial"`, 0,63 MB.

### D-RENAEST-10. Caminhos absolutos a partir da raiz do repositório
- **Decisão:** `config.py` resolve `PROJECT_ROOT`, `DATA_ROOT` e `DOCS_ROOT` a partir do próprio arquivo. ZIP/cache ficam em `pipeline/data/`; CSVs, PNGs e relatórios em `docs/`.
- **Motivo:** o estudo precisa rodar igual a partir da raiz ou de `pipeline/`, sem depender do diretório atual.
