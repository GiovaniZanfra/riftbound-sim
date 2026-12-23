# Simulador de Riftbound do Gio

Repositório para simular partidas de Riftbound (o card game do LoL) e comparar decks.
Responda sempre em português.

## Como funciona
- A engine é o [alpharune](https://github.com/chorlick/alpharune) (C++20, regras completas, 955 cartas, bots).
  Ela **não fica neste repo**: o `setup.sh` clona a versão fixada em `ALPHARUNE_COMMIT` para `vendor/alpharune/`
  (que está no `.gitignore`) e compila. O alpharune não tem licença definida, então não copie o código dele para cá.
- `torneio.py` roda confrontos todos-contra-todos e escreve em `resultados/<nome>/`:
  `partidas.csv` (bruto), `ranking.md` e `matriz.md`.
- Decks prontos ficam em `vendor/alpharune/decks/`. Decks do Gio ficam em `meus-decks/` e têm prioridade
  se tiverem o mesmo nome.

## Comandos
```bash
./setup.sh                                                    # uma vez (e ao trocar ALPHARUNE_COMMIT)
python3 torneio.py --decks fiora yi_rebuild --jogos 20        # um confronto
python3 torneio.py --foco meu-deck --jogos 10                 # um deck contra todos os outros
python3 torneio.py --jogos 4 --nome geral                     # torneio com todos (~30 min com mcts:sims=20)
python3 torneio.py --nome geral                               # continua um torneio interrompido
```
Rodar uma partida só, com replay em HTML (setas do teclado navegam):
```bash
cd vendor/alpharune && RIFTBOUND_ROOT=. ./build/riftbound --deck1 decks/fiora.txt --deck2 decks/lux.txt \
  --agent1 mcts:sims=50 --agent2 mcts:sims=50 --render-html on
```
Jogar contra o bot no navegador: troque um dos agentes por `human` e abra http://127.0.0.1:8080.

Ver as jogadas de partidas (replay em HTML com as imagens das cartas dentro do arquivo):
```bash
python3 replay.py --decks reksai_gio sivir --jogos 3          # 3 com cada deck começando -> replays/<data>/
python3 replay.py --decks reksai_gio sivir --seed 1234        # a mesma semente repete a mesma partida
```
O `torneio.py` não grava replays (só o placar). As imagens vêm de cmsassets.rgpub.io (servidor da Riot)
e ficam em cache em `vendor/imagens/`.

## Regras para o Claude
- **Sempre trocar os lados.** Cada confronto joga o mesmo número de partidas com cada deck começando
  (o `torneio.py` já faz isso). Nunca tire conclusão de partidas só com um lado começando.
- **Agentes:** `mcts:sims=N` enxerga a mão do oponente (informação perfeita), é rápido e é o padrão.
  `ismcts:sims=N` é honesto (não vê cartas escondidas), mais lento. `random` só serve para teste de fumaça.
  Sempre diga qual agente e quantas partidas foram usadas ao mostrar um resultado.
- **Amostra:** com 8 partidas por confronto o erro é grande (±17 pontos). Para afirmar que um deck ganha de outro,
  rode pelo menos `--jogos 50` naquele confronto.
- **Deck novo do Gio:** salve em `meus-decks/<nome>.txt` no formato dos decks do alpharune
  (seções `Legend:`, `Champion:`, `MainDeck:`, `Runes:`, `Battlefields:`, linhas `N Nome da Carta`).
  Copie um arquivo de `vendor/alpharune/decks/` como modelo. Se uma carta não for reconhecida, a engine avisa.
- **Resultados:** commite `resultados/<nome>/` (são pequenos) para manter histórico.
  Não commite `replays/` nem `vendor/imagens/`: são pesados e a arte das cartas é da Riot (o repo é público).
- **Limitações da engine:** algumas cartas ainda são incompletas (`python3 vendor/alpharune/scripts/card_coverage.py`
  lista quais). Se um deck depender delas, avise que o resultado pode estar distorcido.
- Para atualizar a engine: mude `ALPHARUNE_COMMIT`, rode `./setup.sh` e um torneio pequeno para conferir.

## Windows
O Gio usa Windows. Rode tudo dentro do WSL (Ubuntu): `wsl --install` no PowerShell, depois clone o repo
dentro do WSL e rode `./setup.sh`. Ou peça ao Claude Code na web, que roda num container Linux.
