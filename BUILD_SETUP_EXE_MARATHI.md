# Setup.exe कसे बनवायचे (Windows PC वर)

Setup.exe फक्त Windows वर बनतो. म्हणून हे एकदाच तुमच्या Windows PC वर करा.

1. Python 3.10+ इन्स्टॉल करा (py launcher सह) आणि **Install.bat** चालवा (venv बनते).
2. **Inno Setup 6** इन्स्टॉल करा: https://jrsoftware.org/isinfo.php
3. `build_setup.bat` वर डबल-क्लिक करा. तो आधी PyInstaller ने `dist\Treemurti_Algo\` बनवतो
   (3 exe: Treemurti_Algo, Treemurti_StockFutures, Treemurti_StockBacktest), मग Inno Setup ने installer बनवतो.
4. तयार फाइल: `installer_output\Treemurti_Algo_Setup.exe` (Next > Next > Finish).

इन्स्टॉल झाल्यावर `config.json` मध्ये Dhan client_id / access_token भरा. config.json अपडेटवर पुसला जात नाही.
Start Menu मध्ये: Treemurti Bot, Stock Futures (Paper), Stock Futures - Scan only, Stock Futures - Backtest.

टीप: config.json मध्ये तुमचे खरे टोकन असताना तयार केलेला Setup.exe इतरांना देऊ नका (टोकन आत जाईल).

## Installation path निवडणे
Setup.exe चालवल्यावर "Select Destination Location" पान येते. तिथे Browse करून हवा फोल्डर निवडा (उदा. D:\Treemurti).
बॉट त्याच फोल्डरमधून चालतो (config.json, logs, data सगळे तिथेच). शेवटी "Start Treemurti Bot now" टिक करून थेट सुरू करता येतो.
Program Files मध्ये ठेवायचे असल्यास सुरुवातीला येणाऱ्या डायलॉगमध्ये "Install for all users" निवडा.
