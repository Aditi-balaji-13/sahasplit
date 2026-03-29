#!/bin/bash
# Start SahaSplit locally.
# Copy .env.example → .env, fill in your keys, then run: bash run.sh

set -e

if [ -f .env ]; then
  export $(grep -v '^#' .env | xargs)
fi

if [ -z "$SPLITWISE_CLIENT_ID" ]; then
  echo "⚠️  SPLITWISE_CLIENT_ID is not set."
  echo "   Copy .env.example to .env and fill in your Splitwise app credentials."
  echo "   Register at: https://secure.splitwise.com/apps/register"
  exit 1
fi

if [ -z "$GROQ_API_KEY" ]; then
  echo "⚠️  GROQ_API_KEY is not set. LLM parsing will fall back to regex."
fi

pip install -q -r requirements.txt

PORT=${PORT:-8000}
echo "Starting SahaSplit on http://localhost:${PORT}"
python app.py
