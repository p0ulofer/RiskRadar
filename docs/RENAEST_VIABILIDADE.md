# Viabilidade do RENAEST como segunda fonte do RiskRadar

Estudo reprodutível sobre vias **não federais** (estaduais, municipais e urbanas) no Nordeste. A camada da PRF não foi alterada.

- ZIP utilizado: `renaest_dabertos_20260912.zip` (publicação 2026-09-12; baixado em 2026-11-19)
- Tamanho do ZIP: 504.5 MiB
- Período coberto no recorte: 2018–2026
- Registros na tabela de sinistros: 8.659.572 no Brasil; 747.598 no Nordeste.
- Parâmetro recomendado de clusterização: **eps=150 m, min_samples=5**

## 1. Metodologia

1. O ZIP oficial foi baixado do portal de Dados Abertos do Ministério dos Transportes e lido sem extração manual; encoding, delimitador e cabeçalhos foram detectados dos arquivos reais (`docs/RENAEST_ESTRUTURA.md`).
2. `Sinistros` (publicado como `Acidentes_DadosAbertos_*.csv`) foi filtrado para as 9 UFs do Nordeste em blocos, sem carregar os ~2,7 GB em memória. `Vitimas` foi agregada por `num_acidente`.
3. Coordenada válida = latitude/longitude numéricas, dentro do retângulo do Brasil e do retângulo aproximado da UF. Coordenada suspeita = par (lat, lng) repetido ≥ 20 vezes ou dominante (> 50%) dentro do município (centroide/valor padrão).
4. Hotspots: DBSCAN com métrica haversine e `ball_tree`, executado **separadamente por (UF, município)**, apenas com coordenadas válidas, não suspeitas e de vias não federais. O score usa os mesmos pesos da PRF (1/4/13), mas os cortes de nível são percentis calculados somente entre os hotspots RENAEST.
5. Veredito por UF conforme `pipeline/riskradar_pipeline/renaest/config.py`.

## 2. Cobertura de coordenadas por UF

| UF | Sinistros | % numérica | % válida (Brasil+UF) | Suspeitas | % suspeitas entre válidas | % válida e não suspeita |
|---|---|---|---|---|---|---|
| MA | 19.118 | 0,00 | 0,00 | 0 | 0,00 | 0,00 |
| PI | 89.999 | 55,77 | 45,06 | 7.912 | 19,51 | 36,27 |
| CE | 114.376 | 0,00 | 0,00 | 0 | 0,00 | 0,00 |
| RN | 28.059 | 14,77 | 14,24 | 14 | 0,35 | 14,20 |
| PB | 18.880 | 100,00 | 0,00 | 0 | 0,00 | 0,00 |
| PE | 115.415 | 0,00 | 0,00 | 0 | 0,00 | 0,00 |
| AL | 14.489 | 35,43 | 35,21 | 13 | 0,25 | 35,12 |
| SE | 8.801 | 0,00 | 0,00 | 0 | 0,00 | 0,00 |
| BA | 338.461 | 100,00 | 8,74 | 2.060 | 6,96 | 8,13 |

**Atenção ao zero-sentinela:** em PB e BA a latitude/longitude são numéricas em 100% dos registros, mas a maioria é `(0, 0)`. O zero é tratado como ausência, não como coordenada válida. Por isso a coluna `% numérica` não deve ser lida como cobertura útil.

**Pernambuco:** 115.415 registros, 0,00% com latitude/longitude numéricas, 0,00% válidas e 0,00% válidas e não suspeitas. Além disso, `tp_rodovia` está ausente em 100% dos registros de PE; não é possível separar via federal de não federal nessa UF.

![Cobertura de coordenadas](renaest_metricas/cobertura_coordenadas_por_uf.png)

## 3. Série anual e completude

