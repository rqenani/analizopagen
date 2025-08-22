# Analizator Listëpagesash - Backend i Sigurt (FastAPI)

Ky projekt zhvendos **gjithë logjikën** e përpunimit dhe analizës në **server**, që kodi yt të mos ekspozohet në frontend.

## Si ta nisesh lokalisht (Windows)

1. Shkarko ZIP-in dhe nxirre.
2. Hap `backend\start.bat` (dy klik). Ky skript krijon venv, instalon paketat dhe nis serverin.
3. Hap në shfletues: http://127.0.0.1:8000/
4. API Key default: `changeme` (ndryshoje te `.env` ose variablat e mjedisit).

## Endpoints

- `POST /api/parse` – pranon `{ text, analyzer_type: "PF"|"SHPK" }`, kthen `people` dhe `meta`.
- `POST /api/analyze` – pranon `{ analyzer_type, selected_index?, people }`, kthen rezultatet (tabelat/totalet dhe datasetet `bankData` & `fullData`).
- `POST /api/export` – pranon `{ export_type: "bank"|"full", analyzer_type, data }`, kthen CSV.

Të gjitha kërkojnë header: `x-api-key: <API_KEY>`.

## Deploy (Railway/Render/Docker)

- Ka `Dockerfile`. `API_KEY` dhe `ALLOWED_ORIGINS` vendosen si env vars.
- Monton `web/` si statik për testim lokal. Në prodhim rekomandohet ta shërbesh frontend-in nga CDN ose reverse-proxy.

## Siguria
- **API KEY** e detyrueshme (header).
- Kufizo `ALLOWED_ORIGINS` p.sh. `https://pamerak.al`.
- Opsionalisht shto rate limiting/proxy (Cloudflare).

Suksese!