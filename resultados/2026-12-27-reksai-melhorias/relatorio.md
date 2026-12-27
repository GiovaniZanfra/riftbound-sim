# O que mudar no deck da Rek'Sai

Pergunta: quais trocas em `meus-decks/reksai_gio.txt` melhoram o deck de forma substancial?

## Resultado

Agente `ismcts:sims=50` com o bot corrigido (ver abaixo), sem ver a mão do oponente. 4.100 partidas: 820 por versão,
contra os 41 decks prontos da engine, metade em cada lado.

| Versão | Trocas | Vitórias | % (IC 95%) | Diferença para o atual (IC 95%) | p corrigido (Holm) |
|---|---|---|---|---|---|
| atual | 0 | 380/820 | 46,3% (43,0 a 49,8) | | |
| pequena | 5 | 479/820 | 58,4% (55,0 a 61,7) | +12,1 pontos (+7,5 a +16,6) | 2,5 × 10⁻⁷ |
| barata | 12 | 565/820 | 68,9% (65,7 a 72,0) | +22,6 pontos (+18,2 a +26,9) | 2,0 × 10⁻²² |
| media | 12 | 593/820 | 72,3% (69,2 a 75,3) | +26,0 pontos (+21,6 a +30,3) | 3,7 × 10⁻²⁹ |
| completa | 18 | 609/820 | 74,3% (71,2 a 77,1) | +27,9 pontos (+23,6 a +32,3) | 5,7 × 10⁻³³ |

Entre as versões novas: `barata` ganha da `pequena` por +10,5 pontos (p = 0,00001). `media` x `barata` (+3,4 pontos, p = 0,20)
e `completa` x `media` (+2,0 pontos, p = 0,34) **não** são diferenças significativas.

### O ganho se mantém com o bot pensando mais?

Sim. Mais 738 partidas em sementes novas, `ismcts:sims=150` com o bot corrigido, 246 por versão
(`partidas_sims150.csv`). O mesmo teste, com Holm para as 2 comparações com o deck atual.

| Versão | Vitórias | % (IC 95%) | Diferença para o atual (IC 95%) | p corrigido (Holm) |
|---|---|---|---|---|
| atual | 115/246 | 46,7% (40,6 a 53,0) | | |
| pequena | 143/246 | 58,1% (51,9 a 64,1) | +11,4 pontos (+3,1 a +19,7) | 0,0067 |
| barata | 165/246 | 67,1% (61,0 a 72,6) | +20,3 pontos (+12,0 a +28,6) | 0,000004 |

### As versões

| Versão | Sai | Entra |
|---|---|---|
| pequena | 3 Void Rush, 2 Hextech Ray | 3 Sandshifter, 2 Captain Farron |
| barata | as 5 acima, 3 Piercing Light, 2 Escaped Grayback, 2 Mischievous Marai | 3 Sandshifter, 3 Captain Farron, 3 Bandle Soldier, 3 Towering Pairofant |
| media | as mesmas 12 da barata | 3 Sandshifter, 3 Captain Farron, 3 Rengar, Unseen, 3 Ferrous Forerunner |
| completa | as 12, mais 3 Cleave e 3 Blood Rush | as da media, mais 3 Bandle Soldier e 3 Vi, Peacekeeper |

Campeã, runas e campos de batalha ficaram iguais em todas. `pequena`, `barata` e `media` estão em `meus-decks/`.

## Como foi feito

1. **Bot corrigido.** O bot original só olha o placar para decidir se uma posição é boa, então jogava feitiços quase ao acaso:
   em 120 partidas, 55% do dano de Piercing Light caiu em unidades dele mesmo. O bot corrigido também conta unidades, mão,
   runas e campos controlados. Em decks espelhados, com 25 simulações, ele venceu o original com 50 em 77 de 82 partidas.
   O que mudou está em `bot-corrigido.patch` (só as linhas acrescentadas; aplicar no alpharune com
   `git apply --unidiff-zero` e rodar com `RB_SMART=12 RB_V2=12 RB_C=0.3`).
2. **Triagem.** 7.000 partidas (`ismcts:sims=25`, bot corrigido) com decks sorteados, para estimar o efeito de cada carta.
3. **Confirmação.** Versões e teste definidos antes de rodar, em sementes novas. Teste de Mantel-Haenszel estratificado por
   oponente e lado, bilateral, com correção de Holm para as 4 comparações com o deck atual.

### Triagem: efeito de ter 3 cópias, em pontos de % de vitória (± erro padrão)

| Entram bem | Efeito | Do deck atual | Efeito |
|---|---|---|---|
| Sandshifter | +7,0 ± 1,7 | Noxus Hopeful | +6,0 ± 1,1 |
| Rengar, Unseen | +6,8 ± 1,8 | Honest Broker | +3,6 ± 1,1 |
| Ferrous Forerunner | +6,5 ± 1,7 | Piercing Light | −0,9 ± 1,1 |
| Bandle Soldier | +5,2 ± 1,7 | Mischievous Marai | −0,9 ± 1,6 |
| Vi, Peacekeeper | +4,9 ± 1,7 | Hextech Ray | −1,6 ± 1,6 |
| Captain Farron | +4,6 ± 1,7 | Blood Rush | −3,3 ± 1,1 |
| Towering Pairofant | +4,5 ± 1,7 | Cleave | −4,4 ± 1,1 |
| | | Void Rush | −5,3 ± 1,1 |

Trocar campo de batalha, campeã ou runas não deu ganho significativo.

## Cuidados

- O bot corrigido ainda joga mal Cleave (85% desperdiçadas) e Blood Rush (100%), em 100 partidas. O efeito ruim dessas
  duas não é confiável, e por isso a `completa`, que tira as duas, também é menos confiável.
- O teste mede cada pacote de trocas inteiro, não cada carta separada.
- O adversário é a média dos 41 decks prontos, todos com o mesmo peso. Não é o meta de uma loja ou torneio.
- É bot contra bot. A ordem entre as versões deve valer mais do que a porcentagem exata.
- A coleção RAD não existe na engine, então nenhuma carta dela foi considerada.
- `partidas.csv`: `lado` é o assento (1 ou 2); `comecou` = 1 quando a Rek'Sai jogou o primeiro turno, que é sorteado.