| uf | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| AL | 416 | 417 | 342 | 2240 | 2568 | 3569 | 3517 | 1420 | nan |
| BA | 48684 | 43543 | 30773 | 41190 | 48914 | 55866 | 49818 | 17626 | 2047 |
| CE | 21931 | 18901 | 11518 | 9284 | 9846 | 11534 | 12350 | 13159 | 5853 |
| MA | 527 | 665 | 760 | 6240 | 7059 | 3867 | nan | nan | nan |
| PB | 2298 | 1855 | 1881 | 1920 | 2302 | 2433 | 2975 | 2645 | 571 |
| PE | 19026 | 17027 | 11220 | 8924 | 10965 | 20597 | 13988 | 9632 | 4036 |
| PI | 15868 | 12763 | 3977 | 9032 | 11292 | 8013 | 11166 | 13702 | 4186 |
| RN | 7156 | 6769 | 5784 | 5643 | 2707 | nan | nan | nan | nan |
| SE | 1063 | 899 | 791 | 510 | 560 | 1372 | 1463 | 1575 | 568 |

Detalhe por UF/ano das UFs que entram na camada (a tabela completa, com todas as 9 UFs, está em `docs/renaest_metricas/metricas_por_uf_ano.csv`):

| UF | Ano | Sinistros | Com óbito | % coord. válida | % coord. útil | % via_tipo preenchido | % tipo preenchido | % fase preenchida | Municípios |
|---|---|---|---|---|---|---|---|---|---|
| PI | 2018 | 15.868 | 617 | 0,00 | 0,00 | 0,00 | 0,00 | 99,72 | 221 |
| PI | 2019 | 12.763 | 555 | 0,00 | 0,00 | 0,00 | 0,00 | 99,77 | 215 |
| PI | 2020 | 3.977 | 12 | 0,00 | 0,00 | 0,00 | 0,00 | 99,77 | 152 |
| PI | 2021 | 9.032 | 502 | 21,48 | 17,67 | 0,00 | 0,00 | 99,67 | 220 |
| PI | 2022 | 11.292 | 462 | 97,79 | 73,86 | 0,00 | 0,00 | 99,59 | 224 |
| PI | 2023 | 8.013 | 310 | 73,68 | 55,12 | 0,00 | 15,87 | 99,78 | 209 |
| PI | 2024 | 11.166 | 262 | 68,40 | 54,44 | 0,00 | 53,63 | 99,87 | 213 |
| PI | 2025 | 13.702 | 394 | 80,40 | 69,62 | 0,00 | 95,83 | 100,00 | 222 |
| PI | 2026 | 4.186 | 0 | 72,00 | 63,86 | 0,00 | 99,83 | 100,00 | 188 |
| RN | 2018 | 7.156 | 581 | 0,00 | 0,00 | 0,00 | 97,15 | 97,69 | 141 |
| RN | 2019 | 6.769 | 506 | 0,00 | 0,00 | 0,00 | 95,21 | 97,58 | 143 |
| RN | 2020 | 5.784 | 520 | 0,00 | 0,00 | 0,00 | 96,39 | 98,06 | 136 |
| RN | 2021 | 5.643 | 484 | 31,07 | 30,96 | 0,00 | 94,81 | 100,00 | 145 |
| RN | 2022 | 2.707 | 153 | 82,90 | 82,60 | 0,00 | 98,26 | 100,00 | 115 |
| AL | 2018 | 416 | 401 | 0,00 | 0,00 | 0,00 | 89,66 | 98,56 | 90 |
| AL | 2019 | 417 | 398 | 0,00 | 0,00 | 0,00 | 93,05 | 98,32 | 79 |
| AL | 2020 | 342 | 330 | 0,00 | 0,00 | 10,23 | 88,30 | 98,54 | 82 |
| AL | 2021 | 2.240 | 550 | 0,00 | 0,00 | 89,78 | 97,72 | 99,20 | 92 |
| AL | 2022 | 2.568 | 593 | 0,16 | 0,16 | 85,67 | 96,46 | 98,60 | 95 |
| AL | 2023 | 3.569 | 587 | 54,97 | 54,86 | 89,58 | 96,78 | 99,78 | 92 |
| AL | 2024 | 3.517 | 725 | 67,42 | 67,27 | 87,94 | 93,60 | 99,89 | 94 |
| AL | 2025 | 1.420 | 381 | 53,80 | 53,52 | 79,37 | 90,35 | 99,93 | 95 |
| BA | 2018 | 48.684 | 2.860 | 0,00 | 0,00 | 32,02 | 25,06 | 100,00 | 395 |
| BA | 2019 | 43.543 | 2.675 | 0,00 | 0,00 | 32,70 | 24,71 | 100,00 | 388 |
| BA | 2020 | 30.773 | 2.282 | 0,00 | 0,00 | 32,36 | 26,50 | 90,61 | 376 |
| BA | 2021 | 41.190 | 3.294 | 0,00 | 0,00 | 44,25 | 13,95 | 67,14 | 372 |
| BA | 2022 | 48.914 | 1.694 | 10,33 | 9,51 | 75,51 | 23,98 | 33,49 | 409 |
| BA | 2023 | 55.866 | 1.416 | 25,46 | 23,04 | 82,34 | 14,22 | 32,98 | 409 |
| BA | 2024 | 49.818 | 1.762 | 5,60 | 5,10 | 78,17 | 4,34 | 7,67 | 407 |
| BA | 2025 | 17.626 | 254 | 31,37 | 31,03 | 99,94 | 34,11 | 52,68 | 386 |
| BA | 2026 | 2.047 | 86 | 97,31 | 97,31 | 98,29 | 85,88 | 99,80 | 145 |

