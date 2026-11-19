# Estrutura real dos arquivos do RENAEST

Gerado automaticamente por `pipeline/riskradar_pipeline/renaest/inspect.py` a partir do ZIP oficial. Nenhum nome de coluna foi presumido.

- Arquivo: `renaest_dabertos_20260912.zip`
- Tamanho do ZIP: 504.5 MiB

## 1. Membros do ZIP

| Membro | Tabela | Bytes descomprimidos | Bytes comprimidos |
|---|---|---:|---:|
| `Acidentes_DadosAbertos_20260912.csv` | sinistros | 2.729.283.757 | 336.291.741 |
| `Localidade_DadosAbertos_20260912.csv` | localidade | 46.478.298 | 9.863.235 |
| `TipoVeiculo_DadosAbertos_20260912.csv` | tipoveiculo | 340.150.717 | 35.666.578 |
| `Vitimas_DadosAbertos_20260912.csv` | vitimas | 1.852.432.295 | 147.198.576 |

Registros na tabela de sinistros: **8.659.572** no Brasil, **747.598** no Nordeste (8.63% do total). Detalhe por UF em `docs/renaest_metricas/totais.csv`.

## 2. Codificação, delimitador e colunas

### `Acidentes_DadosAbertos_20260912.csv` (sinistros)
- Encoding: `utf-8-sig`; delimitador: `';'`; linhas na amostra: 200.000.

| # | Coluna | Tipo inferido |
|---:|---|---|
| 1 | `num_acidente` | numérico |
| 2 | `chv_localidade` | texto |
| 3 | `data_acidente` | data |
| 4 | `uf_acidente` | categórico |
| 5 | `ano_acidente` | numérico |
| 6 | `mes_acidente` | numérico |
| 7 | `mes_ano_acidente` | numérico |
| 8 | `codigo_ibge` | numérico |
| 9 | `dia_semana` | categórico |
| 10 | `fase_dia` | categórico |
| 11 | `tp_acidente` | categórico |
| 12 | `cond_meteorologica` | categórico |
| 13 | `end_acidente` | texto |
| 14 | `num_end_acidente` | numérico |
| 15 | `cep_acidente` | numérico |
| 16 | `bairro_acidente` | texto |
| 17 | `km_via_acidente` | numérico |
| 18 | `latitude_acidente` | numérico |
| 19 | `longitude_acidente` | numérico |
| 20 | `hora_acidente` | numérico |
| 21 | `tp_rodovia` | categórico |
| 22 | `cond_pista` | categórico |
| 23 | `tp_cruzamento` | categórico |
| 24 | `tp_pavimento` | categórico |
| 25 | `tp_curva` | categórico |
| 26 | `lim_velocidade` | categórico |
| 27 | `tp_pista` | categórico |
| 28 | `ind_guardrail` | categórico |
| 29 | `ind_cantcentral` | categórico |
| 30 | `ind_acostamento` | categórico |
| 31 | `qtde_acidente` | numérico |
| 32 | `qtde_acid_com_obitos` | numérico |
| 33 | `qtde_envolvidos` | numérico |
| 34 | `qtde_feridosilesos` | numérico |
| 35 | `qtde_obitos` | numérico |

### `Localidade_DadosAbertos_20260912.csv` (localidade)
- Encoding: `utf-8-sig`; delimitador: `';'`; linhas na amostra: 200.000.

| # | Coluna | Tipo inferido |
|---:|---|---|
| 1 | `chv_localidade` | texto |
| 2 | `ano_referencia` | numérico |
| 3 | `mes_referencia` | numérico |
| 4 | `mes_ano_referencia` | numérico |
| 5 | `regiao` | categórico |
| 6 | `uf` | categórico |
| 7 | `codigo_ibge` | numérico |
| 8 | `municipio` | texto |
| 9 | `regiao_metropolitana` | categórico |
| 10 | `qtde_habitantes` | numérico |
| 11 | `frota_total` | numérico |
| 12 | `frota_circulante` | numérico |

### `TipoVeiculo_DadosAbertos_20260912.csv` (tipoveiculo)
- Encoding: `utf-8-sig`; delimitador: `';'`; linhas na amostra: 200.000.

