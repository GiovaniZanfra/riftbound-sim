#!/usr/bin/env python3
"""Torneio todos-contra-todos de Riftbound usando a engine alpharune.

Cada par de decks joga --jogos partidas com A começando e --jogos com B
começando, para anular a vantagem de quem joga primeiro. O resultado vai
para resultados/<nome>/: partidas.csv (bruto), matriz.md e ranking.md.

Se o torneio for interrompido, rode de novo com o mesmo --nome: os
confrontos que já estão no CSV são pulados.
"""
import argparse
import csv
import itertools
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ENGINE = RAIZ / "vendor" / "alpharune"
BINARIO = ENGINE / "build" / "riftbound"
PASTAS_DE_DECKS = [RAIZ / "meus-decks", ENGINE / "decks"]

CAMPOS = ["deck_p1", "deck_p2", "vitorias_p1", "vitorias_p2", "empates", "turnos_medios", "agente"]


def achar_deck(nome: str) -> Path:
    """Aceita 'fiora', 'fiora.txt' ou um caminho. meus-decks/ tem prioridade."""
    p = Path(nome)
    if p.suffix == ".txt" and p.exists():
        return p.resolve()
    arquivo = nome if nome.endswith(".txt") else nome + ".txt"
    for pasta in PASTAS_DE_DECKS:
        candidato = pasta / arquivo
        if candidato.exists():
            return candidato
    sys.exit(f"Deck não encontrado: {nome} (procurei em meus-decks/ e vendor/alpharune/decks/)")


def todos_os_decks() -> list[str]:
    nomes = {}
    for pasta in reversed(PASTAS_DE_DECKS):  # meus-decks sobrescreve
        if pasta.exists():
            for f in sorted(pasta.glob("*.txt")):
                nomes[f.stem] = f
    return sorted(nomes)


def jogar(deck1: Path, deck2: Path, jogos: int, agente: str, threads: int) -> dict:
    cmd = [
        str(BINARIO),
        "--deck1", str(deck1), "--deck2", str(deck2),
        "--agent1", agente, "--agent2", agente,
        "--games", str(jogos), "--threads", str(threads),
        "--render-html", "off",
    ]
    env = dict(os.environ, RIFTBOUND_ROOT=str(ENGINE))
    out = subprocess.run(cmd, cwd=ENGINE, env=env, capture_output=True, text=True)
    texto = out.stdout + out.stderr

    def numero(rotulo, tipo=int):
        m = re.search(rf"{rotulo}:\s*([\d.]+)", texto)
        if not m:
            raise RuntimeError(f"Saída inesperada da engine ({deck1.stem} x {deck2.stem}):\n{texto[-2000:]}")
        return tipo(m.group(1))

    if jogos == 1:
        # Jogo único: a engine imprime "winner=N" em vez do placar agregado.
        m = re.search(r"winner=(\d)", texto)
        t = re.search(r"turns=(\d+)", texto)
        if not m:
            raise RuntimeError(f"Saída inesperada da engine:\n{texto[-2000:]}")
        v = int(m.group(1))
        return {"vitorias_p1": int(v == 1), "vitorias_p2": int(v == 2), "empates": int(v not in (1, 2)),
                "turnos_medios": float(t.group(1)) if t else 0.0}
    return {
        "vitorias_p1": numero("P1 wins"),
        "vitorias_p2": numero("P2 wins"),
        "empates": numero("Draws"),
        "turnos_medios": numero("Avg turns", float),
    }


def ler_csv(caminho: Path) -> list[dict]:
    if not caminho.exists():
        return []
    with caminho.open(newline="") as f:
        return list(csv.DictReader(f))