A tabela completa (inclui óbitos, campos preenchidos, municípios e gravidade) está em `docs/renaest_metricas/metricas_por_uf_ano.csv`.

**Sinal de subnotificação em anos antigos:** quase todos os registros são fatais em MA/2018 (100,00%), MA/2019 (99,70%), MA/2020 (99,87%), AL/2018 (96,39%), AL/2019 (95,44%), AL/2020 (96,49%). Isso sugere que apenas acidentes com morte eram enviados nesses anos; a série dessas UFs não é comparável com a dos anos recentes.

**Série encerrada antes de 2026:** MA até 2023, RN até 2022. O veredito usa os últimos anos completos disponíveis, mas a camada não tem dados no ano corrente para essas UFs.

![Volume anual](renaest_metricas/sinistros_por_ano_por_uf.png)

![Coordenadas por ano](renaest_metricas/coordenadas_por_ano_por_uf.png)

### Anos com queda abrupta de envio

Queda = volume do ano abaixo de 35% da mediana dos até 3 anos anteriores.

| uf | ano | n_sinistros | mediana_3_anos_anteriores |
|---|---|---|---|
| PI | 2020 | 3.977 | 14315,50 |

## 4. Tipo de via e campo não informado

Distribuição agregada de `tp_rodovia` no período (a tabela por UF/ano está em `docs/renaest_metricas/distribuicao_tp_rodovia.csv`):

| uf | (nao_informado) | ESTADUAL | FEDERAL | MUNICIPAL |
|---|---|---|---|---|
| AL | 19,50 | 33,43 | 1,66 | 45,41 |
| BA | 41,05 | 8,66 | 12,05 | 38,24 |
| CE | 35,70 | 17,33 | 0,12 | 46,85 |
| MA | 14,16 | 9,11 | 11,91 | 64,82 |
| PB | 55,75 | 11,17 | 3,39 | 29,69 |
| PE | 100,00 | 0,00 | 0,00 | 0,00 |
| PI | 100,00 | 0,00 | 0,00 | 0,00 |
| RN | 100,00 | 0,00 | 0,00 | 0,00 |
| SE | 100,00 | 0,00 | 0,00 | 0,00 |


Média do % não informado (inclui `NAO INFORMADO` e `DESCONHECIDO`):

| Campo | AL | BA | CE | MA | PB | PE | PI | RN | SE |
|---|---|---|---|---|---|---|---|---|---|
| fase_dia | 0,90 | 35,07 | 0,08 | 0,33 | 3,66 | 36,97 | 0,20 | 1,33 | 0,05 |
| tipo_sinistro | 6,76 | 71,92 | 4,71 | 6,35 | 20,95 | 97,66 | 70,54 | 3,64 | 1,25 |
| tp_rodovia | 44,68 | 36,05 | 22,22 | 51,78 | 55,86 | 100,00 | 100,00 | 100,00 | 100,00 |
| via_tipo | 44,68 | 36,05 | 22,22 | 51,78 | 55,86 | 100,00 | 100,00 | 100,00 | 100,00 |

