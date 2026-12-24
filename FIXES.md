# XNF CRAFTS — FIXES (2026-12-24)

Scan me jo bugs mile + jo fix kiye, sab yahan listed hain.
Files badle: `webapp/runner.py`, `webapp/billing.py`, `webapp/jobqueue.py` (+ `.env` me sirf nayi tuning keys comment form me).

---

## 1) Accounts kuch time baad "offline" ho jate the — ROOT CAUSE (fix in `runner.py`)

### 1a. 30-minute login storm (sabse bada reason)
Purana code me har account ka MajorLogin session 1800s (30 min) par **ek hi time** expire hota tha.
600 accounts ~ek saath login hue → 30 min baad **600 login ek saath** → Garena OAuth
`429 too_many_requests` → har account `status="offline"` + 10 baar 429 milne par account
**poore session ke liye skip** ho jata tha. Isi liye ~30 min baad "sab offline" + playing count gir jata tha.

Fix:
- Session TTL ab `XNF_SESSION_TTL` (default 5400s = 90 min) + **per-account random jitter**
  (`XNF_SESSION_TTL_JITTER` 0–1800s) → refresh sab ek saath nahi hota.
- 429 par account **offline nahi hota** aur **skip nahi hota** — status `idle` (waiting to rejoin),
  global cooldown ke baad wahi account retry karta hai.
- Naya **global login pacer** (`GLOBAL_PACER`): ek process ke saare jobs ek hi IP share karte hain,
  ab login starts globally pace hote hain aur ek 429 cooldown sab par lagta hai (pehle har runner
  apna apna pace kar raha tha, ek dusre ke saath 429 trade karte the).

### 1b. 10 fail par account ko session se drop kar dena
`_bot_loop` me `max_fails = max(5, min(10, rounds))` → 10 consecutive fail par account
"skipping this session" → wapas nahi aata tha.
Fix: `XNF_MAX_FAILS_PER_RUN` (default **50**, 30s backoff cap) — yani ~25 min tak retry karta hai,
tab jaake skip. `0` set karo to kabhi skip nahi karega. Success par counter reset (pehle jaisa).

### 1c. Transient error par bhi "Offline" chip
Pehle: 429, timeout, "no UDP server", join timeout — sab par status `offline`.
Ab:
- transient (429 / timeout / UDP / TCP) → `idle` (UI me "Online", waiting to rejoin)
- sirf consecutive hard failures (JWT / MajorLogin, `XNF_HARD_OFFLINE_STREAK` = 3) par `offline`
- account phir bhi retry karta rehta hai, join hote hi `online` ho jata hai.

### 1d. Dead room me match_time tak pada rehna
Agar server bot ko room se nikaal deta tha, purana loop `match_time` (default 150s) khatam hone tak
"dead room" me hi chips bhjata rehta tha — account practically offline tha magar code ko pata nahi chalta.
Fix: `XNF_UDP_DEAD_AFTER` (default 60s) tak koi packet na aaye to turant room chhod ke rejoin karta hai.

### 1e. Duplicate ping / idle keep-alive tasks
`_udp_phase` me `ping_task` aur `idle_task` **do baar** create ho rahe the (hello se pehle aur baad me).
Pehle wale tasks kisi ke paas reference nahi tha, cancel bhi nahi hote the → double ping/idle traffic
aur task leak (600 bots × har round). Fix: sirf ek baar, hello ke baad.

---

## 2) "Running bahut kam hote h" — fix

### 2a. Per-runner thread explosions
Har Runner apna `ThreadPoolExecutor` (login + like) banata tha: ~25–40 threads per job.
Embedded worker capacity 50 → 50 jobs = **2000+ threads** → `can't start new thread` / memory pressure →
bots crash/offline.
Fix: process-wide **shared pools** (`login_pool()`, `like_pool()`), size `XNF_GLOBAL_LOGIN_THREADS` (128)
aur `XNF_GLOBAL_LIKE_THREADS` (32). Pool runner ke end par shutdown nahi hote (doosre jobs use karte hain).

### 2b. Auto-ban (bahut bada leak) — `billing.py`
`mark_banned_accounts()` har 60s pool monitor me chalta tha aur `last_error` me
`"banned"`, `"ban "`, `"not exist"` jaisa **koi bhi** shabd mile to ID ko permanently
`banned` kar deta tha + pool ID ko bhi banned. Ek 429/timeout message bhi galat ban ka reason ban jata tha
— isse har cycle me IDs permanently girti thi.
Fix: sirf clear permanent-ban phrases (`account is banned`, `permanently banned`,
`account not exist`, `account closed`, ...) aur wo bhi **fail_streak >= 3** hone par.
Transient words (429/timeout/connection/http 5xx/temporarily/rate limit) par kabhi ban nahi.

