#!/usr/bin/env python3
"""Grava partidas com replay em HTML e coloca as imagens das cartas dentro do arquivo.

O replay da engine mostra a imagem de uma carta quando você clica no nome dela,
mas busca a imagem no servidor da Riot na hora. Este script baixa as imagens
uma vez para vendor/imagens/ (fora do git: a arte é da Riot) e as embute no
HTML, então o replay abre em qualquer lugar, até sem internet.

Exemplos:
  python3 replay.py --decks reksai_gio sivir --jogos 3
      3 partidas com cada deck de cada lado (P1/P2), em replays/<data>/
  python3 replay.py --decks reksai_gio sivir --seed 1234 --jogos 1
      repete exatamente as partidas das sementes 1234 e 1235
  python3 replay.py --embutir replays/antigo/replay.html
      só coloca as imagens num replay que já existe (grava *_imagens.html)

Abra o .html no navegador; as setas do teclado avançam e voltam.
"""
import argparse
import base64
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from torneio import BINARIO, ENGINE, RAIZ, achar_deck

IMAGENS = RAIZ / "vendor" / "imagens"
LADO_MAIOR = 600  # px; a original tem 1039. Fica legível e o replay não pesa.

try:
    from PIL import Image
except ImportError:  # sem Pillow, embute a PNG original (cada uma ~1 MB)
    Image = None

BLOCO_IMAGENS = re.compile(r"(const CARD_IMAGES = \{)(.*?)(\n\};)", re.S)


def arquivo_cache(url: str) -> Path:
    nome = Path(url.split("?")[0]).name  # <hash>-744x1039.png
    return IMAGENS / (Path(nome).stem + (".jpg" if Image else ".png"))


def baixar(url: str) -> Path | None:
    destino = arquivo_cache(url)
    if destino.exists():
        return destino
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "riftbound-sim"})
        with urllib.request.urlopen(req, timeout=60) as r:
            dados = r.read()
    except Exception as e:
        print(f"  não consegui baixar {url}: {e}", file=sys.stderr)
        return None
    if Image:
        img = Image.open(io.BytesIO(dados)).convert("RGB")
        img.thumbnail((LADO_MAIOR, LADO_MAIOR))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=85)
        dados = buf.getvalue()
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(dados)
    tmp.replace(destino)
    return destino


def embutir(html: str) -> tuple[str, int, int]:
    """Troca a URL de cada carta que aparece na partida pela imagem em base64."""
    m = BLOCO_IMAGENS.search(html)
    if not m:
        raise ValueError("não achei a tabela CARD_IMAGES (é um replay do alpharune?)")
    mapa = json.loads("{" + m.group(2) + "}")
    resto = html[: m.start()] + html[m.end():]
    usadas = {nome: url for nome, url in mapa.items()
              if url.startswith("http") and json.dumps(nome, ensure_ascii=False)[1:-1] in resto}
    IMAGENS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        caminhos = dict(zip(usadas, ex.map(baixar, usadas.values())))
    ok = 0
    for nome, caminho in caminhos.items():
        if caminho:
            tipo = "jpeg" if caminho.suffix == ".jpg" else "png"
            mapa[nome] = f"data:image/{tipo};base64," + base64.b64encode(caminho.read_bytes()).decode()
            ok += 1
    corpo = ",\n".join(f"  {json.dumps(k, ensure_ascii=False)}:{json.dumps(v)}" for k, v in mapa.items())
    return html[: m.start()] + m.group(1) + "\n" + corpo + m.group(3) + html[m.end():], ok, len(usadas)


