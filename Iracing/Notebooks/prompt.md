
```
Você vai implementar uma POC de validação de construto e calibração de limiares para o motor heurístico do meu projeto de análise de telemetria iRacing (framework Behavior-First). Leia este prompt inteiro antes de começar.

## Contexto do repositório

- Explore o repositório antes de criar qualquer coisa. Localize `config.py` (exporta `TRACK_CONFIGS`, `DATASETS`, `DRIVER_ALIAS`, `resolve_stint_files`, `basic_clean_and_units`, `build_lap_validity_table`, `load_stint`) e o notebook `heuristics_activation_pipeline_v2.ipynb` (conteúdo v3) em `Notebooks/`. Esse notebook é a fonte da verdade para descritores, `DESC_SPEC`, `THRESHOLD_SPEC`, `DRIVING_RULES`, `thresholds_at`, `build_heur_cache`, `build_pair_cache` e `evaluate_rules`. Não reimplemente nada disso de forma divergente — reutilize.
- Os arquivos `.ibt` originais estão preservados. Carregá-los é caro; tudo que for derivado deve ser cacheado em disco.
- Dataset: 6 pilotos (A expert, B intermediário, C/D/E/F amadores; E é controle sem feedback), 2 pistas (`charlotte_roval_2025` = CLT, 18 setores; `summit_point` = SPT, 10 setores), 5 stints por piloto. Comparações encadeadas: B vs. A, C/D/E/F vs. B. Eu sou o piloto B (`Tomaz`).

## Restrições de formato — obrigatórias

- Tudo em Jupyter notebooks (`.ipynb`). NÃO crie arquivos `.py`, exceto se um já existir (`config.py` fica como está). Quero acompanhar o debug célula a célula.
- Código compartilhado vai em um notebook núcleo carregado pelos outros via `%run`. Nada de módulos importáveis novos.
- Toda célula que produz um resultado termina com `print` ou `display` do que produziu (shape, contagens, head). Nenhuma célula silenciosa.
- Cada notebook começa com uma célula markdown dizendo o que ele faz, o que consome, o que produz, e a ordem de execução.
- Não invente dados, não simule telemetria, não crie rótulos sintéticos. Se algo não puder ser executado no seu ambiente, deixe a célula pronta e diga explicitamente o que não rodou.
- Seeds fixas (`np.random.default_rng(20250813)`).
- Português nos markdowns, inglês em nomes de variáveis, colunas e arquivos.

## Estrutura de pastas a criar

```
Notebooks/poc_threshold_validation/
  00_core.ipynb                  # funções compartilhadas + cache de telemetria
  01_gap_closure.ipynb           # lacunas do v3 + decisão de poda
  02_panel_generator.ipynb       # painéis cegos
  03_labeling_tool.ipynb         # instrumento de rotulagem
  04_analysis.ipynb              # concordância, calibração, go/no-go
  README.md                      # o que é a POC, ordem de execução, critério go/no-go
data/poc_threshold_validation/
  cache/                         # interp_cache, pair_cache, df_sector (pickle/parquet)
  panels/                        # PNGs cegos
  blind_map.csv                  # hash -> (track, comparison, stint, sector) — NÃO abrir durante rotulagem
  labels_poc.csv                 # instrumento preenchido
  results/                       # csv + figuras