## 5. Cobertura municipal e gravidade

| UF | Anos | % gravidade utilizável | % com óbito | % coord. útil (3 anos recentes) |
|---|---|---|---|---|
| MA | 6 | 100,00 | 22,43 | 0,00 |
| PI | 9 | 100,00 | 3,46 | 60,93 |
| CE | 9 | 100,00 | 5,10 | 0,00 |
| RN | 5 | 100,00 | 8,00 | 28,18 |
| PB | 9 | 100,00 | 31,11 | 0,00 |
| PE | 9 | 100,00 | 9,80 | 0,00 |
| AL | 8 | 100,00 | 27,37 | 59,77 |
| SE | 9 | 100,00 | 6,75 | 0,00 |
| BA | 9 | 100,00 | 4,82 | 16,94 |


A cobertura municipal detalhada (uma linha por UF/ano/município) está em `docs/renaest_metricas/cobertura_municipal.csv`. O nº de municípios com registro e a concentração no maior município estão em `metricas_por_uf_ano.csv` e `resumo_por_uf.csv`.

### Relação Sinistros × Vitimas

| UF | Sinistros | % com vínculo | Óbitos (Sinistros) | Óbitos (Vitimas) | Acidentes com divergência |
|---|---|---|---|---|---|
| MA | 19.118 | 100,00 | 4.419 | 4.419 | 0 |
| PI | 89.999 | 100,00 | 3.187 | 3.187 | 0 |
| CE | 114.376 | 100,00 | 6.285 | 6.285 | 0 |
| RN | 28.059 | 100,00 | 2.287 | 2.287 | 0 |
| PB | 18.880 | 100,00 | 6.120 | 6.120 | 0 |
| PE | 115.415 | 100,00 | 12.253 | 12.253 | 0 |
| AL | 14.489 | 100,00 | 4.287 | 4.287 | 0 |
| SE | 8.801 | 100,00 | 598 | 598 | 0 |
| BA | 338.461 | 100,00 | 17.549 | 17.549 | 0 |


A coluna de gravidade utilizável mede consistência interna: `qtde_obitos` e `qtde_feridosilesos` preenchidos, contagens não negativas e `qtde_acid_com_obitos` coerente com `qtde_obitos > 0`. Ela não prova que o Detran contou todas as vítimas. Em BA, todos os registros com coordenada útil e via não federal têm `qtde_obitos = 0`; os 280 óbitos geocodificados da UF estão em registros classificados como federais e foram excluídos da camada. Por isso os hotspots da BA não têm mortos e seus níveis não são comparáveis aos de PI/AL/RN.

## 6. Clusterização

Para cada UF e ano, o DBSCAN foi executado por município. A tabela abaixo resume todas as combinações (soma dos hotspots de todos os anos).

| eps (m) | min_samples | Hotspots | Sinistros em hotspots | % médio dentro |
|---|---|---|---|---|
| 100 | 3 | 4.333 | 25.123 | 37,70 |
| 100 | 5 | 1.766 | 15.766 | 19,53 |
| 150 | 3 | 3.977 | 30.469 | 48,40 |
| 150 | 5 | 1.823 | 22.058 | 31,27 |
| 300 | 3 | 2.570 | 38.036 | 67,13 |
| 300 | 5 | 1.268 | 32.542 | 54,12 |


Estabilidade (hotspot do ano com correspondente a ≤ 300 m no ano anterior e no mesmo município):

| eps (m) | min_samples | % estável médio | Comparações |
|---|---|---|---|
| 100 | 3 | 30,05 | 20 |
| 100 | 5 | 26,33 | 20 |
| 150 | 3 | 30,41 | 20 |
| 150 | 5 | 23,82 | 20 |
| 300 | 3 | 17,61 | 20 |
| 300 | 5 | 19,11 | 20 |


