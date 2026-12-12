# Treemurti Bot — नवीन मशीनवर Install / Update / Run (स्टेप बाय स्टेप)

हा गाईड Windows (PC किंवा AWS EC2 Windows) साठी आहे. **सुरुवात नेहमी PAPER मोडमध्ये करा** — पैसे लागत नाहीत, ऑर्डर जात नाही.

---

## भाग 1 — नवीन मशीनवर पहिल्यांदा Install

### स्टेप 1: Python install करा
1. https://www.python.org/downloads/ वरून **Python 3.10 किंवा नवीन** डाउनलोड करा.
2. Install करताना **"Add Python to PATH"** चेकबॉक्स **टिक** करा.
3. तपासा: `cmd` उघडून `python --version` टाइप करा.

### स्टेप 2: Time Zone सेट करा
- Windows Settings → Time & Language → Time zone = **(UTC+05:30) Chennai, Kolkata, Mumbai, New Delhi**.
- (EC2 वर हे विशेष महत्त्वाचे आहे.)

### स्टेप 3: झिप काढा
- `Treemurti_Traders_algo_clean.zip` एका सोप्या फोल्डरमध्ये Extract करा, उदा. `C:\algo\Treemurti_Traders_algo`
- फोल्डरच्या पाथमध्ये मराठी/स्पेस असलेली नावे टाळा.

