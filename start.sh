#!/usr/bin/env bash
# Start both the Python backend and the Vite frontend dev servers.
# Usage: ./start.sh

set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}▸ SmartBatch Dev Servers${NC}"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
  echo "Error: python3 is not installed."
  exit 1
fi

# Check if venv exists, create if not
if [ ! -d "$ROOT_DIR/backend/.venv" ]; then
  echo -e "${GREEN}▸ Creating Python virtual environment...${NC}"
  python3 -m venv "$ROOT_DIR/backend/.venv"
fi

# Activate and install deps
source "$ROOT_DIR/backend/.venv/bin/activate"

echo -e "${GREEN}▸ Installing Python dependencies...${NC}"
pip install -q -r "$ROOT_DIR/backend/requirements.txt"

# Start backend in background
echo -e "${GREEN}▸ Starting backend on http://127.0.0.1:8000${NC}"
cd "$ROOT_DIR"
python -m uvicorn backend.main:app --reload --port 8000 &
BACKEND_PID=$!

# Start frontend
echo -e "${GREEN}▸ Starting frontend on http://localhost:5173${NC}"
cd "$ROOT_DIR"
npx vite &
FRONTEND_PID=$!

echo ""
echo -e "${BLUE}▸ Both servers running. Press Ctrl+C to stop.${NC}"
echo ""

# Trap Ctrl+C to kill both
cleanup() {
  echo ""
  echo -e "${BLUE}▸ Shutting down...${NC}"
  kill $BACKEND_PID 2>/dev/null
  kill $FRONTEND_PID 2>/dev/null
  wait $BACKEND_PID 2>/dev/null
  wait $FRONTEND_PID 2>/dev/null
  echo -e "${GREEN}▸ Done.${NC}"
}
trap cleanup INT TERM

# Wait for either to exit
wait