**Recomendação:** `eps=150 m` e `min_samples=5`. Essa combinação gera 1.823 hotspots e cobre 22.058 sinistros (31,27% em média por UF/ano). Com 100 m/5 o total cai para 1.766 hotspots e 19,53% de cobertura média; com 300 m/5 sobem para 54,12% de cobertura, mas os hotspots caem para 1.268 e a estabilidade ano a ano piora. O mínimo de 5 reduz agrupamentos de 3–4 sinistros, frágeis para alerta. A justificativa numérica está nas tabelas acima e em `docs/renaest_metricas/cluster_estabilidade.csv`.

![Hotspots por UF](renaest_metricas/hotspots_por_uf.png)

## 7. Veredito por UF

| UF | Veredito | Critérios | Anos recentes com envio | % coord. útil recente | Registros válidos recentes |
|---|---|---|---|---|---|
| MA | inviavel | 1/3 | 3 | 0,00 | 0 |
| PI | viavel | 3/3 | 3 | 60,93 | 20.035 |
| CE | inviavel | 1/3 | 3 | 0,00 | 0 |
| RN | parcial | 2/3 | 3 | 28,18 | 3.983 |
| PB | inviavel | 1/3 | 3 | 0,00 | 0 |
| PE | inviavel | 1/3 | 3 | 0,00 | 0 |
| AL | viavel | 3/3 | 3 | 59,77 | 5.084 |
| SE | inviavel | 1/3 | 3 | 0,00 | 0 |
| BA | parcial | 2/3 | 3 | 16,94 | 20.885 |


Justificativas numéricas:

- **MA** (inviavel): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 0,00% de coordenadas válidas e não suspeitas (critério: >= 30%); 0 registros válidos nos anos recentes (critério: >= 3000).
- **PI** (viavel): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 60,93% de coordenadas válidas e não suspeitas (critério: >= 30%); 20.035 registros válidos nos anos recentes (critério: >= 3000).
- **CE** (inviavel): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 0,00% de coordenadas válidas e não suspeitas (critério: >= 30%); 0 registros válidos nos anos recentes (critério: >= 3000).
- **RN** (parcial): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 28,18% de coordenadas válidas e não suspeitas (critério: >= 30%); 3.983 registros válidos nos anos recentes (critério: >= 3000).
- **PB** (inviavel): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 0,00% de coordenadas válidas e não suspeitas (critério: >= 30%); 0 registros válidos nos anos recentes (critério: >= 3000).
- **PE** (inviavel): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 0,00% de coordenadas válidas e não suspeitas (critério: >= 30%); 0 registros válidos nos anos recentes (critério: >= 3000).
- **AL** (viavel): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 59,77% de coordenadas válidas e não suspeitas (critério: >= 30%); 5.084 registros válidos nos anos recentes (critério: >= 3000).
- **SE** (inviavel): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 0,00% de coordenadas válidas e não suspeitas (critério: >= 30%); 0 registros válidos nos anos recentes (critério: >= 3000).
- **BA** (parcial): 3 ano(s) completo(s) recente(s) com envio (critério: >= 3); 16,94% de coordenadas válidas e não suspeitas (critério: >= 30%); 20.885 registros válidos nos anos recentes (critério: >= 3000).

## 8. Camada `hotspots_renaest.json`

| UF | Hotspots | Sinistros em hotspots |
|---|---|---|
| AL | 173 | 2.697 |
| BA | 220 | 7.226 |
| PI | 938 | 24.568 |
| RN | 123 | 1.921 |


Total: 1.454 hotspots. Níveis: baixo 725 · medio 438 · alto 217 · critico 74. `quality_flag`: ok 1.111 · parcial 343.

Via predominante nos hotspots: nao_informado 1.061 · urbana 314 · estadual 51 · municipal 28. O arquivo está em `pipeline/data/processed/hotspots_renaest.json` e **não** foi copiado para o app. Somente UFs viáveis/parciais entram; UFs parciais recebem `quality_flag = "parcial"`.

## 9. Limitações e o que não foi possível verificar