| # | Coluna | Tipo inferido |
|---:|---|---|
| 1 | `num_acidente` | numérico |
| 2 | `tipo_veiculo` | categórico |
| 3 | `ind_veic_estrangeiro` | categórico |
| 4 | `qtde_veiculos` | numérico |

### `Vitimas_DadosAbertos_20260912.csv` (vitimas)
- Encoding: `utf-8-sig`; delimitador: `';'`; linhas na amostra: 200.000.

| # | Coluna | Tipo inferido |
|---:|---|---|
| 1 | `num_acidente` | numérico |
| 2 | `chv_localidade` | texto |
| 3 | `data_acidente` | data |
| 4 | `uf_acidente` | categórico |
| 5 | `ano_acidente` | numérico |
| 6 | `mes_acidente` | numérico |
| 7 | `mes_ano_acidente` | numérico |
| 8 | `faixa_idade` | categórico |
| 9 | `genero` | categórico |
| 10 | `tp_envolvido` | categórico |
| 11 | `gravidade_lesao` | categórico |
| 12 | `equip_seguranca` | categórico |
| 13 | `ind_motorista` | categórico |
| 14 | `susp_alcool` | categórico |
| 15 | `qtde_envolvidos` | numérico |
| 16 | `qtde_feridosilesos` | numérico |
| 17 | `qtde_obitos` | numérico |

## 3. Valores distintos das colunas categóricas (Nordeste completo)

### `tp_rodovia`

| Valor | Registros | % |
|---|---:|---:|
| `(vazio)` | 438.106 | 58.60% |
| `MUNICIPAL` | 207.589 | 27.77% |
| `ESTADUAL` | 57.833 | 7.74% |
| `FEDERAL` | 44.070 | 5.89% |

Valores **brutos** de `tp_rodovia` na amostra do CSV (primeiras 200.000 linhas, antes da normalização):

| Valor bruto | Registros na amostra | % |
|---|---:|---:|
| `NAO INFORMADO` | 102.217 | 51.11% |
| `MUNICIPAL` | 47.100 | 23.55% |
| `DESCONHECIDO` | 29.286 | 14.64% |
| `ESTADUAL` | 15.015 | 7.51% |
| `FEDERAL` | 6.382 | 3.19% |

### `via_tipo`

| Valor | Registros | % |
|---|---:|---:|
| `nao_informado` | 438.106 | 58.60% |
| `municipal` | 135.292 | 18.10% |
| `urbana` | 72.297 | 9.67% |
| `estadual` | 57.833 | 7.74% |
| `federal` | 44.070 | 5.89% |

### `tipo_sinistro`

| Valor | Registros | % |
|---|---:|---:|
| `(vazio)` | 460.552 | 61.60% |
| `COLISAO` | 132.542 | 17.73% |
| `COLISAO LATERAL` | 21.765 | 2.91% |
| `OUTROS ACIDENTES DE TRANSITO` | 20.369 | 2.72% |
| `ATROPELAMENTO COM PEDESTRE` | 19.962 | 2.67% |
| `COLISAO TRANSVERSAL` | 19.752 | 2.64% |
| `COLISAO TRASEIRA` | 19.384 | 2.59% |
| `CHOQUE` | 16.289 | 2.18% |
| `QUEDA` | 11.312 | 1.51% |
| `COLISAO FRONTAL` | 11.000 | 1.47% |
| `TOMBAMENTO` | 5.304 | 0.71% |
| `CAPOTAMENTO` | 5.178 | 0.69% |
| `ATROPELAMENTO COM ANIMAIS` | 2.421 | 0.32% |
| `ENGAVETAMENTO` | 1.154 | 0.15% |
| `ACIDENTE PESSOAL DE TRANSITO COM PEDESTRE` | 614 | 0.08% |

### `fase_dia`

| Valor | Registros | % |
|---|---:|---:|
| `TARDE` | 185.970 | 24.88% |
| `(vazio)` | 182.397 | 24.40% |
| `MANHA` | 157.473 | 21.06% |
| `NOITE` | 157.164 | 21.02% |
| `MADRUGADA` | 64.594 | 8.64% |

### `cond_pista`