def jogar_uma(deck1: Path, deck2: Path, agente: str, seed: int, destino: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        cmd = [str(BINARIO), "--deck1", str(deck1), "--deck2", str(deck2),
               "--agent1", agente, "--agent2", agente, "--games", "1", "--seed", str(seed),
               "--render-html", "on", "--replay-dir", tmp]
        out = subprocess.run(cmd, cwd=ENGINE, env=dict(os.environ, RIFTBOUND_ROOT=str(ENGINE)),
                             capture_output=True, text=True)
        texto = out.stdout + out.stderr
        v, t = re.search(r"winner=(\d)", texto), re.search(r"turns=(\d+)", texto)
        replays = list(Path(tmp).rglob("*.html"))
        if not v or not replays:
            raise RuntimeError(f"Saída inesperada da engine:\n{texto[-2000:]}")
        html, ok, total = embutir(replays[0].read_text(encoding="utf-8"))
        destino.write_text(html, encoding="utf-8")
    vencedor = int(v.group(1))
    return {"seed": seed, "p1": deck1.stem, "p2": deck2.stem,
            "vencedor": {1: deck1.stem, 2: deck2.stem}.get(vencedor, "empate"),
            "turnos": int(t.group(1)) if t else 0, "arquivo": destino.name, "imagens": f"{ok}/{total}"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--decks", nargs=2, metavar=("A", "B"), help="Os dois decks do confronto")
    ap.add_argument("--jogos", type=int, default=1, help="Partidas por lado (padrão 1)")
    ap.add_argument("--agente", default="mcts:sims=20", help="Agente dos dois lados (padrão mcts:sims=20)")
    ap.add_argument("--seed", type=int, help="Semente da primeira partida; as outras usam as seguintes")
    ap.add_argument("--nome", help="Pasta em replays/ (padrão: data e hora)")
    ap.add_argument("--embutir", nargs="+", metavar="HTML", help="Só coloca imagens em replays existentes")
    args = ap.parse_args()

    if args.embutir:
        for f in map(Path, args.embutir):
            html, ok, total = embutir(f.read_text(encoding="utf-8"))
            saida = f.with_name(f.stem + "_imagens.html")
            saida.write_text(html, encoding="utf-8")
            print(f"{saida} ({ok}/{total} imagens)")
        return
    if not args.decks:
        ap.error("use --decks A B ou --embutir arquivo.html")
    if not BINARIO.exists():
        sys.exit("Engine não compilada. Rode ./setup.sh primeiro.")

    a, b = (achar_deck(d) for d in args.decks)
    pasta = RAIZ / "replays" / (args.nome or datetime.now().strftime("%Y%m%d-%H%M"))
    pasta.mkdir(parents=True, exist_ok=True)
    seed = args.seed if args.seed is not None else random.randint(1, 10**9)
    partidas = []
    for i in range(args.jogos):  # alterna o lado (P1/P2); quem começa a engine sorteia
        partidas += [(a, b), (b, a)]
    linhas = []
    print(f"{a.stem} x {b.stem}: {len(partidas)} partidas, agente {args.agente}, sementes {seed}..{seed + len(partidas) - 1}")
    for n, (d1, d2) in enumerate(partidas):
        s = seed + n
        r = jogar_uma(d1, d2, args.agente, s, pasta / f"{n + 1:02d}_{d1.stem}_x_{d2.stem}_seed{s}.html")
        linhas.append(r)
        print(f"  [{n + 1}/{len(partidas)}] {d1.stem} (P1) x {d2.stem} (P2): venceu {r['vencedor']}"
              f" em {r['turnos']} turnos (imagens {r['imagens']})", flush=True)

    with (pasta / "indice.md").open("w", encoding="utf-8") as f:
        f.write(f"# Replays {a.stem} x {b.stem}\n\nAgente: `{args.agente}` · {args.jogos} partida(s) por lado\n\n")
        f.write("| # | P1 | P2 | Vencedor | Turnos | Semente | Arquivo |\n|---|---|---|---|---|---|---|\n")
        for n, r in enumerate(linhas, 1):
            f.write(f"| {n} | {r['p1']} | {r['p2']} | {r['vencedor']} | {r['turnos']} | {r['seed']} | {r['arquivo']} |\n")
    print(f"\nReplays em {pasta.relative_to(RAIZ)}/ (índice em indice.md)")


if __name__ == "__main__":
    main()
