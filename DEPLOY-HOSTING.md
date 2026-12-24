# XNF CRAFTS — Localhost + Public Host (Railway / Render) Deploy Guide

Ab code **dono tarah** chalta hai:

| Mode | Kaise | Kaunsa port |
|---|---|---|
| Localhost / VPS | `python main.py` (kuch env na ho) | `127.0.0.1:5000` |
| Railway | `PORT` Railway deta hai | `0.0.0.0:$PORT` (auto) |
| Render | `PORT` Render deta hai (default 10000) | `0.0.0.0:$PORT` (auto) |
| Pterodactyl panel | `SERVER_PORT` / `SERVER_HOST` | `0.0.0.0:$SERVER_PORT` |

Port ka order: `PORT` → `SERVER_PORT` → `RAILWAY_TCP_APPLICATION_PORT` → 5000.
Host ka order: `XNF_HOST` → `SERVER_HOST` → hosted (0.0.0.0) → localhost (127.0.0.1).
**Health check:** `GET /healthz` → `{"status":"ok","db":true}` (no login).

---

## 1) Railway (recommended for 24x7 bot runs)

**Zip se deploy (bina GitHub):**
```bash
npm i -g @railway/cli          # ya: curl -fsSL cli.new | sh
railway login
cd XNF-CRAFTS                  # zip extract karke is folder me jao
railway init                   # naya project
railway up                     # poora folder upload + build
railway domain                 # public URL generate
```

**GitHub se:** repo push karo → Railway → **New Project → Deploy from GitHub** → repo choose.
`railway.json` already included hai (startCommand = `python main.py`, healthcheck = `/healthz`).

**Zaroori Variables (Railway → Variables):**
```
XNF_DATA_DIR=/data          # volume ka mount path (DB + secret key + QR)
XNF_HTTPS=1                 # https cookie (Railway par auto-detect bhi hota hai)
XNF_ADMIN_USER=admin        # optional: pehla admin seed karne ke liye
XNF_ADMIN_PASSWORD=<8+ char>
```
Optional tuning:
```
XNF_EMBEDDED_CAPACITY=1     # 512MB plan par 1, 2GB par 3, 8GB+ par 50
XNF_LOGIN_CONCURRENCY=32
XNF_JOIN_CONCURRENCY=64
XNF_TG_BOT=1                # Telegram backup bot on/off
```

**Volume (bahut zaroori):** Railway → service → **Volumes → Add Volume**, mount path `/data`.
Bina volume ke har redeploy par SQLite DB + secret key reset ho jayega
(sab accounts/settings gayab). Volume lagne ke baad `XNF_DATA_DIR=/data` daal do —
pehli boot par purani DB `/data/xnfcrafts.db` par copy ho jati hai.

**Networking:** Settings → Networking → **Generate Domain** → mila `*.up.railway.app`
kholein. Usi URL ko admin → Settings → **Public site URL** me daal dein (FamPay webhook ke liye):
```
https://<your-app>.up.railway.app/webhook/famgateway
```

---

## 2) Render

1. GitHub repo push karo.
2. Render → **New → Web Service** → repo connect.
3. Render `render.yaml` khud padh lega, ya manually:
   - Runtime: **Python 3**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python main.py`
   - Health Check Path: `/healthz`
4. Environment variables:
   ```
   PYTHON_VERSION=3.11.9
   XNF_HTTPS=1
   XNF_DATA_DIR=/var/data        # (disk lagne par)
   ```
5. **Disk** (DB persist karne ke liye): Render disk sirf paid plan par milta hai →
   mount path `/var/data`, `XNF_DATA_DIR=/var/data`.
   **Free plan par:** filesystem ephemeral hai — har deploy/restart par DB naya.
6. **Free instance 15 min inactivity ke baad sleep** hota hai → bots band ho jayenge.
   24x7 bot run ke liye Render paid instance ya Railway use karo.

---

## 3) Pterodactyl / normal VPS (pehle jaisa)

```bash
bash start.sh      # ya: python main.py
```
Kuch nahi badla — `SERVER_PORT` auto detect hota hai, `0.0.0.0` bind hota hai.

---

## 4) Pehli baar khulne par
1. `https://<host>/admin/setup` → admin account banao
   (ya `XNF_ADMIN_USER` + `XNF_ADMIN_PASSWORD` env se auto-seed).
2. Settings → FamPay key, Telegram bot token, prices, public site URL.
3. ID Pool → IDs upload → Start.

## 5) Deploy se pehle checklist
- [ ] `requirements.txt` root me hai (already added) — Railway/Render isi se install karte hain.
- [ ] Volume lagaya + `XNF_DATA_DIR` set kiya (warna data reset).
- [ ] `/healthz` 200 return kar raha hai.
- [ ] Public URL admin → Settings → Public site URL me daala (QR payment webhook).
- [ ] 512MB instance par `XNF_EMBEDDED_CAPACITY` chhota rakho (auto-detect bhi karta hai).