```
Adicione `data/poc_threshold_validation/blind_map.csv` ao `.gitignore`? Não — versione, mas coloque um aviso no README de que o avaliador não deve abri-lo antes do fim da rotulagem.

## Notebook 00_core.ipynb

1. Importa `config.py`, copia (não reescreve) as definições do notebook v3: `DESC_SPEC`, `DESC_LEGACY`, `THRESHOLD_SPEC`, `thresholds_at`, todas as funções de descritores, `align_lap_by_dist`, `assert_pedal_scale`, `DRIVING_RULES`, `RULE_IDS`, `PARAM_RULES`, `build_heur_cache`, `build_pair_cache`, `evaluate_rules`, `COMPARISONS`, `PLAN`.
2. Constrói `interp_cache` uma vez e persiste em `data/.../cache/interp_cache.pkl`. Nas execuções seguintes, carrega do cache sem tocar nos `.ibt`.
3. Constrói `pair_cache` e `df_sector` no baseline corrigido e persiste.
4. Adiciona também os pares de auto-comparação B vs B (ref `Tomaz/stint_ref`, test `Tomaz/stint_1..5`), com label `"B vs. B (self)"`, no mesmo formato de `pair_cache`. Guarde em `pair_cache_self`.
5. Define `RULE_BEHAVIOR`, o mapeamento regra → item do checklist:
   - BRAKING_POINT_MISMATCH → `brake_point_differs`
   - OVER_BRAKING_PEAK → `over_braking`
   - ENTRY_OVER_SLOW → `entry_too_slow`
   - EXIT_SPEED_LEGACY → `exit_slow_no_brake`
   - POOR_TRAIL_BRAKING → `no_trail_braking`
   - LATE_ROTATION → `rotation_after_vmin`
   - STEER_EFFICIENCY → `excess_steering`
   - AGGRESSIVE_UNSTABLE_BRAKE → `brake_application_abrupt`
   - LATE_THROTTLE_LOW_SPEED → `throttle_hesitation_slow_exit`
   - THROTTLE_STEER_CONFLICT → `throttle_with_steering`
   - LOW_BRAKE_EFFICIENCY → None (apenas validação de critério)
   - ROTATION_INEFFICIENT → None (apenas validação de critério)
6. Célula final: sanity check comparando o total de ativações de `df_sector` com o CSV `heuristic_activations_long.csv` gerado pelo v3, se existir. Deve bater exatamente.

## Notebook 01_gap_closure.ipynb

`%run 00_core.ipynb`, depois:

1. **Varredura de descritores** (prometida no cabeçalho do v3 e nunca implementada): `PEDAL_ACTIVE_PCT ∈ {1, 2.5, 5, 7.5, 10, 15}` e `MIN_BRAKE_RUN ∈ {2, 3, 5, 8, 12}`. Para cada valor, `build_heur_cache(dp)` → `build_pair_cache` → `evaluate_rules(baseline)`. Reporte total de ativações, ativações por regra, Kendall tau contra o baseline e slope longitudinal (feedback vs controle, reutilize `stint_slopes`/`pattern_stats` do v3). Figura: uma curva por regra em função de cada parâmetro. Salve `results/descriptor_sweep.csv`.
2. **Validade de critério por regra**: para cada regra, Δt do setor (coluna `dts` de `pair_cache`) quando a regra disparou vs não disparou. Reporte n disparos, mediana Δt em cada grupo, Mann-Whitney unilateral e Cliff's delta. Salve `results/criterion_per_rule.csv` e uma figura de barras horizontais com Cliff's delta por regra, ordenada.
3. **Matriz de co-ocorrência**: sobre `df_sector` pivotado (linha = par de setor, coluna = regra, valor 0/1), calcule Jaccard e phi entre todas as regras. Heatmap 12×12. Liste pares com Jaccard > 0,8. Salve `results/cooccurrence_jaccard.csv` e `results/cooccurrence_phi.csv`.
4. **Decisão de poda** (célula markdown + célula de código): regra sai da rotulagem se (Cliff's delta < 0,1 ou p > 0,05) E (Jaccard > 0,8 com outra regra). Gere `results/rules_in_poc.csv` com colunas `Rule_ID, behavior, in_labeling, reason`. Regras com `behavior = None` nunca entram na rotulagem, independentemente da poda.

## Notebook 02_panel_generator.ipynb

`%run 00_core.ipynb`, carrega `rules_in_poc.csv`.

1. **Amostragem**: universo = todos os pares de setor de `pair_cache` ∪ `pair_cache_self`. Calcule `N_Act` por par (soma das regras em `rules_in_poc`). Amostre 180 pares estratificados por pista × faixa de N_Act (0, 1, 2, ≥3), garantindo ≥ 30 pares com N_Act = 0 e ≥ 30 pares de "B vs. B (self)". Seed fixa. Reporte a tabela de estratos.
2. **Cegamento**: para cada par, `hash = sha256(f"{track}|{comparison}|{stint}|{sector}|{SALT}")[:10]`. Salve `blind_map.csv` com hash, track, comparison, stint, sector, N_Act e coluna por regra (0/1). Este arquivo é o único link entre painel e identidade.
3. **Painéis**: para cada par, uma figura PNG `panels/{hash}.png` com 5 subplots empilhados, eixo x = LapDistPct do setor: speed (km/h), brake (%), throttle (%), steering (rad), yaw rate (rad/s). Volta do usuário em linha cheia, referência em tracejado cinza. Marcadores verticais em t(Vmin) e t(MRP) para as duas voltas. Título = apenas o hash. NENHUMA informação de piloto, pista, stint, setor ou ativação no painel. Sem a tabela de descritores.
4. Célula final: verifica que todos os PNGs existem e que nenhum título contém strings de `DRIVER_ALIAS` ou de `TRACK_SHORT`.

## Notebook 03_labeling_tool.ipynb

Instrumento de rotulagem para uso dentro do próprio notebook.

1. Lê a lista de hashes de `panels/`, embaralha com seed fixa, e cria `labels_poc.csv` se não existir, com colunas: `hash, labeled_at, session_id, <um 0/1 por behavior em rules_in_poc>, unsure (0/1), notes`. Nunca sobrescreve rótulos já feitos.
2. Interface com `ipywidgets`: mostra o painel atual, checkboxes por comportamento (rótulos em português, curtos, sem o nome da regra), checkbox "não tenho certeza", campo de notas, botões Salvar+Próximo / Pular / Voltar. Progresso `k/N`. Salva no CSV a cada clique.
3. Célula markdown de instruções para o avaliador, incluindo: rotular pelos canais brutos, não consultar `blind_map.csv`, sessões de no máximo 40 painéis, e registrar `session_id`.
4. Célula de status: quantos rotulados, quantos `unsure`, distribuição de cada comportamento.

## Notebook 04_analysis.ipynb

`%run 00_core.ipynb`, junta `labels_poc.csv` com `blind_map.csv` pelo hash. Só roda com ≥ 100 rótulos; caso contrário, imprime aviso e para.

1. **Concordância no limiar atual**: por regra, matriz de confusão (regra × humano), sensibilidade, especificidade, PPV, Cohen's kappa com IC bootstrap (1000 reamostragens). Tabela ordenada por kappa. Salve `results/agreement_current_threshold.csv`.
2. **Controle negativo humano**: taxa de comportamentos marcados nos painéis "B vs. B (self)" vs nos demais.
3. **Calibração (ROC)**: para cada limiar de `THRESHOLD_SPEC`, varra `f ∈ {0.25, 0.4, 0.5, 0.6, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0, 2.5, 3.0}`, reavalie apenas as regras que dependem desse limiar sobre os pares rotulados usando `evaluate_rules(pairs_rotulados, thresholds_at({param: f}))`, e calcule sensibilidade/especificidade contra o rótulo humano da regra correspondente. θ* = argmax de Youden. Reporte por limiar: θ_atual, θ*, f*, Youden em f=1 e em f*, e o intervalo de f em que Youden ≥ 0,95 × máximo. Para regras com dois limiares, varra os dois (grade 2D) e reporte o par ótimo. Salve `results/calibration_roc.csv`. Figura: curva Youden × f por limiar, linha vertical em f=1.
4. **Leave-one-track-out**: calibre θ* em CLT, teste em SPT, e vice-versa. Reporte queda de Youden. Salve `results/calibration_loto.csv`.
5. **Go/no-go**: célula que aplica o critério fixado antes da rotulagem — ≥ 8 regras com kappa > 0,4 E θ* dentro de f ∈ [0,5; 1,5] para a maioria dos limiares — e imprime GO ou NO-GO com a tabela de suporte. Salve `results/go_no_go.md`.
6. **Tabela para o artigo**: uma linha por regra com: tipo de validação recebida (construto / critério / ambas), kappa, Cliff's delta, θ_atual, θ*, intervalo estável. Salve `results/table_validation_summary.csv`.

## README.md

Explique: objetivo da POC, ordem de execução (00 → 01 → 02 → 03 → 04), regras anti-circularidade (rotular pelos canais brutos, não abrir `blind_map.csv`, painéis randomizados, controles B vs B), o critério de go/no-go registrado antes da rotulagem, e a distinção entre validade de construto, critério e não-redundância.

## Ordem de trabalho

1. Explore o repositório e confirme os caminhos antes de escrever qualquer célula.
2. Escreva 00_core e execute até o sanity check. Se o cache de telemetria não puder ser construído no seu ambiente, deixe as células prontas e reporte.
3. Escreva 01, 02, 03, 04 nessa ordem. Execute o que for possível.
4. Ao final, liste: o que executou, o que não executou e por quê, e quaisquer divergências que você tenha encontrado entre o notebook v3 e o que este prompt assume.
5. Faça commits pequenos, um por notebook, com mensagens descritivas. Não faça push.
```