#!/bin/bash
# Gas Influence Pipeline — run this once to fetch data and generate charts.
# From your terminal: bash run.sh
# Or make executable once with: chmod +x run.sh  then just: ./run.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Load API key from shell profile if not already set
if [ -z "$MODO_API_KEY" ]; then
  source ~/.zshrc 2>/dev/null || true
fi

if [ -z "$MODO_API_KEY" ]; then
  echo "ERROR: MODO_API_KEY is not set."
  echo "Run: export MODO_API_KEY=your_key_here"
  exit 1
fi

echo "Running Gas Influence Pipeline..."
cd "$SCRIPT_DIR"

python run.py --from-date 2022-01-01

echo ""
echo "Charts saved to: $SCRIPT_DIR/charts/"
open "$SCRIPT_DIR/charts/"
