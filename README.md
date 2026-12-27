# AirBridge

Share files between one Windows PC and one Android browser on a trusted private Wi-Fi network. MIT licensed. Python 3.11+ recommended, tested on 3.13. All scripts, styles and QR generation run locally.

## Start on Windows

Install Python with the python command on PATH. Extract the source to a writable folder. Double-click start.bat. The launcher creates .venv and downloads packages on first use. Subsequent launches work offline. Alternatively, from PowerShell in the project folder:

    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
    .\.venv\Scripts\python -m airbridge

Keep the console open. If Windows asks, allow Python on private networks only. The PC dashboard opens automatically. If necessary copy the entire private dashboard URL from the console into the PC browser. Keep this URL secret.

1. Connect the phone to the same Wi-Fi. Scan the QR with the phone camera and open it in a browser. A code works once and expires after five minutes. Use New code to refresh it.
2. On Android tap the send area and select one or more files. The PC sees each proposed name and size. Approve or reject each one. Approved files save automatically to the displayed folder.
3. On Windows drop files or click to browse. Selecting files authorizes sharing them with the paired device. On Android tap Accept & download for each desired file. The browser streams it to its download location. Upload percentages appear in the sending tab. Use Android's download manager for download progress.
4. Keep sender tabs open until uploads finish. Disconnect on the PC revokes the phone and clears the list. Stop with Ctrl+C to invalidate all sessions and clean up temporary outgoing files.

## Settings

Set environment variables before launching. Defaults are automatic IPv4 route selection, port 8765 and Received and Cache under your user Downloads\AirBridge folder. For example in PowerShell:

    $env:AIRBRIDGE_IP = "192.168.1.23"
    $env:AIRBRIDGE_PORT = "8765"
    $env:AIRBRIDGE_INBOX = "D:\Transfers\Received"
    $env:AIRBRIDGE_CACHE = "D:\Transfers\Cache"
    .\start.bat

Use the PC's actual Wi-Fi IPv4 address from ipconfig if a VPN or Ethernet route is selected. Choose private writable directories outside the project and any web root. Check firewall settings and guest Wi-Fi client isolation if pairing fails. Internet access is unnecessary once installed.

## Scope and security

- Plain HTTP. Network observers may read files or steal credentials. Only use a trusted private LAN. Never forward this port or expose it publicly.
- The server listens on loopback and the selected IPv4 address. The PC uses a random tab credential plus a loopback check. The phone exchanges the random QR fragment for an HttpOnly SameSite session cookie. Whoever scans first can access the PC files offered during that session. Disconnect if an unexpected device pairs.
- Only explicitly staged outgoing items are available for authenticated download. No directory browsing. Received names are sanitized, duplicates numbered and partial uploads excluded from the completed list. Check file types and trust the sender before opening anything.
- One server process, one phone, 500 offers per session, 10 GiB per file. No resume for interrupted uploads. Reselect interrupted files. Disconnect blocks new requests but cannot recall downloaded data or reliably stop a download already underway. Outgoing copies consume disk space until shutdown. A crash may leave cache files or .part files behind.
- No native apps, cloud relay, persistent accounts or background Android service.

## Test

From the project folder:

    .\.venv\Scripts\python -m pip install -r requirements-dev.txt
    .\.venv\Scripts\python -m pytest -q

Tests use temporary storage and simulated clients. For a device check, pair over Wi-Fi, send two files each way, reject one phone offer and verify it never appears on disk. Repeat a filename to check numbering. Compare original and returned copies with Get-FileHash. Disconnect and verify that the phone loses access and the original QR cannot pair again.

## Layout

- airbridge/__main__.py selects the address and launches Uvicorn.
- airbridge/server.py implements sessions, approval and streamed transfers.
- airbridge/storage.py handles Windows-safe names and collision protection.
- airbridge/static contains the shared responsive browser interface.
- tests/test_bridge.py exercises both roles and access checks.