- **Não cobre rodovias federais**, por definição do portal. Registros com `tp_rodovia = FEDERAL` existem na base (ver estrutura) e foram excluídos da camada para não duplicar a PRF; a natureza deles não pôde ser confirmada.
- **PI e RN têm `tp_rodovia` ausente em 100% dos registros.** Nesses estados não é possível separar via federal de não federal; a camada inclui esses registros e pode conter trechos que a PRF também cobre. PE e SE também têm 100% de ausência, mas não têm coordenada útil.
- **PE não tem coordenada numérica em nenhum dos 115.415 registros** (0,00% de latitude/longitude); a UF é inviável para mapa, apesar do volume.
- **BA:** os 280 óbitos com coordenada útil estão todos em registros classificados como federais. Entre os registros não federais com coordenada útil, nenhum tem óbito; os hotspots da BA não têm mortos e seus níveis não são comparáveis aos das demais UFs.
- **Séries encerradas:** MA termina em 2023 e RN em 2022. O veredito usa os últimos anos completos, mas não há dados no ano corrente.
- **Anos antigos de MA e AL** têm quase 100% de registros fatais, sinal provável de envio apenas de acidentes com morte; a série antiga não é comparável com a recente.
- A precisão real do geocodificador do Detran não é documentada; a detecção de centroides é heurística (repetição/dominância), não prova de erro.
- Não foi possível medir subnotificação por UF: o denominador (sinistros ocorridos) não é observável. Quedas abruptas são tratadas como sinal de envio incompleto, não como queda real; o ano corrente é excluído desse teste.
- Afirmações de relatórios ONSV/UFPR (ex.: ~55% sem coordenada) foram tratadas como hipóteses e comparadas com o que os dados mostram; não foram usadas como fato. Neste ZIP, 55,75% dos registros do NE têm coordenada numérica, mas apenas 10,60% têm coordenada válida e não suspeita.
- **Recife:** os CSVs de 2018–2024 da CTTU não têm coordenadas, então não foi possível validar hotspots espacialmente; a comparação de volume é descritiva e usa definições diferentes (chamados × sinistros).
- Nenhum identificador de vítima é exportado; a camada usa apenas agregados.

## 10. Validação cruzada com o Recife

A CTTU publica chamados de sinistros de 2015 a 2024. Os arquivos usados (2022–2024) têm endereço textual, mas **não têm latitude/longitude**, então a comparação é só de volume. As definições também são distintas: chamados administrativos da CTTU × sinistros estatísticos do RENAEST. O resultado abaixo não mede acurácia espacial nem prova subnotificação.

| Ano | RENAEST (Recife) | Chamados CTTU | Diferença (%) |
|---|---|---|---|
| 2022 | 2.159 | 2.669 | 23,62 |
| 2023 | 3.870 | 4.032 | 4,19 |
| 2024 | 2.883 | 5.315 | 84,36 |

A queda de 2024 no RENAEST e a diferença de volume reforçam a necessidade de tratar as duas fontes como séries distintas, não como verificação uma da outra. Ver `docs/DECISIONS.md` (D-RENAEST-08).

## 11. Recomendação final

**Usar integralmente em PI, AL e parcialmente em RN, BA; não usar nas demais.** A camada deve continuar separada da PRF, com `meta.fonte = "renaest"`, e ser apresentada no app somente após decisão de produto sobre o nível de cobertura por UF. Para as UFs parciais, exibir o aviso de cobertura e não comparar níveis com os da PRF.

- **PI (viável):** melhor cobertura de coordenadas do NE, mas `tp_rodovia` ausente em 100% dos registros; usar com aviso de que vias federais podem estar presentes.
- **AL (viável):** cobertura de coordenadas e classificação de via suficientes; a série recente é curta (2023–2025).
- **RN (parcial):** 28,18% de coordenadas úteis nos anos recentes, abaixo do critério de 30%, e série encerrada em 2022.
- **BA (parcial):** 16,94% de coordenadas úteis, nenhum óbito nos registros não federais geocodificados e série com queda abrupta em 2026 (ano parcial).
- **PE, CE, MA, PB e SE (inviáveis):** coordenada útil nula ou insuficiente; PE tem 0,00% de coordenada numérica.

Atribuição: dados do **RENAEST / Senatran / Ministério dos Transportes**, licença Domínio Público, obtidos em https://dados.transportes.gov.br/dataset/renaest.

