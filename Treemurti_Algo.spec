# PyInstaller spec - build with build_exe.bat  (output: dist\Treemurti_Algo\Treemurti_Algo.exe)
# One folder, three programs sharing the same libraries:
#   Treemurti_Algo.exe          main algo + dashboard
#   Treemurti_StockFutures.exe  Top gainers/losers -> Rule-Based setup -> stock futures PAPER bot (or --scan-only)
#   Treemurti_StockBacktest.exe stock futures backtest (needs valid token in config.json)
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

datas = collect_data_files("tzdata") + collect_data_files("dhanhq")
hidden = collect_submodules("dhanhq") + collect_submodules("algo") + ["main", "scanner", "zoneinfo"]

a = Analysis(["app.py"], pathex=["."], datas=datas, hiddenimports=hidden, excludes=["tkinter"])
b = Analysis(["stock_futures_main.py"], pathex=["."], datas=datas, hiddenimports=hidden, excludes=["tkinter"])
c = Analysis(["stock_futures_backtest_main.py"], pathex=["."], datas=datas, hiddenimports=hidden, excludes=["tkinter"])
pa, pb, pc = PYZ(a.pure), PYZ(b.pure), PYZ(c.pure)
ea = EXE(pa, a.scripts, [], exclude_binaries=True, name="Treemurti_Algo", console=True)
eb = EXE(pb, b.scripts, [], exclude_binaries=True, name="Treemurti_StockFutures", console=True)
ec = EXE(pc, c.scripts, [], exclude_binaries=True, name="Treemurti_StockBacktest", console=True)
coll = COLLECT(ea, a.binaries, a.datas, eb, b.binaries, b.datas, ec, c.binaries, c.datas, name="Treemurti_Algo")
