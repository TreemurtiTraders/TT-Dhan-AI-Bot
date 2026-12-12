# Treemurti Bot — App Setup गाइड (Windows)

पहले हमेशा `config.json` में `"paper_mode": true` रखकर टेस्ट करें।

## तरीका 1 — One-click (सबसे आसान)
1. Python 3.10+ इंस्टॉल करें (python.org) और "Add Python to PATH" टिक करें।
2. `Install.bat` पर डबल-क्लिक करें → venv + libraries + Desktop shortcut बन जाएगा।
3. `config.json` में Dhan `client_id` / `access_token` भरें।
4. Desktop के "Treemurti Bot" शॉर्टकट (या `Start_App.bat`) से चलाएँ → ब्राउज़र में डैशबोर्ड खुलेगा।

## तरीका 2 — Standalone .exe (Python के बिना चलने वाला)
1. पहले `Install.bat` चलाएँ (एक बार)।
2. `build_exe.bat` चलाएँ → `dist\Treemurti_Algo\Treemurti_Algo.exe` बनेगा।
3. उसी फ़ोल्डर की `config.json` में अपनी keys भरें और `.exe` चलाएँ।
   (फ़ोल्डर को दूसरे PC पर कॉपी करके भी चला सकते हैं।)

## तरीका 3 — Windows Installer (Treemurti_Algo_Setup.exe)
1. Inno Setup 6 इंस्टॉल करें: https://jrsoftware.org/isinfo.php
2. `build_setup.bat` चलाएँ → `installer_output\Treemurti_Algo_Setup.exe` बनेगा।
3. यही एक फ़ाइल दूसरे PC को दें: Next → Next → Finish, Desktop शॉर्टकट मिलेगा।
   अपडेट करने पर आपकी `config.json` नहीं मिटती।

## ज़रूरी
- असली keys वाली `config.json` किसी को शेयर न करें; installer बनाने से पहले keys खाली/placeholder रखें।
- Logs और डेटा exe/ऐप फ़ोल्डर के `logs\` और `data\` में सेव होते हैं।
- पोर्ट बदलना हो तो `config.json` → `dashboard.port`।
