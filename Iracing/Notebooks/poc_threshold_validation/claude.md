# Tarefa: instrumento de rotulagem v2 ("poc-v2") — só textos, IDs e regras intactos

## Contexto
POC de validade de construto do motor heurístico (Behavior-First). O avaliador R00 já
respondeu os 4 lotes da v1 (`poc-v1-p1..p4`), 150 painéis únicos + 16 repetidos.
Essas respostas NÃO podem ser perdidas nem invalidadas. Após revisar a v1, alguns itens
mostraram ambiguidade (over_braking × entry_too_slow × brake_application_abrupt) e dois
nunca foram usados (no_trail_braking, throttle_with_steering). A v2 corrige apenas a
REDAÇÃO exibida ao avaliador, para que novos avaliadores (sem Python) a usem.

## Antes de alterar qualquer coisa
1. Localize o gerador do HTML (03_labeling_tool ou módulo auxiliar) e o JSON `payload`
   (chaves: items[id,label,definition,group], groups, how_to_read_html, training,
   consent_html, build_id, batch_id). Mostre-me onde cada um é definido.
2. Confirme o mapeamento RULE_BEHAVIOR (regra → item_id) e não o altere.

## Restrições
- NÃO alterar nenhum `item_id`, `THRESHOLD_SPEC`, `DESC_SPEC`, `DRIVING_RULES` nem descritores.
- NÃO sobrescrever os HTML da v1 nem os CSV em `respostas/`. Gerar a v2 em
  `labeling_tool/dist/poc-v2/`.
- Mesmos painéis e mesma divisão em 4 partes da v1 (mesmos panel_hash), para permitir κ
  entre avaliadores.
- Código/comentários em inglês; textos ao avaliador em português.
- Notebooks com prints de depuração por célula.

## 1. Versão
- `build_id = "poc-v2"`, `batch_id = "poc-v2-pN"`.
- Chave do localStorage inclui a versão (progresso da v1 nunca é carregado na v2).
- Coluna `instrument_version` em `labels_*.csv` e `profile_*.csv`.

## 2. Itens — alterar só label/definition/group de exibição

Itens INALTERADOS (manter texto atual byte a byte): brake_point_differs,
exit_slow_no_brake, throttle_hesitation_slow_exit, rotation_after_vmin.

| id | label v2 | grupo exibido |
|---|---|---|
| over_braking | Freou forte demais (pico do freio) | Frenagem |
| entry_too_slow | Entrou lento demais (velocidade mínima) | Frenagem |
| brake_application_abrupt | Aplicação de freio brusca/serrilhada (forma da curva) | Frenagem |
| no_trail_braking | Sem trail braking — não carregou velocidade para a curva | **Frenagem** (era Rotação) |
| excess_steering | Esterço excessivo | Curva / Rotação |
| throttle_with_steering | Muito acelerador com o volante ainda girado | Aceleração / Tração |

Definições v2 (HTML permitido, como na v1):

- **over_braking**: "Compare a **altura do pico** do canal <b>freio</b>. Marque se o pico azul
  é nitidamente mais alto que o cinza. Avalie só a altura, não a forma da curva. Frear forte
  demais costuma levar a entrar lento: se o vale da velocidade também está abaixo, marque
  também 'Entrou lento demais'."
- **entry_too_slow**: "Compare o **ponto mais baixo** do canal <b>velocidade</b> (velocidade
  mínima da curva). Marque se o vale azul fica claramente abaixo do cinza em um setor em que
  o avaliado usou o freio. Este item descreve a <i>consequência</i>; a causa pode estar em
  outro item (freou forte demais, sem trail braking, freou cedo). Marque os dois quando ambos
  aparecem."
- **brake_application_abrupt**: "Olhe a **forma** do canal <b>freio</b>: subida quase vertical
  e/ou irregular — serrilhada, com repiques (alivia e reaplica o pedal) — mais que na
  referência. Não confunda com 'Freou forte demais': aqui importa o formato, não a altura
  do pico. Uma frenagem pode ser forte e limpa, ou fraca e serrilhada."
- **no_trail_braking**: "Olhe a **descida do freio depois do pico** e compare com o momento
  em que o <b>volante</b> começa a girar. <b>Trail braking</b> = aliviar o freio aos poucos
  enquanto o volante gira (a cauda do freio avança sobre o início do esterço), o que permite
  levar mais velocidade para dentro da curva. Marque se o azul solta o freio de uma vez, ou
  termina a descida antes de girar o volante, com sobreposição freio×volante claramente menor
  que a do cinza, <i>e</i> o vale da velocidade azul fica abaixo do cinza. Este item é a
  <i>causa</i>; se o vale está abaixo, marque também 'Entrou lento demais'."
