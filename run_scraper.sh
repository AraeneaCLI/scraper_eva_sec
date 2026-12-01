#!/usr/bin/env bash
set -euo pipefail

SESSION="scraper"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# If the session already exists, attach to it instead of creating a duplicate
if tmux has-session -t "$SESSION" 2>/dev/null; then
    echo "Session '$SESSION' is already running. Attaching..."
    tmux attach-session -t "$SESSION"
    exit 0
fi

# 1. Start new detached tmux session and run Convex dev in Pane 0 (Left)
tmux new-session -d -s "$SESSION" -c "$PROJECT_DIR"
tmux send-keys -t "$SESSION:0.0" "npx convex dev" C-m

# 2. Split horizontally and run main.py in Pane 1 (Right)
tmux split-window -h -t "$SESSION:0" -c "$PROJECT_DIR"
tmux send-keys -t "$SESSION:0.1" "source venv/bin/activate && python3 main.py" C-m

# Optional: uncomment the line below instead of the one above to auto-shutdown EC2 after main.py finishes
# tmux send-keys -t "$SESSION:0.1" "source venv/bin/activate && python3 main.py && sudo shutdown -h now" C-m

# 3. Focus the scraper pane and attach to the session
tmux select-pane -t "$SESSION:0.1"
tmux attach-session -t "$SESSION"