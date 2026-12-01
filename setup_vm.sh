#!/usr/bin/env bash
set -euo pipefail

# --- Configuration ---
SWAP_SIZE="2G"          # Change to 4G for heavier scraping workloads
SWAPPINESS="10"         # Prefer RAM; use swap only when needed

echo "=========================================="
echo "1. Updating system packages..."
echo "=========================================="
sudo apt update && sudo apt upgrade -y

echo "=========================================="
echo "2. Setting up ${SWAP_SIZE} Swap Space..."
echo "=========================================="
if swapon --show | grep -q "/swapfile"; then
    echo "Swapfile already active. Skipping."
else
    sudo fallocate -l "${SWAP_SIZE}" /swapfile
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile

    if ! grep -q "^/swapfile " /etc/fstab; then
        echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab > /dev/null
    fi

    sudo sysctl vm.swappiness="${SWAPPINESS}"
    if ! grep -q "^vm.swappiness=" /etc/sysctl.conf; then
        echo "vm.swappiness=${SWAPPINESS}" | sudo tee -a /etc/sysctl.conf > /dev/null
    fi
    echo "Swap configured successfully."
fi

echo "=========================================="
echo "3. Installing Core Tools, Python & Xvfb..."
echo "=========================================="
PY_VER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')

sudo apt install -y \
    git \
    curl \
    wget \
    unzip \
    tmux \
    htop \
    xvfb \
    build-essential \
    python3-pip \
    python3-venv \
    "python${PY_VER}-venv" \
    python3-setuptools

echo "=========================================="
echo "4. Installing Google Chrome (Stable)..."
echo "=========================================="
if command -v google-chrome >/dev/null 2>&1; then
    echo "Google Chrome already installed: $(google-chrome --version)"
else
    CHROME_DEB="/tmp/google-chrome-stable_current_amd64.deb"
    wget -q --show-progress -O "${CHROME_DEB}" https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
    sudo apt install -y "${CHROME_DEB}"
    rm -f "${CHROME_DEB}"
fi

echo "=========================================="
echo "5. Verification"
echo "=========================================="
echo "Memory & Swap:"
free -h
echo ""
echo "Installed Versions:"
echo "  Python : $(python3 --version)"
echo "  Git    : $(git --version)"
echo "  Chrome : $(google-chrome --version)"
echo "  Xvfb   : $(which Xvfb)"
echo "  tmux   : $(tmux -V)"
echo ""
echo "Setup complete! Ready to clone your repo and create a venv."