#!/usr/bin/env bash
# Download SoulX-FlashTalk models from HuggingFace.
# Requires ~80GB disk space and HuggingFace login for SoulX.

set -e

MODEL_DIR="${SOULX_MODEL_DIR:-$HOME/.soulx/models}"
mkdir -p "$MODEL_DIR/SoulX-FlashTalk-14B"

echo "Downloading SoulX-FlashTalk-14B…"
huggingface-cli download \
  Soul-AILab/SoulX-FlashTalk \
  --local-dir "$MODEL_DIR/SoulX-FlashTalk-14B" \
  --local-dir-use-symlinks False

echo "Downloading chinese-wav2vec2-base…"
huggingface-cli download \
  TencentGameMate/chinese-wav2vec2-base \
  --local-dir "$MODEL_DIR/chinese-wav2vec2-base" \
  --local-dir-use-symlinks False

echo "Done! Models at: $MODEL_DIR"
echo "Set SOULX_MODEL_DIR=$MODEL_DIR in .env"