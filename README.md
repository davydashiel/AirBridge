# 🌉 AirBridge

**Private, local-network file sharing between a Windows PC and an Android browser.**

AirBridge pairs devices over the same trusted Wi-Fi network and lets each side send selected files after approval. The app is designed to run locally: its Python server, browser interface, styles, and QR-code generation stay on your PC.

## ✨ Highlights

- 🔗 Pair an Android browser with a PC using a one-time QR invite.
- ⏱️ Pairing invites expire after five minutes and can be reset.
- ✅ The receiving PC approves or rejects incoming files.
- 📤 Send files in either direction between the paired devices.
- 📊 Show transfer status and upload progress.
- 📁 Store received files in a configurable local folder.
- 📴 No cloud account or external transfer service required.

## 🖥️ Requirements

- Windows PC
- Python 3.11 or newer
- Android phone with a modern browser
- Both devices connected to the same trusted private Wi-Fi network

## 🚀 Run on Windows

1. Install Python and make sure the `python` command is available in PowerShell.
2. Extract this repository to a folder you can write to.
3. Double-click `start.bat`.
4. Keep the console window open while transferring files.
5. Scan the QR code with the Android phone and open the link in its browser.

The first launch creates a local `.venv` and installs packages. Later launches use that environment.

### Run manually

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m airbridge
```

## ⚙️ Configuration

AirBridge reads optional environment variables before startup:

| Variable | Default / purpose |
| --- | --- |
| `AIRBRIDGE_IP` | Automatically selected local IPv4 address |
| `AIRBRIDGE_PORT` | `8765` |
| `AIRBRIDGE_INBOX` | Received files folder under Downloads\AirBridge |
| `AIRBRIDGE_CACHE` | Temporary outgoing cache under Downloads\AirBridge |

PowerShell example:

```powershell
$env:AIRBRIDGE_IP = "192.168.1.23"
$env:AIRBRIDGE_PORT = "8765"
$env:AIRBRIDGE_INBOX = "D:\Transfers\Received"
$env:AIRBRIDGE_CACHE = "D:\Transfers\Cache"
.\start.bat
```

Use the PC's actual Wi-Fi IPv4 address from `ipconfig` when automatic route selection chooses the wrong adapter.

## 🔐 Security notes

- AirBridge currently uses plain HTTP. Use it only on a trusted private LAN; network observers may be able to read traffic.
- Never port-forward the server or expose it to the public internet.
- Keep the private PC dashboard URL secret. It contains a local access credential.
- The QR invite is single-use and expires after five minutes.
- Disconnect or reset the session if an unexpected device pairs.
- Choose storage directories outside the project folder and outside any public web root.

## 🧪 Development

Install development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

The tests live in `tests/`. Keep generated environments, caches, and received files out of version control.

## 📦 Repository layout

```text
AirBridge/
├── airbridge/
│   ├── static/       # Browser UI, JavaScript and CSS
│   ├── server.py     # Local FastAPI application
│   ├── storage.py    # Safe filename and file publication helpers
│   └── __main__.py   # Network setup and application launcher
├── tests/
├── requirements.txt
├── requirements-dev.txt
└── start.bat
```

## 📄 License

MIT — see [LICENSE](LICENSE).

---

Made by [@davydashiel](https://github.com/davydashiel) · [Portfolio](https://davydashiel.vercel.app)
