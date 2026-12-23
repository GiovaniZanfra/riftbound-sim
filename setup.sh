#!/usr/bin/env bash
# Baixa a engine alpharune na versão fixada em ALPHARUNE_COMMIT e compila.
# Funciona em Linux (Ubuntu/Debian) e no WSL do Windows.
set -euo pipefail
cd "$(dirname "$0")"

COMMIT="$(tr -d '[:space:]' < ALPHARUNE_COMMIT)"
DIR=vendor/alpharune

if command -v apt-get >/dev/null 2>&1; then
  if ! dpkg -s libboost-all-dev nlohmann-json3-dev cmake ninja-build g++ git python3-pil >/dev/null 2>&1; then
    echo ">> Instalando dependências (precisa de sudo)"
    SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO=sudo
    $SUDO apt-get update -q
    $SUDO apt-get install -y -q cmake ninja-build g++ git python3 python3-pil libboost-all-dev nlohmann-json3-dev
  fi
else
  echo ">> Sem apt-get: instale cmake, ninja, g++ (C++20), boost e nlohmann-json manualmente."
fi

if [ ! -d "$DIR/.git" ]; then
  echo ">> Baixando alpharune"
  mkdir -p vendor
  git clone https://github.com/chorlick/alpharune.git "$DIR"
fi
git -C "$DIR" fetch -q origin "$COMMIT" 2>/dev/null || git -C "$DIR" fetch -q origin
git -C "$DIR" checkout -q "$COMMIT"

echo ">> Compilando (a primeira vez leva alguns minutos)"
cmake -S "$DIR" -B "$DIR/build" -G Ninja -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build "$DIR/build" --target riftbound

echo ">> Pronto. Teste com: python3 torneio.py --decks fiora yi_rebuild --jogos 5"
