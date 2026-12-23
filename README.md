# riftbound-sim

Simula partidas de Riftbound entre decks e monta ranking e matriz de confrontos,
usando a engine [alpharune](https://github.com/chorlick/alpharune) com bots MCTS.

```bash
./setup.sh                                  # baixa e compila a engine (Linux ou WSL)
python3 torneio.py --decks fiora lux --jogos 20
python3 torneio.py --jogos 4                # todos contra todos
python3 replay.py --decks fiora lux --jogos 2  # replays em HTML para ver as jogadas
```

Resultados ficam em `resultados/`. Detalhes e regras em [CLAUDE.md](CLAUDE.md).
