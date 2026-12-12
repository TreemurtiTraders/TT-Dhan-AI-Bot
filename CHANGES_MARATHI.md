# बदल (Changes)
- Portfolio टॅब: Order book (today) + CSV डाउनलोड
- Open positions / Trade history: Remark (Strategy) कॉलम
- Trade CSV: strategy, remark कॉलम (जुनी CSV आपोआप अपग्रेड)
- वरच्या बारमध्ये: Start algo / Pause algo / Stop algo
- Install_Online.bat + setup/Treemurti_Setup_Online.iss (Python + libraries आपोआप install करणारा installer)

- Scanner टॅब: Index list (index/F&O यादी, Advances/Declines, Top 5 Gainers/Losers, index वर क्लिक -> स्टॉक्स)
- algo/div_fvg.py: MACD Divergence + FVG retest strategy बॅकटेस्ट (python -m algo.div_fvg candles.csv)
- Breaker Blocks [V1] strategy (algo/breaker_v1.py): config.json मध्ये "strategy_mode": "breaker_block"; spot बॅकटेस्ट: python -m algo.breaker_v1 candles.csv

लक्षात ठेवा:
- Order book मध्ये फक्त algo ने पाठवलेले orders दिसतात (Dhan वर हाताने टाकलेले नाहीत). हवे असल्यास dhan.get_order_list() ने जोडता येईल.
- Order book रोज नवीन दिवशी रिकामे होते; backup JSON आणि Order Book CSV मधून जतन करा.
- सध्या एकच strategy (Supertrend + MACD); दुसरी जोडल्यास _remark() बदला.
- बदलानंतर algo restart करा आणि browser मध्ये Ctrl+F5 दाबा.