def resumir(linhas: list[dict], decks: list[str], pasta: Path, agente: str, jogos: int):
    # vit[a][b] = vitórias de a contra b, somando os dois lados da mesa
    vit = {a: {b: 0 for b in decks} for a in decks}
    tot = {a: {b: 0 for b in decks} for a in decks}
    p1_total = partidas_total = 0
    for l in linhas:
        a, b = l["deck_p1"], l["deck_p2"]
        if a not in vit or b not in vit:
            continue
        v1, v2, e = int(l["vitorias_p1"]), int(l["vitorias_p2"]), int(l["empates"])
        n = v1 + v2 + e
        vit[a][b] += v1
        vit[b][a] += v2
        tot[a][b] += n
        tot[b][a] += n
        p1_total += v1
        partidas_total += n

    def pct(a, b):
        return 100 * vit[a][b] / tot[a][b] if tot[a][b] else None

    ranking = []
    for a in decks:
        w = sum(vit[a].values())
        n = sum(tot[a].values())
        if n:
            ranking.append((100 * w / n, a, w, n))
    ranking.sort(reverse=True)

    cab = f"Agente: `{agente}` · {jogos} jogos por lado em cada confronto · {partidas_total} partidas no total\n"
    if partidas_total:
        cab += f"Quem começa ganhou {100 * p1_total / partidas_total:.1f}% das partidas.\n"

    with (pasta / "ranking.md").open("w") as f:
        f.write("# Ranking\n\n" + cab + "\n| # | Deck | Vitórias | Partidas | % |\n|---|---|---|---|---|\n")
        for i, (p, a, w, n) in enumerate(ranking, 1):
            f.write(f"| {i} | {a} | {w} | {n} | {p:.1f}% |\n")

    with (pasta / "matriz.md").open("w") as f:
        f.write("# Matriz de confrontos\n\n" + cab)
        f.write("\nCada célula é a % de vitórias do deck da linha contra o deck da coluna.\n\n")
        ordem = [a for _, a, _, _ in ranking] or decks
        f.write("| | " + " | ".join(ordem) + " |\n")
        f.write("|---" * (len(ordem) + 1) + "|\n")
        for a in ordem:
            cel = []
            for b in ordem:
                v = None if a == b else pct(a, b)
                cel.append("·" if v is None else f"{v:.0f}")
            f.write(f"| **{a}** | " + " | ".join(cel) + " |\n")
    return ranking


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--decks", nargs="*", help="Decks a usar (padrão: todos). Ex.: --decks fiora yi_rebuild jinx")
    ap.add_argument("--foco", help="Joga só os confrontos deste deck contra os outros. Ex.: --foco meu-deck")
    ap.add_argument("--jogos", type=int, default=10, help="Partidas por lado em cada confronto (padrão 10)")
    ap.add_argument("--agente", default="mcts:sims=20",
                    help="Bot dos dois lados: random, random-player, mcts:sims=N, ismcts:sims=N (padrão mcts:sims=20)")
    ap.add_argument("--threads", type=int, default=0, help="Threads (0 = todos os núcleos)")
    ap.add_argument("--nome", help="Pasta em resultados/ (padrão: data e hora). Repita o nome para continuar um torneio.")
    args = ap.parse_args()

    if not BINARIO.exists():
        sys.exit("Engine não compilada. Rode ./setup.sh primeiro.")

    decks = sorted(set(args.decks)) if args.decks else todos_os_decks()
    if args.foco:
        decks = sorted(set(decks) | {achar_deck(args.foco).stem})
    caminhos = {d: achar_deck(d) for d in decks}
    decks = sorted({caminhos[d].stem for d in decks})
    caminhos = {p.stem: p for p in caminhos.values()}
    if len(decks) < 2:
        sys.exit("Preciso de pelo menos 2 decks.")

    pasta = RAIZ / "resultados" / (args.nome or datetime.now().strftime("%Y%m%d-%H%M"))
    pasta.mkdir(parents=True, exist_ok=True)
    csv_path = pasta / "partidas.csv"
    linhas = ler_csv(csv_path)
    feitos = {(l["deck_p1"], l["deck_p2"]) for l in linhas}

    pares = [(a, b) for a, b in itertools.permutations(decks, 2) if (a, b) not in feitos]
    if args.foco:
        foco = achar_deck(args.foco).stem
        pares = [(a, b) for a, b in pares if foco in (a, b)]
    total = len(pares)
    print(f"{len(decks)} decks, {total} confrontos a jogar ({args.jogos} partidas cada), agente {args.agente}")
    print(f"Resultados em {pasta.relative_to(RAIZ)}/\n")

    novo = not csv_path.exists()
    inicio = time.time()
    with csv_path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        if novo:
            w.writeheader()
        for i, (a, b) in enumerate(pares, 1):
            r = jogar(caminhos[a], caminhos[b], args.jogos, args.agente, args.threads)
            linha = {"deck_p1": a, "deck_p2": b, "agente": args.agente, **r}
            w.writerow(linha)
            f.flush()
            linhas.append({k: str(v) for k, v in linha.items()})
            dec = time.time() - inicio
            eta = dec / i * (total - i)
            print(f"[{i}/{total}] {a} x {b}: {r['vitorias_p1']}-{r['vitorias_p2']}"
                  f"  (falta ~{eta / 60:.0f} min)", flush=True)

    ranking = resumir(linhas, decks, pasta, args.agente, args.jogos)
    print("\nTop 10:")
    for i, (p, a, _, n) in enumerate(ranking[:10], 1):
        print(f"  {i:2}. {a:<15} {p:5.1f}%  ({n} partidas)")
    print(f"\nTabela completa: {(pasta / 'ranking.md').relative_to(RAIZ)} e {(pasta / 'matriz.md').relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
