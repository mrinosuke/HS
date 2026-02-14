#!/bin/bash

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}[+] Check python${NC}"
sleep 1

if command -v python3 &>/dev/null; then
    echo -e "${GREEN}[✓] Python${NC}"
    sleep 1
else
    echo -e "${RED}[!] Python${NC}"
    sleep 1
    echo -e "${YELLOW}[+] Installing Python3...${NC}"
    sleep 1
    apt update && apt install python3 -y
    sleep 1
fi

echo -e "${YELLOW}[+] Installing required pip packages...${NC}"
sleep 1
pip install Flask werkzeug humanize
sleep 1

echo -e "${YELLOW}[+] Setting up alias in .bashrc...${NC}"
sleep 1
if grep -q "alias HS=" ~/.bashrc; then
    echo -e "${YELLOW}[!] Alias 'HS' already exists in .bashrc${NC}"
    sleep 1
else
    echo "alias HS='cd ~ && cd HS && python3 hserver.py'" >> ~/.bashrc
    echo -e "${GREEN}[✓] Alias 'HS' added successfully!${NC}"
    sleep 1
    echo -e "${YELLOW}[+] Please run: source ~/.bashrc${NC}"
    sleep 1
fi


termux-setup-storage