- **excess_steering**: "Olhe a **amplitude** do canal <b>volante</b> ao longo de todo o setor.
  Marque se o azul usa claramente mais volante que o cinza (ângulos maiores ou correções
  repetidas). Não marque por um pico isolado."
- **throttle_with_steering**: "Procure trechos em que o <b>acelerador</b> já está alto enquanto
  o <b>volante</b> ainda está bem girado. Marque se essa sobreposição acelerador×volante é
  claramente maior no azul que no cinza. Não exige acelerador a 100 %."

## 3. Orientações gerais
- Nota fixa no topo da tela de rotulagem:
  "Marque o que você vê em cada canal, não só a causa. Se uma coisa levou a outra
  (ex.: frear forte → entrar lento; sem trail braking → entrar lento), marque as duas."
- Em `how_to_read_html`, adicionar um glossário curto: <b>trail braking</b> (texto acima,
  resumido), <b>velocidade mínima / vale</b>, <b>pico de guinada</b>, e a distinção
  altura × forma do freio.
- Ícone "?" ao lado de cada item em TODOS os painéis, exibindo a definição (se já existir,
  apenas confirmar que mostra o texto v2).

## 4. Painéis de treino (hoje com placeholder)
- Os 3 itens em `training` têm `comment = "[PREENCHER…]"` e `answer_items = []`.
- Propor 3 painéis de treino FORA do conjunto rotulado, usando o blind_map/ativações:
  (a) um com POOR_TRAIL_BRAKING + ENTRY_OVER_SLOW claros, (b) um com OVER_BRAKING_PEAK sem
  AGGRESSIVE_UNSTABLE_BRAKE (ou o inverso), (c) um "nenhum erro relevante" (ex.: B vs B).
- Preencher `answer_items` com o item_id mapeado das regras ativas e redigir um RASCUNHO de
  `comment` (o que olhar em cada canal). Marcar o rascunho com "[REVISAR]" — eu reviso.
- Mostrar-me as 3 imagens e os rascunhos antes de gerar os lotes finais.

## 5. Guarda de build
- Se `test_mode == False` e o payload contiver "[PREENCHER", "[REVISAR" ou "PLACEHOLDER"
  (inclui `consent_html`), abortar a geração com mensagem clara. O TCLE do CEP ainda
  será substituído por mim.

## 6. Diagnóstico de cobertura (antes de gerar)
Imprimir, a partir do blind_map, o número de painéis por lote em que cada regra está
ativa — em especial THROTTLE_STEER_CONFLICT e POOR_TRAIL_BRAKING. Se alguma tiver < 5
painéis no total, avisar (poder estatístico insuficiente para κ por item).

## 7. Lote opcional de re-teste do R00
Gerar `poc-v2-R00-retest` (HTML separado), seed nova, sem respostas pré-preenchidas,
contendo:
- os painéis em que R00 marcou, na v1, qualquer de {over_braking, entry_too_slow,
  brake_application_abrupt, excess_steering} (≈ 46), ∪
- os painéis onde POOR_TRAIL_BRAKING ou THROTTLE_STEER_CONFLICT disparou.
Reportar quantos painéis resultam.

## 8. 04_analysis
- Ler todos os `labels_*.csv` / `profile_*.csv` (v1 e v2). Se faltar `instrument_version`,
  derivar do prefixo do `batch_id` (`poc-v1-*` → "poc-v1").
- Constante `ITEMS_REDEFINED_V2 = {over_braking, entry_too_slow, brake_application_abrupt,
  no_trail_braking, excess_steering, throttle_with_steering}`.
- κ inter-avaliador por item: entre versões diferentes, só para itens fora de
  ITEMS_REDEFINED_V2; itens redefinidos reportados por versão.
- Concordância intra-avaliador nos repetidos (exata e por item) e v1→v2 no re-teste.
- Co-ocorrência dos rótulos humanos (Jaccard) entre itens.
- Perfil: R00 declarou nível "profissional" em p1 e "avancado" em p2–p4; usar uma constante
  `RATER_LEVEL_OVERRIDE = {"R00": "avancado"}` e imprimir o conflito.
- Deve funcionar com 1 avaliador.

## Aceite
1. HTML v2 (4 partes) em `dist/poc-v2/`, v1 intacta; diff do payload v1→v2 impresso
   mostrando que só mudaram label/definition/group dos 6 itens, how_to_read, nota geral,
   training e versão.
2. Guarda de build bloqueia placeholders.
3. Tabela de cobertura por regra impressa.
4. 04_analysis roda com os 4 CSV da v1 sem erro e com `instrument_version` preenchido.