### स्टेप 4: Virtual environment + packages
`cmd` (किंवा PowerShell) उघडा:
```
cd C:\algo\Treemurti_Traders_algo
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
(पॅकेजेस: dhanhq, pandas, numpy, requests, tzdata)

### स्टेप 5: ऑफलाइन टेस्ट (इंटरनेट/ब्रोकर लागत नाही)
```
python tests\test_offline.py
```
शेवटी **`ALL OK`** आले पाहिजे. नाही आले तर पुढे जाऊ नका — एरर मेसेज मला पाठवा.

### स्टेप 6: `config.json` भरा
Notepad मध्ये `config.json` उघडा:

| फील्ड | काय करायचे |
|---|---|
| `paper_mode` | **true** ठेवा (सुरुवातीला) |
| `accounts[0].client_id` | तुमचा Dhan Client ID |
| `accounts[0].access_token` | Dhan चा रोजचा token (खाली पहा) |
| `accounts[0].static_ip` | फक्त माहितीसाठी (LIVE साठी Dhan मध्ये नोंदणी हवी) |
| `telegram.enabled` | Alerts हवे असतील तर `true`, आणि `bot_token`, `chat_id` भरा |
| `ui.symbols` | कोणते symbols दाखवायचे/ट्रेड करायचे (NIFTY, BANKNIFTY, SENSEX, GOLD...) |
| `risk.stop_loss_pct / target_pct` | डिफॉल्ट 20 / 40 |
| `sizing.base_lots` | सुरुवातीला **1** |

**Dhan Access Token कसा मिळवायचा:** web.dhan.co → My Profile → DhanHQ Trading APIs → Generate Token.
⚠️ **हा token दर 24 तासांनी expire होतो** — रोज सकाळी 9:00 आधी नवीन token टाकावा लागतो.
सोपा मार्ग: Dashboard → **Profile & API** टॅब → token paste → Save (रीस्टार्ट लागत नाही).

### स्टेप 7: पहिला रन
```
venv\Scripts\activate
python main.py
```
- ब्राउझरमध्ये उघडा: **http://127.0.0.1:8080**
- फक्त डॅशबोर्ड बघायचा असेल (मार्केट बंद असतानाही): `python main.py --dashboard`
- ब्राउझर आपोआप उघडू नये असे हवे असेल: `python main.py --no-browser`
- थांबवण्यासाठी: टर्मिनलमध्ये `Ctrl + C`

### स्टेप 8: Dashboard तपासा
1. Header मध्ये mode **PAPER** दिसतो का?
2. "Profile & API" टॅबमध्ये token valid दिसतो का?
3. Symbol bar मध्ये हवे ते symbols टिक करा (टिक = paper trade, टिक नाही = फक्त WATCH).
4. 5-min candle चार्ट आणि Option Chain डेटा येतोय का ते पहा.

---

## भाग 2 — रोज आपोआप सुरू होण्यासाठी (Task Scheduler)
1. Task Scheduler → **Create Task** (Basic नाही).
2. General: नाव `TreemurtiAlgo`, **"Run whether user is logged on or not"**, **"Run with highest privileges"**.
3. Triggers → New → **Weekly, Mon–Fri, 09:00**.
4. Actions → Start a program → `C:\algo\Treemurti_Traders_algo\run_algo.bat`, **Start in:** `C:\algo\Treemurti_Traders_algo`.
5. Settings → "Stop the task if it runs longer than **8 hours**" (MCX symbols रात्री 23:30 पर्यंत चालवायचे असतील तर **16 तास**).
6. Task वर Right-click → **Run** करून एकदा टेस्ट करा.

Scanner (ऐच्छिक, फक्त alert): `run_scanner.bat` ~10:55 ला शेड्यूल करा.

⚠️ दररोज सकाळी token बदलायला विसरू नका; नाहीतर Auth fail होईल (Telegram वर alert येईल).

---

## भाग 3 — LIVE मोडकडे (फक्त आठवडे paper निकाल पाहिल्यावर!)
1. Dhan मध्ये **Static IP** whitelist करा (EC2 वर Elastic IP लावा).
2. `config.json` मध्ये `"paper_mode": false`.
3. **1 lot** ने सुरुवात करा. `multi.live_trading` फक्त मुख्य `instrument.symbol` साठी live ऑर्डर देतो; बाकी symbols watch/paper राहतात.
4. Naked option selling मध्ये **अमर्याद तोट्याचा धोका** आहे. शक्य असल्यास `"hedge": {"enabled": true, "offset_points": 300}` वापरा.

---

## भाग 4 — आहे त्या मशीनवर Update करणे (नवीन version आल्यावर)
1. Algo **बंद करा** (Ctrl+C / Task थांबवा). कोणतीही position open नसताना (मार्केट बंद झाल्यावर) अपडेट करा.
2. जुना फोल्डर **बॅकअप** घ्या (संपूर्ण कॉपी).
3. हे **स्वतःकडे ठेवा** (नवीन झिपने overwrite होऊ देऊ नका):
   - `config.json` (तुमचे credentials/settings)
   - `data\exclude.txt`, `data\universe.csv` (असल्यास)
   - `logs\paper_trades.csv` (ट्रेड जर्नल)
   - `positions_paper*.json` / `positions.json` (open position असल्यास — नाहीतर आवश्यक नाही)
4. नवीन झिप Extract करून फक्त `algo\`, `tests\`, `main.py`, `scanner.py`, `*.bat`, `README.md`, `requirements.txt` कॉपी करा.
5. नवीन `config.json` मध्ये काही नवीन setting असेल तर ती जुन्या `config.json` मध्ये मॅन्युअली जोडा (नवीन फाइलने जुनी बदलू नका).
6. पॅकेजेस अपडेट: 
   ```
   venv\Scripts\activate
   pip install -r requirements.txt --upgrade
   ```
7. `python tests\test_offline.py` → **ALL OK** आल्यावरच `python main.py`.

---

## भाग 5 — एका मशीनवरून दुसऱ्यावर हलवणे (Migration)
1. जुन्या मशीनवर algo बंद करा; open position नाही याची खात्री करा.
2. `config.json` आणि `logs\paper_trades.csv` कॉपी करा. (Dashboard → Trade History → **Download Backup CSV** हा आणखी एक मार्ग.)
3. नवीन मशीनवर **भाग 1** च्या स्टेप 1–5 करा, मग कॉपी केलेली `config.json` टाका.
4. Token नवीन काढा; LIVE असेल तर नवीन मशीनचा **Static IP** Dhan मध्ये whitelist करा.
5. **एकाच वेळी दोन मशीनवर एकच LIVE account चालवू नका** (डबल ऑर्डर होतील).

---

## भाग 6 — रोजचे वापराचे कमांड्स
| काम | कमांड |
|---|---|
| Algo + Dashboard | `python main.py` |
| फक्त Dashboard + Option Chain | `python main.py --dashboard` |
| Backtest | `python main.py --backtest --symbol NIFTY --strategy supertrend_macd --days 15 --tf 5` |
| Scanner (alert only) | `python scanner.py` (टेस्ट: `python scanner.py --once --anytime`) |
| ऑफलाइन टेस्ट | `python tests\test_offline.py` |

Backtest strategies: `supertrend_macd`, `supertrend`, `macd`, `ema_crossover`, `breaker_block`, `both`.

---

## भाग 7 — सामान्य समस्या आणि उपाय
| समस्या | उपाय |
|---|---|
| `python` ओळखत नाही | Python पुन्हा install करून "Add to PATH" टिक करा |
| `No module named ...` | `venv\Scripts\activate` करून `pip install -r requirements.txt` |
| "AUTH FAILED" / token error | नवीन Dhan token काढून Profile & API मध्ये टाका |
| "placeholder credentials ... skipped" | `config.json` मध्ये `YOUR_...` अजून बदललेले नाही |
| Dashboard उघडत नाही | पोर्ट 8080 दुसरा प्रोग्राम वापरतोय का ते पहा; `config.json → dashboard.port` बदला |
| Candle / LTP errors | `pip show dhanhq` ची version Dhan docs शी तपासा |
| चार्ट रिकामा | मार्केट बंद आहे किंवा token चुकीचा/expired आहे |
| Telegram alert येत नाही | `telegram.enabled: true`, token + chat_id तपासा; Profile & API मध्ये "Save & Send Test Alert" |

लॉग फाइल: `logs\supertrend_macd_live.log` (प्रत्येक candle, entry/exit कारण, ऑर्डर response, एरर इथे दिसतात).

---

## सुरक्षा सूचना
- `config.json` कोणालाही पाठवू नका/ऑनलाइन अपलोड करू नका (token आणि Telegram key आहेत).
- Dashboard `host` **127.0.0.1** च ठेवा. `0.0.0.0` करायचे असल्यास `password` सेट करा आणि EC2 Security Group मध्ये फक्त तुमचा IP परवानगीत ठेवा.
- हे सॉफ्टवेअर गुंतवणूक सल्ला नाही; आधी Backtest → आठवडे Paper → मग 1 lot Live.
