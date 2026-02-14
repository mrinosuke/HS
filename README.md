# HS - Termux Local Storage Server

A simple and lightweight local storage server built for Termux.  
Easily serve files from your Android device over the local network using HTTP.

---

## 🚀 Features

- Quick setup with a single bash script
- Serves files from the current directory
- Lightweight and runs directly in Termux
- Access files from any device on the same network via browser

---

## 📦 Installation

Run the following command in Termux to install and start the server:

```bash
apt update && apt install git -y && git clone https://github.com/mrinosuke/HS.git && cd HS && chmod +x s.sh && bash s.sh