### 2c. Writer queue silently dropping writes
DB writer queue full hone par status/log writes chup-chaap drop ho rahe the (status stuck).
Fix: 1s tak block ho ke wait karta hai, phir drop (aur `_dropped` counter). Batch size 1000 → 2000.

### 2d. Status map 2000 IDs tak seemit
`user_account_statuses(limit=2000)` — 1800+ IDs wale plan me kuch accounts ka live status UI me
aa hi nahi raha tha. Fix: limit 20000.

---

## 3) Chhoti cheezein
- `_udp_phase` ke `finally` + success path me `status="idle"` do baar likha ja raha tha — duplicate write hata diya.
- `runner.py` me `random` import add kiya (jitter ke liye).
- `webapp/jobqueue.py`, `webapp/billing.py`, `webapp/runner.py` par `py_compile` clean.

---

## 4) Deploy kaise karein
1. `.env` ko **na** overwrite karo (is zip me aapka `.env` waisa hi hai, sirf niche comment form me nayi keys add ki hain).
2. Is zip me `webapp/instance/` **nahi** hai (aapka live DB / secret_key / logs safe rahe).
3. Panel me unarchive karo → `bash start.sh` (ya `python main.py`).
4. Naye env knobs (optional, default already theek):
   ```
   XNF_SESSION_TTL=5400
   XNF_SESSION_TTL_JITTER=1800
   XNF_UDP_DEAD_AFTER=60
   XNF_MAX_FAILS_PER_RUN=50
   XNF_GLOBAL_LOGIN_THREADS=128
   XNF_GLOBAL_LIKE_THREADS=32
   ```

## 5) Test note
Ye code sirf static check (py_compile / pyflakes) se verify hua hai — sandbox me aapka
live environment (Garena network + aapka DB) nahi hai, isliye **real run test aapko panel par
karna hoga**. Deploy ke baad pehle ek chhote batch (20–50 IDs, 2-3 rounds) par Start karke
logs dekh lo, phir bara run chalao.

---

## 6) Public host support (Railway / Render) — 2026-12-24

Pehle app sirf `SERVER_PORT` (Pterodactyl) dekhta tha aur local par `127.0.0.1:5000` par bind hota tha —
Railway/Render par `PORT` env aata hai, is liye service "no open ports" / health check fail deti thi.

Changes:
- **Port/host detection** (`webapp/app.py` → `main()`): `PORT` → `SERVER_PORT` →
  `RAILWAY_TCP_APPLICATION_PORT` → 5000. Host: `XNF_HOST` → `SERVER_HOST` →
  hosted platform par **0.0.0.0** → warna **127.0.0.1**. Localhost wala behaviour waisa hi hai.
- **`/healthz` + `/health`** (no auth): DB ping karke `{"status":"ok","db":true}` (200) ya 503.
  Railway/Render ka healthcheck isi par lagta hai.
- **Data dir env**: `XNF_DATA_DIR` / `DATA_DIR` / `RAILWAY_VOLUME_MOUNT_PATH` → DB, `secret_key`,
  QR cache sab wahi. `XNF_DB_PATH` explicit file ke liye. Naya volume lagne par pehli boot me
  purani `webapp/instance/xnfcrafts.db` copy ho jati hai (data loss nahi).
  `runner.py` / `jobqueue.py` dono ab same env path use karte hain (pehle runner hardcoded tha).
- **HTTPS auto**: Railway/Render env detect hote hi `SESSION_COOKIE_SECURE` on + `ProxyFix`
  (X-Forwarded-Proto/Host) lag jata hai → login/redirects sahi https URL banate hain.
- **PUBLIC_BASE_URL auto**: `RAILWAY_PUBLIC_DOMAIN` / `RENDER_EXTERNAL_URL` se default set ho jata hai
  (FamPay webhook ka URL Settings me daalna phir bhi zaroori hai).
- **RAM auto-tune**: 512MB–2GB instance par `XNF_EMBEDDED_CAPACITY` khud 1–3 ho jata hai aur
  login/join concurrency + thread pools chhote (pehle 50 jobs × 600 bots = OOM → "offline").
  Bade server par purane default (50) hi rehte hain. `XNF_AUTO_TUNE=0` se band.
- **Deploy files**: root `requirements.txt`, `Procfile`, `railway.json`, `render.yaml`, `Dockerfile`,
  `.dockerignore`, `.gitignore`, `runtime.txt`, `.python-version`, `DEPLOY-HOSTING.md` (step-by-step).
- `main.py` ka `pip install --user` ab fail-safe hai (read-only container par crash nahi karta).

Deploy steps + env variables: **`DEPLOY-HOSTING.md`** dekho.