| Valor | Registros | % |
|---|---:|---:|
| `(vazio)` | 664.567 | 88.89% |
| `SECA` | 73.590 | 9.84% |
| `MOLHADA` | 8.314 | 1.11% |
| `COM BURACO` | 404 | 0.05% |
| `ESCORREGADIA` | 286 | 0.04% |
| `OBSTRUIDA` | 237 | 0.03% |
| `COM MATERIAL GRANULADO` | 168 | 0.02% |
| `COM LAMA` | 30 | 0.00% |
| `COM GELO` | 2 | 0.00% |

### `tp_pista`

| Valor | Registros | % |
|---|---:|---:|
| `(vazio)` | 707.244 | 94.60% |
| `SIMPLES  SEM CICLOVIA` | 23.917 | 3.20% |
| `DUPLA  SEM CICLOVIA` | 10.751 | 1.44% |
| `MULTIPLA  SEM CICLOVIA` | 2.710 | 0.36% |
| `SIMPLES  COM CICLOVIA` | 1.845 | 0.25% |
| `DUPLA  COM CICLOVIA` | 641 | 0.09% |
| `MULTIPLA  COM CICLOVIA` | 490 | 0.07% |

### `cond_meteorologica`

| Valor | Registros | % |
|---|---:|---:|
| `(vazio)` | 549.526 | 73.51% |
| `DESCONHECIDAS` | 118.624 | 15.87% |
| `CLARO` | 69.602 | 9.31% |
| `CHUVA` | 4.586 | 0.61% |
| `NUBLADO` | 4.153 | 0.56% |
| `GAROACHUVISCO` | 488 | 0.07% |
| `NEVOEIRO  NEVOA OU FUMACA` | 384 | 0.05% |
| `OUTRAS CONDICOES` | 231 | 0.03% |
| `NEVE` | 3 | 0.00% |
| `VENTOS FORTES` | 1 | 0.00% |

## 4. ``km_via`` — utilidade do campo

- Registros no NE: 747.598; com `km_via > 0`: 49.964 (6.68%).
- Mediana entre os não zeros: 91.0; percentil 99: 8225.0; máximo: 9985.0.

| via_tipo | Registros | com km > 0 | % |
|---|---:|---:|---:|
| `estadual` | 57.833 | 22.607 | 39.09% |
| `federal` | 44.070 | 21.450 | 48.67% |
| `municipal` | 135.292 | 133 | 0.10% |
| `nao_informado` | 438.106 | 5.759 | 1.31% |
| `urbana` | 72.297 | 15 | 0.02% |

## 5. Registros que parecem rodovia federal

- Total com `tp_rodovia = FEDERAL`: 44.070 (5.89% do NE).

| UF | Ano | Registros FEDERAL |
|---|---:|---:|
| AL | 2020 | 11 |
| AL | 2021 | 62 |
| AL | 2022 | 29 |
| AL | 2023 | 39 |
| AL | 2024 | 60 |
| AL | 2025 | 39 |
| BA | 2018 | 1.535 |
| BA | 2019 | 1.277 |
| BA | 2020 | 1.189 |
| BA | 2021 | 2.058 |
| BA | 2022 | 5.893 |
| BA | 2023 | 12.287 |
| BA | 2024 | 5.251 |
| BA | 2025 | 9.270 |
| BA | 2026 | 2.012 |
| CE | 2020 | 1 |
| CE | 2021 | 2 |
| CE | 2022 | 8 |
| CE | 2023 | 10 |
| CE | 2024 | 26 |
| CE | 2025 | 63 |
| CE | 2026 | 32 |
| MA | 2021 | 917 |
| MA | 2022 | 866 |
| MA | 2023 | 493 |
| PB | 2018 | 88 |
| PB | 2019 | 10 |
| PB | 2021 | 5 |
| PB | 2022 | 63 |
| PB | 2023 | 102 |
| PB | 2024 | 164 |
| PB | 2025 | 162 |
| PB | 2026 | 46 |

## 6. Relação entre Sinistros e Vitimas

A chave testada foi `num_acidente` (presente nas duas tabelas). Em `Sinistros` ela é única (1 linha por acidente); em `Vitimas` há uma linha por pessoa envolvida. Os totais agregados são comparados em `docs/renaest_metricas/vitimas_relacao.csv`.

- Duplicatas de `num_acidente` nos acidentes do NE: 0.
- Sem PII: a camada final não exporta `num_acidente`, `faixa_idade`, `genero` nem qualquer identificador de vítima.
