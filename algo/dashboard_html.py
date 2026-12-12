PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Treemurti Bot</title>
<script>try{var _th=localStorage.getItem("theme");if(_th!="light"&&_th!="dark")_th=matchMedia("(prefers-color-scheme: light)").matches?"light":"dark";document.documentElement.setAttribute("data-theme",_th)}catch(e){document.documentElement.setAttribute("data-theme","dark")}</script>
<style>
:root{--bg:#0d1117;--card:#161b22;--line:#30363d;--tx:#e6edf3;--mut:#8b949e;--g:#3fb950;--r:#f85149;--y:#d29922;--b:#58a6ff;
 --tvbg:#131722;--tvbar:#1e222d;--tvgrid:#222631;--tvsep:#2a2e39;--tvup:#089981;--tvdn:#f23645;--tvblue:#2962ff;--tvtx:#d1d4dc;
 --bg2:#0d1117;--el:#21262d;--bar:#0f141a;--hl:var(--hl);--itm:#ffffff08;--pre:#c9d1d9;--onb:#0d1117;color-scheme:dark}
:root[data-theme=light]{--bg:#f4f6f9;--card:#ffffff;--line:#d0d7de;--tx:#1f2328;--mut:#59636e;--g:#1a7f37;--r:#cf222e;--y:#9a6700;--b:#0969da;
 --tvbg:#ffffff;--tvbar:#f8f9fd;--tvgrid:#eef0f5;--tvsep:#e0e3eb;--tvup:#089981;--tvdn:#f23645;--tvblue:#2962ff;--tvtx:#131722;
 --bg2:#f6f8fa;--el:#eaeef2;--bar:#eef1f5;--hl:#0969da1a;--itm:#00000007;--pre:#24292f;--onb:#ffffff;color-scheme:light}
:root[data-theme=light] .paper{color:#9a6700;border-color:#9a6700}
:root[data-theme=light] .BULL{background:#1a7f3722}:root[data-theme=light] .BEAR{background:#cf222e22}:root[data-theme=light] .NEUTRAL{background:#59636e22}
:root[data-theme=light] .chip.go{background:#1a7f3722}:root[data-theme=light] .chip.no{background:#cf222e22}
:root[data-theme=light] .sc.on{background:#1a7f3722}
:root[data-theme=light] .coat .act{color:#fff}
*{box-sizing:border-box}html{overflow-y:scroll}body{margin:0;background:var(--bg);color:var(--tx);font:13px/1.4 -apple-system,Segoe UI,Roboto,sans-serif}
header{display:flex;flex-wrap:wrap;gap:10px;align-items:center;padding:10px 16px;border-bottom:1px solid var(--line);background:var(--card);position:sticky;top:0;z-index:5}
h1{font-size:16px;margin:0 8px 0 0}.badge{padding:2px 9px;border-radius:10px;font-weight:600;font-size:12px;border:1px solid var(--line)}
.paper{color:var(--y);border-color:var(--y)}.live{color:var(--r);border-color:var(--r)}.ok{color:var(--g)}.bad{color:var(--r)}.mut{color:var(--mut)}
.grid{display:grid;gap:12px;padding:12px 16px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px;min-width:0}
.k{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.04em}.v{font-size:22px;font-weight:700;margin-top:2px}
.row{display:grid;gap:12px;padding:0 16px 12px;grid-template-columns:minmax(0,2fr) minmax(0,1fr)}@media(max-width:900px){.row{grid-template-columns:minmax(0,1fr)}}
canvas{width:100%;display:block}h3{margin:0 0 8px;font-size:13px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
.zb{padding:3px 9px;font-size:12px;line-height:1.2}
.zb.off{opacity:.5;text-decoration:line-through}
.tv-card{background:var(--tvbg);border:1px solid var(--tvsep);border-radius:8px;overflow:hidden;padding:0!important}
.tv-top{display:flex;gap:6px;align-items:center;flex-wrap:wrap;padding:6px 10px;background:var(--tvbar);border-bottom:1px solid var(--tvsep)}
.tv-sym{font-weight:700;font-size:13px;color:var(--tvtx);margin:0;letter-spacing:.02em;text-transform:none}
.tv-tfs{display:inline-flex;gap:2px;background:var(--tvbg);padding:2px;border-radius:5px;border:1px solid var(--tvsep)}
.tv-tf{background:transparent;border:none;color:var(--mut);padding:3px 7px;font-size:11.5px;border-radius:4px;font-weight:600}
.tv-tf:hover{color:var(--tvtx);background:var(--tvsep)}
.tv-tf.on{background:var(--tvblue);color:#fff}
.tv-dd{position:relative;display:inline-block}
.tv-menu{position:absolute;top:100%;left:0;margin-top:4px;min-width:210px;background:var(--tvbar);border:1px solid var(--tvsep);border-radius:6px;padding:6px;z-index:40;box-shadow:0 8px 24px rgba(0,0,0,.45);display:none}
.tv-menu.open{display:block}
.tv-mi{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:5px 8px;border-radius:4px;cursor:pointer;font-size:12px;color:var(--tvtx)}
.tv-mi:hover{background:var(--tvsep)}
.tv-mi.off{opacity:.5}
.tv-body{display:flex;align-items:stretch;background:var(--tvbg);min-height:0;flex:1}
.tv-left{width:40px;flex:0 0 40px;background:var(--tvbar);border-right:1px solid var(--tvsep);display:flex;flex-direction:column;align-items:center;padding:6px 0;gap:4px}
.tv-tool{width:30px;height:30px;padding:0;display:flex;align-items:center;justify-content:center;background:transparent;border:1px solid transparent;border-radius:5px;color:var(--mut);font-size:14px;cursor:pointer}
.tv-tool:hover{background:var(--tvsep);color:var(--tvtx);border-color:transparent}
.tv-tool.on{background:rgba(41,98,255,.18);color:var(--tvblue);border-color:rgba(41,98,255,.45)}
.tv-tsep{width:22px;height:1px;background:var(--tvsep);margin:2px 0}
.tv-panes{flex:1;min-width:0;display:flex;flex-direction:column;background:var(--tvbg)}
.tv-wrap{position:relative;background:var(--tvbg)}.tv-sub{position:relative;background:var(--tvbg);border-top:1px solid var(--tvsep)}
.tv-leg{position:absolute;top:6px;left:8px;display:flex;flex-wrap:wrap;gap:5px;align-items:center;pointer-events:none;z-index:3;max-width:calc(100% - 82px)}
.tv-pill{pointer-events:auto;display:inline-flex;align-items:center;gap:4px;padding:2px 7px;border-radius:4px;font-size:11px;background:rgba(19,23,34,.82);border:1px solid var(--tvsep);color:var(--tvtx);cursor:pointer;user-select:none}
:root[data-theme=light] .tv-pill{background:rgba(255,255,255,.9)}
.tv-pill.off{opacity:.48;text-decoration:line-through}.tv-pill:hover{border-color:var(--tvblue)}
.tv-ohlc{font-size:11.5px;padding:2px 7px;border-radius:4px;background:rgba(19,23,34,.78);color:var(--mut);font-variant-numeric:tabular-nums}
:root[data-theme=light] .tv-ohlc{background:rgba(255,255,255,.9)}
.tv-eye{position:absolute;top:3px;right:74px;z-index:3;padding:0 5px;font-size:10px;line-height:16px;border-radius:4px;background:var(--tvbar);border:1px solid var(--tvsep);color:var(--mut);cursor:pointer;opacity:.8}
.tv-eye:hover{opacity:1;border-color:var(--tvblue);color:var(--tvtx)}
.chart-fs{position:fixed!important;inset:0!important;z-index:50!important;margin:0!important;border-radius:0!important;display:flex;flex-direction:column;background:var(--tvbg)!important;padding:0!important}
table{width:100%;border-collapse:collapse}th,td{padding:5px 8px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--mut);font-weight:600;font-size:11px}
.scroll{overflow-x:auto}pre{margin:0;max-height:260px;overflow:auto;font:11.5px/1.45 Consolas,monospace;color:var(--pre);white-space:pre-wrap}
button{background:var(--el);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:6px 12px;cursor:pointer;font-weight:600}
button:hover{border-color:var(--b)}button.danger{border-color:var(--r);color:var(--r)}button.danger:hover{background:var(--r);color:#fff}
.sig{font-weight:700;padding:2px 10px;border-radius:10px}.BULL{background:#23863633;color:var(--g)}.BEAR{background:#da363333;color:var(--r)}.NEUTRAL{background:#8b949e33;color:var(--mut)}
.full{margin:0 16px 12px}
.oc2{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));margin-bottom:10px}
.box{background:var(--bg2);border:1px solid var(--line);border-radius:8px;padding:10px;min-width:0}.box h4{margin:0 0 6px;font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
.box ul{margin:0;padding-left:16px}.box li{margin:2px 0}.tag{padding:1px 7px;border-radius:8px;font-size:11px;font-weight:600;background:var(--el)}
select{background:var(--el);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:4px 8px}
.cg{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));margin-bottom:10px}
td.oib{background-repeat:no-repeat;background-position:right}tr.atm td{background-color:var(--hl)!important;font-weight:700}tr.mine td.k0{outline:2px solid var(--y)}
.oil th{position:sticky;top:0;text-align:center!important;color:#0d1117;font-size:11px;white-space:normal}
.oil td{text-align:right}.oil td:first-child{text-align:center;font-weight:600}.oil tr:first-child td{background:var(--hl)}
#ocT td.hl{background-color:#e3b341!important;background-image:none!important;color:#0d1117!important;font-weight:700}
.coa{display:flex;gap:18px;flex-wrap:wrap;align-items:stretch}.coa>div{min-width:0}
.coaN{font-size:34px;font-weight:800;line-height:1}.chip{display:inline-block;padding:3px 12px;border-radius:12px;font-weight:700;font-size:13px}
.chip.go{background:#23863633;color:var(--g);border:1px solid var(--g)}.chip.no{background:#da363333;color:var(--r);border:1px solid var(--r)}
table.coat{width:auto}.coat th,.coat td{text-align:center!important;padding:4px 9px;font-size:12px}.coat td:first-child,.coat th:first-child{text-align:left!important;color:var(--mut)}
.coat .act{background:var(--b);color:#fff;font-weight:700}
.stg{display:grid;gap:12px;grid-template-columns:minmax(260px,1fr) 1.6fr;margin-bottom:12px}@media(max-width:900px){.stg{grid-template-columns:1fr}}
.sbar{display:flex;height:9px;border-radius:5px;overflow:hidden;margin:6px 0}.sbar i{display:block;height:100%}
.pf{display:grid;grid-template-columns:1fr 124px 1fr;align-items:center;padding:1px 0}.pf.atm{background:var(--hl)}
.pb{display:flex;align-items:center;gap:6px;height:19px}.pb i{display:block;height:14px;border-radius:2px}.pv{font-size:11px;color:var(--mut);white-space:nowrap}
.stk{text-align:center;font-weight:700;background:var(--el);border-radius:10px;font-size:12px;padding:1px 0;margin:0 4px}
.mk{display:inline-block;font-size:9px;font-weight:800;padding:0 4px;border-radius:3px;margin:0 3px;color:#0d1117;vertical-align:1px}
.spl{grid-column:1/-1;border-top:1.5px dashed var(--y);position:relative;height:0;margin:5px 0}.spl span{position:absolute;right:0;top:-9px;background:#1f6feb;color:#fff;border-radius:10px;padding:0 9px;font-size:11px}
button.on{border-color:var(--b);color:var(--b)}
td.itm{background-color:var(--itm)}td.strike{text-align:center!important;font-weight:700;background:var(--el)}

.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 16px;border-bottom:1px solid var(--line);background:var(--bar)}
.bar .lb{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.05em;margin-right:2px}
.sc{display:inline-flex;gap:6px;align-items:center;padding:3px 10px;border:1px solid var(--line);border-radius:7px;font-weight:700;font-size:12px;cursor:pointer;background:var(--card)}
.sc.on{border-color:var(--g);background:#23863622}.sc.act{box-shadow:0 0 0 1.5px var(--b)}.sc input{margin:0}.sc .sg{font-size:10px;padding:0 6px;border-radius:8px}
.bar input[type=text],.fm input,.fm textarea,.fm select{background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:6px 9px;font:inherit}
.bar input[type=text]{width:150px}button.go{border-color:var(--g);color:var(--g)}button.pri{border-color:var(--b);color:var(--b)}
.shell{display:flex;align-items:flex-start;gap:12px;padding:10px 0}.main{flex:1;min-width:0}
.tabs{display:flex;flex-direction:column;gap:6px;flex:0 0 210px;width:210px;padding:0 0 0 16px;position:sticky;top:60px;align-self:flex-start}
.tb{font-size:12px;padding:9px 12px;text-align:left;white-space:normal;line-height:1.3;width:100%}.tb.on{background:var(--b);color:var(--onb);border-color:var(--b)}
.tb-all{margin-top:10px;border-style:dashed}
.mn{cursor:pointer;display:inline-block;width:18px;height:18px;text-align:center;margin-right:7px;border:1px solid var(--line);border-radius:4px;font:700 13px/15px monospace;color:var(--mut);user-select:none;vertical-align:middle;text-transform:none;letter-spacing:0}.mn:hover{border-color:var(--b);color:var(--b)}
.mncol>*:not(.capp):not(.cap),.mncol .capp>*:not(.capp):not(.cap){display:none!important}.mncol h3,.mncol h4{margin-bottom:0!important}
.mv{cursor:grab;display:inline-block;width:18px;height:18px;text-align:center;margin-right:5px;border:1px solid var(--line);border-radius:4px;font:700 12px/15px monospace;color:var(--mut);user-select:none;vertical-align:middle;text-transform:none;letter-spacing:0}.mv:hover{border-color:var(--b);color:var(--b)}
.mvdrag{opacity:.45}.mvover{outline:2px dashed var(--b);outline-offset:2px}
.rs{resize:vertical;overflow:auto;min-height:70px}.mncol{align-self:start;height:auto!important;min-height:0!important;resize:none!important;overflow:visible!important}
.tb-sm{font-size:11px;padding:5px 10px;opacity:.85}.tb-ctl{display:flex;gap:6px;margin-top:6px}.tb-ctl .tb-sm{flex:1}

button#profBtn.on{border-color:var(--b);color:var(--b)}
@media(max-width:700px){.shell{flex-direction:column}.tabs{position:static;flex:none;width:100%;flex-direction:row;flex-wrap:wrap;padding:0 16px}.tb{width:auto}.tb-all{margin-top:0}}
.fm{display:grid;gap:6px}.fm label{color:var(--mut);font-size:12px;margin-top:4px}.fm textarea{min-height:70px;resize:vertical}
.pg{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(360px,1fr))}.note{font-size:11.5px;color:var(--mut)}
.sn{color:inherit;text-decoration:none}.sn:hover{text-decoration:underline}.nt{color:var(--b);text-decoration:none;font-size:13px;padding:0 2px}
.sc .pl{font-size:11px;font-weight:600}.sc .md{font-size:10px;font-weight:700}
.pnl-ok{color:var(--g)}.warnbox{color:var(--y);font-size:12px}
.stklink{color:var(--b);font-weight:700;cursor:pointer;text-decoration:none}.stklink:hover{text-decoration:underline}
#scG tr:not(:first-child):hover td,#scL tr:not(:first-child):hover td,#scA tr:not(:first-child):hover td{background:var(--hl);cursor:pointer}
.sk-ov{position:fixed;inset:0;background:rgba(0,0,0,.65);z-index:60;display:none;align-items:center;justify-content:center;padding:16px}
.sk-ov.open{display:flex}
.sk-box{background:var(--card);border:1px solid var(--line);border-radius:10px;width:min(1080px,100%);max-height:92vh;overflow:auto;padding:14px 16px}
body.sk-page .bar,body.sk-page>.grid,body.sk-page .shell{display:none!important}
body.sk-page .sk-ov{position:static;background:transparent;padding:12px 16px;display:block}
body.sk-page .sk-box{width:100%;max-height:none}
</style></head><body>
<header>
 <h1>⚡ <span id="strat">Treemurti Bot</span></h1><button id="mode" class="badge" onclick="toggleMode()" title="Click to switch PAPER / LIVE mode" style="background:transparent;cursor:pointer">-</button><span id="status" class="badge">-</span>
 <span>Signal <span id="sig" class="sig NEUTRAL">-</span></span>
 <span class="mut">Next candle in <b id="nxt">-</b></span><span class="mut" id="clock"></span>
 <span style="flex:1"></span>
 <button id="profBtn" onclick="openProfile()" title="Open Profile &amp; API settings">&#128100; Profile</button>
 <button id="themeBtn" onclick="toggleTheme()" title="Dark / Light theme">&#9728; Light</button>
 <button class="pri" id="startBtn" onclick="algoStart()">&#9654; Start algo</button>
 <button id="pauseBtn" onclick="algoPause()">&#10074;&#10074; Pause algo</button>
 <button class="danger" id="sqBtn" onclick="algoStop()">&#9632; Stop algo</button>
</header>
<div class="bar"><span class="lb" id="symlb">Paper-trade symbols</span><span id="symc" style="display:contents"></span>
 <input type="text" id="symq" placeholder="symbol e.g. BANKNIFTY" onkeydown="if(event.key=='Enter')viewSym()">
 <button onclick="viewSym()">View</button><button class="go" onclick="addSym()">+ Trade</button>
 <span class="lb" style="margin-left:10px">Click symbol opens</span><select id="clickmode" onchange="setClickMode(this.value)"><option value="same">Same tab (update data here)</option><option value="new">New tab (one tab per symbol)</option></select>
 <span class="tag">OPTIDX &middot; MCX</span></div>
<div class="bar"><span class="lb">Bot indicator</span><select id="ind_sel" onchange="syncRulesTfControls();saveSel()"></select>
 <span id="rulesTfWrap" style="display:none;gap:5px;align-items:center">
  <span class="lb">Entry TF</span><select id="rulesEntryTf" onchange="saveSel(true)"><option value="1">1m</option><option value="3">3m</option><option value="5">5m</option><option value="10">10m</option><option value="15" selected>15m</option><option value="25">25m</option><option value="30">30m</option><option value="60">60m</option></select>
  <span class="lb">Trend TF</span><select id="rulesTrendTf" onchange="saveSel(true)"><option value="15">15m</option><option value="30">30m</option><option value="60" selected>1H</option><option value="120">2H</option><option value="240">4H</option></select>
 </span>
 <label style="display:flex;gap:5px;align-items:center"><input type="checkbox" id="oif" onchange="syncOiControls();saveSel()">OI Filter</label>
 <label style="display:flex;gap:5px;align-items:center" title="Stricter than OI Filter: require COA CE for BULL or PE for BEAR; BOTH, mismatch, or missing COA blocks the entry">
  <input type="checkbox" id="coam" onchange="saveSel()">Strict COA Match</label>
 <span id="trading" class="ok" style="font-size:12px"></span><span id="symnote" class="warnbox"></span></div>
<div class="bar" id="ovbar"><span class="lb">All symbols</span><span id="ovtxt" class="mut">loading...</span><span style="flex:1"></span>
 <button onclick="pauseAll(true)">Pause all entries</button><button onclick="pauseAll(false)">Resume all</button><button class="danger" onclick="closeAllPos()">Close All Positions</button><button class="danger" onclick="squareAll()">Square off ALL symbols</button></div>
<div class="grid">
 <div class="card"><div class="k">Net P&amp;L (today)</div><div class="v" id="net">-</div><div class="mut" style="font-size:11px;margin-top:2px" id="netSub"></div></div>
 <div class="card"><div class="k">Realized</div><div class="v" id="real">-</div><div class="mut" style="font-size:11px;margin-top:2px" id="realSub"></div></div>
 <div class="card"><div class="k">Unrealized</div><div class="v" id="unreal">-</div><div class="mut" style="font-size:11px;margin-top:2px" id="unrealSub"></div></div>
 <div class="card"><div class="k">Trades / Win rate</div><div class="v" id="wr">-</div><div class="mut" style="font-size:11px;margin-top:2px" id="wrSub"></div></div>
 <div class="card"><div class="k">Spot (last close)</div><div class="v" id="spot">-</div></div>
 <div class="card"><div class="k">Supertrend / MACD</div><div class="v" style="font-size:15px" id="ind">-</div></div>
 <div class="card"><div class="k">Errors / Uptime</div><div class="v" style="font-size:15px" id="err">-</div></div>
</div>
<div class="shell"><div class="tabs" id="tabs">
 <button class="tb" data-t="watch">Watchlist</button>
 <button class="tb" data-t="trades">Portfolio</button>
 <button class="tb" data-t="chart">Trading &amp; Chart</button>
 <button class="tb" data-t="oc">Option Chain</button>
 <button class="tb" data-t="oi">OI Analytics &amp; OI Log</button>
 <button class="tb" data-t="coa">COA &amp; Stance</button>
 <button class="tb" data-t="bt">Backtest</button>
 <button class="tb" data-t="scan">Scanner</button>
 <button class="tb tb-all" data-t="all">All View</button>
 <div class="tb-ctl"><button class="tb-sm" onclick="mnAll(true)" title="Minimize every section">&#8722; Collapse all</button><button class="tb-sm" onclick="mnAll(false)" title="Expand every section">+ Expand all</button></div>
 <div class="tb-ctl"><button class="tb-sm" onclick="mnReset()" title="Restore default layout (order, size, collapsed)">&#8635; Reset layout</button></div></div><div class="main"><div class="tab" id="t-watch">
<div class="full card" style="margin:0 0 12px">
 <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px">
  <h3 style="margin:0;flex:1">Watchlist</h3>
  <input type="text" id="wq" placeholder="add symbol e.g. RELIANCE" style="width:190px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:6px 9px;font:inherit" onkeydown="if(event.key=='Enter')addWatch()">
  <button class="go" onclick="addWatch()">+ Add to watchlist</button></div>
 <div class="scroll"><table id="wlT"></table></div>
 <div class="note" style="margin-top:8px">Spot / Signal / P&amp;L appear for symbols whose Trade box is ticked (engine running). "Open" shows that symbol on the Trading &amp; Chart tab. Added symbols are watch-only until you tick Trade.</div>
 <span id="wlMsg" class="note"></span>
</div></div><div class="tab" id="t-chart">
<div class="full card tv-card" id="chartCard">
 <div class="tv-top">
  <h3 id="ctitle" class="tv-sym">NIFTY · 5m</h3>
  <div class="tv-tfs" id="mainTfs">
   <button class="tv-tf" data-tf="1" onclick="setMainTf(1)">1m</button>
   <button class="tv-tf on" data-tf="5" onclick="setMainTf(5)">5m</button>
   <button class="tv-tf" data-tf="15" onclick="setMainTf(15)">15m</button>
   <button class="tv-tf" data-tf="25" onclick="setMainTf(25)">25m</button>
   <button class="tv-tf" data-tf="60" onclick="setMainTf(60)">1H</button>
  </div>
  <button class="zb" id="cStyleBtn" onclick="toggleCandleStyle()" title="Candles / Hollow Candles">Candles</button>
  <div class="tv-dd">
   <button class="zb" onclick="event.stopPropagation();togMenu('indMenu')">&#9776; Indicators &#9662;</button>
   <div class="tv-menu" id="indMenu" onclick="event.stopPropagation()">
    <div class="tv-mi" id="ind-st" onclick="togInd('st')"><span>Supertrend (7, 3)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-renko" onclick="togInd('renko')"><span>Renko Channel (%)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-ema" onclick="togInd('ema')"><span>Moving Avg Exponential (9/21)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-vwap" onclick="togInd('vwap')"><span>VWAP (Session)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-dc" onclick="togInd('dc')"><span>Donchian Channels (20)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-piv" onclick="togInd('piv')"><span>Pivot Points Standard</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-bb" onclick="togInd('bb')"><span>Breaker Blocks [V1]</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-hl" onclick="togInd('hl')"><span>Day H/L &amp; PDH/PDL</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-vol" onclick="togInd('vol')"><span>Volume</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-macd" onclick="togInd('macd')"><span>MACD (12, 26, 9)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-rsi" onclick="togInd('rsi')"><span>RSI (14)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-dmi" onclick="togInd('dmi')"><span>Directional Movement (ADX)</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-smi" onclick="togInd('smi')"><span>Stochastic Momentum Index</span><span class="tv-ey">👁</span></div>
    <div class="tv-mi" id="ind-oi" onclick="togInd('oi')"><span>Dhan OI (COI / ΔOI)</span><span class="tv-ey">👁</span></div>
   </div>
  </div>
  <span id="drawHint" class="mut" style="font-size:11px"></span>
  <span style="flex:1"></span>
  <span id="cinfo" class="mut" style="font-size:11px"></span>
  <button class="zb" onclick="zoomChart(-1)" title="Zoom out (more candles)">&#8722;</button>
  <button class="zb" onclick="zoomChart(1)" title="Zoom in (fewer candles)">+</button>
  <button class="zb" onclick="resetZoom()" title="Reset chart view (Auto)">Auto / Reset</button>
  <button class="zb" id="fsBtn" onclick="toggleChartFS()" title="Full screen Superchart">&#x26F6; Full Screen</button>
 </div>
 <div class="tv-body">
  <div class="tv-left" title="Drawing tools">
   <button class="tv-tool on" data-tool="pan" onclick="setTool('pan')" title="Crosshair &amp; Pan (Esc)">&#10011;</button>
   <button class="tv-tool" data-tool="trend" onclick="setTool('trend')" title="Trend Line (2 clicks)">&#9585;</button>
   <button class="tv-tool" data-tool="hline" onclick="setTool('hline')" title="Horizontal Price Line (1 click)">&#8213;</button>
   <button class="tv-tool" data-tool="fib" onclick="setTool('fib')" title="Fib Retracement (2 clicks)">&#9776;</button>
   <button class="tv-tool" data-tool="long" onclick="setTool('long')" title="Long Position 1:2 RR (2 clicks)">&#9650;</button>
   <button class="tv-tool" data-tool="short" onclick="setTool('short')" title="Short Position 1:2 RR (2 clicks)">&#9660;</button>
   <div class="tv-tsep"></div>
   <button class="tv-tool" onclick="undoDraw('main')" title="Undo last drawing">&#8634;</button>
   <button class="tv-tool" onclick="clearDraws('main')" title="Remove all drawings">&#128465;</button>
  </div>
  <div class="tv-panes">
   <div class="tv-wrap"><canvas id="cv" height="400" style="height:400px"></canvas><div class="tv-leg" id="cvLeg"></div></div>
   <div class="tv-sub" id="w-cvol"><canvas id="cvol" height="72" style="height:72px"></canvas><button class="tv-eye" onclick="togInd('vol')" title="Hide Volume">&#128065;</button></div>
   <div class="tv-sub" id="w-cm"><canvas id="cm" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togInd('macd')" title="Hide MACD">&#128065;</button></div>
   <div class="tv-sub" id="w-crsi"><canvas id="crsi" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togInd('rsi')" title="Hide RSI">&#128065;</button></div>
   <div class="tv-sub" id="w-cdmi"><canvas id="cdmi" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togInd('dmi')" title="Hide DMI/ADX">&#128065;</button></div>
   <div class="tv-sub" id="w-csmi"><canvas id="csmi" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togInd('smi')" title="Hide SMI">&#128065;</button></div>
   <div class="tv-sub" id="w-coi"><canvas id="coi" height="100" style="height:100px"></canvas><button class="tv-eye" onclick="togInd('oi')" title="Hide Dhan OI">&#128065;</button></div>
  </div>
 </div>
</div>
<div class="row">
 <div class="card"><h3>Equity curve (realized, per trade)</h3><canvas id="ce" height="180" style="height:180px"></canvas></div>
 <div class="card"><h3>Strategy &amp; risk settings</h3><div id="cfg" class="mut"></div>
  <div class="note" id="riskRuleNote"></div>
  <div style="margin-top:10px;padding-top:10px;border-top:1px solid var(--line);display:flex;gap:8px;align-items:flex-end;flex-wrap:wrap">
   <div><div class="k">SL % (0=off)</div><input id="rkSl" type="number" step="0.5" min="0" max="500" style="width:74px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:4px 7px"></div>
   <div><div class="k">Target % (0=off)</div><input id="rkTgt" type="number" step="0.5" min="0" max="99.9" style="width:82px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:4px 7px"></div>
   <div><div class="k">SL&rarr;Cost P&amp;L (0=off)</div><input id="rkCost" type="number" step="100" min="0" style="width:92px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:4px 7px"></div>
   <label style="display:flex;gap:5px;align-items:center;padding-bottom:4px;font-size:12px"><input type="checkbox" id="rkRe"> Re-enter</label>
   <button class="pri" onclick="saveRisk()">Update TP / SL</button>
   <span id="rkMsg" class="note"></span>
  </div></div>
</div>

</div><div class="tab" id="t-oc">
<div class="full card" id="oc">
 <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px">
  <h3 style="margin:0">Option chain &middot; advanced analysis</h3>
  <select id="ocExp" onchange="setExp(this.value)"></select>
  <span class="mut" id="ocUpd"></span><span id="ocBias" class="sig NEUTRAL">-</span><span id="ocAlign" class="tag"></span>
 </div>
 <div id="ocErr" class="bad" style="margin-bottom:6px"></div>
 <div class="grid" style="padding:0;margin-bottom:12px" id="ocK"></div>
<div class="oc2" id="ocBoxes"></div>
 <div class="scroll"><table id="ocT"></table></div>
 <div class="mut" style="margin-top:8px;font-size:11px"><span style="background:#e3b341;color:#0d1117;padding:0 6px;border-radius:3px;font-weight:700">yellow</span> = highest OI / &Delta;OI / Volume (CE and PE separately, among the strikes shown). Informational analysis of exchange data via Dhan. Not a trade signal and not investment advice. OI change = today's OI minus previous-day OI.</div>

</div>
</div><div class="tab" id="t-coa">
<div class="full card"><div id="stance" style="margin-bottom:12px"></div>
 <div id="coa" class="box" style="margin-bottom:12px"></div>
</div>
</div><div class="tab" id="t-oi">
<div class="full card"> <div class="cg"><div class="box"><canvas id="c1" height="230" style="height:230px"></canvas></div><div class="box"><canvas id="c2" height="230" style="height:230px"></canvas></div>
  <div class="box"><canvas id="c3" height="230" style="height:230px"></canvas></div><div class="box"><canvas id="c4" height="230" style="height:230px"></canvas></div>
  <div class="box" style="grid-column:1/-1"><div id="oiX" class="mut" style="font-size:12px;margin-bottom:4px"></div><canvas id="c5" height="260" style="height:260px"></canvas></div></div>
 <div class="box" style="margin-bottom:10px"><div id="oiCoiSum" class="mut" style="font-size:12px;margin-bottom:4px"></div><canvas id="c6" height="300" style="height:300px"></canvas></div>
 <div class="box" style="margin-bottom:10px"><div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:6px">
  <h4 style="margin:0">Total OI &amp; Change in OI &middot; <span id="oiWin">-</span></h4><span style="flex:1"></span>
  <a id="dlOi" href="/api/oi_log.csv" download="oi_log.csv" style="color:var(--b);font-size:12px">&#8681; Download CSV</a></div>
  <div class="scroll" style="max-height:340px;overflow:auto"><table id="oiLog" class="oil"></table></div></div>
</div>
</div><div class="tab" id="t-trades">
<div class="full card">
 <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:8px">
  <h3 style="margin:0">All open positions <span id="tpAllSum" style="font-weight:400"></span></h3><span id="opMsg" class="note"></span><span style="flex:1"></span>
  <a id="dlPos" href="/api/positions.csv" download="open_positions_backup.csv" style="color:var(--b);font-size:12px">&#8681; Open Positions CSV</a>
  <a href="/api/positions.csv?symbol=ALL" download="all_open_positions_backup.csv" style="color:var(--b);font-size:12px">&#8681; All Open Positions CSV</a>
  <a href="/api/backup.json?symbol=ALL" download="algo_full_backup.json" style="color:var(--b);font-size:12px">&#8681; Full Backup JSON</a>
  <button class="pri" onclick="saveFullBackup()">Save Backup</button>
  <button class="danger" id="clsSelBtn" onclick="closeSelPos()" style="display:none">Close Selected (0)</button>
  <button class="danger" id="clsSymBtn" onclick="closeSymAll()">Close Symbol Positions</button>
  <button class="danger" onclick="closeAllPos()">Close All Positions</button>
 </div>
 <div class="scroll"><table id="tpAll"></table></div>
 <div id="tpslBox" style="display:none;margin-top:10px;padding:10px;border:1px solid var(--b);border-radius:8px;background:var(--bg2);gap:10px;align-items:flex-end;flex-wrap:wrap">
  <div><div class="k">Position</div><b id="tpLbl">-</b></div>
  <div><div class="k" id="tpSlLabel">SL Price (0=clear)</div><input id="tpSl" type="number" step="0.05" min="0" style="width:110px;background:var(--card);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 8px"></div>
  <div><div class="k" id="tpTgtLabel">Target Price (0=clear)</div><input id="tpTgt" type="number" step="0.05" min="0" style="width:115px;background:var(--card);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 8px"></div>
  <button class="pri" onclick="saveTpSl()">Save SL / TP</button>
  <button onclick="$('tpslBox').style.display='none'">Cancel</button>
  <span id="tpMsg" class="note"></span>
 </div></div>
<div style="height:12px"></div>
<div class="full card"><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:8px"><h3 style="margin:0">Order book (today)</h3>
 <select id="obf" onchange="loadOrders()"><option value="ALL">All symbols</option><option value="CUR">Current symbol</option></select><span class="tag" id="obsum"></span><span style="flex:1"></span>
 <a href="/api/orders.csv?symbol=ALL" download="order_book.csv" style="color:var(--b);font-size:12px">&#8681; Order Book CSV</a></div>
 <div class="scroll"><table id="ob"></table></div></div>
<div style="height:12px"></div>
<div class="full card"><div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:8px"><h3 style="margin:0">Trade history</h3>
 <select id="thf" onchange="onThFilter()"><option value="ALL">All symbols</option><option value="CUR">Current symbol</option></select>
 <select id="hd" onchange="loadHist()"><option value="live">Today (live)</option></select><span class="tag" id="hsum"></span><span style="flex:1"></span>
 <a id="dlTr" href="/api/trades.csv" download="trades_backup.csv" style="color:var(--b);font-size:12px">&#8681; Download Backup CSV</a>
 <a href="/api/trades.csv?symbol=ALL" download="all_trades_backup.csv" style="color:var(--b);font-size:12px">&#8681; All Symbols CSV</a></div>
 <div class="scroll"><table id="tt"></table></div></div>
<div style="height:12px"></div>
<div class="full card"><h3>Live log</h3><pre id="log"></pre></div>
</div><div class="tab" id="t-profile">
<div class="full"><div class="pg">
 <div class="card fm"><h3>Dhan API credentials (daily token update)</h3>
  <label>Account</label><select id="pa" onchange="fillProf()"></select>
  <label>Dhan Client ID</label><input id="pcid">
  <label>Dhan Access Token <span id="ptok" class="mut"></span></label><textarea id="ptk" placeholder="Paste fresh 24h Dhan Access Token here (leave blank to keep existing)"></textarea>
  <label>Static IP (optional / EC2 Elastic IP)</label><input id="pip" placeholder="e.g. 13.x.x.x">
  <div><button class="pri" onclick="saveCred()">Validate &amp; Save Dhan API</button></div><div id="pmsg" class="note"></div>
  <div class="note">The token is validated against Dhan first, then saved to config.json and used immediately (no restart). Dhan tokens expire every 24h.</div></div>
 <div class="card fm"><h3>Telegram alerts setup</h3>
  <label style="display:flex;gap:6px;align-items:center;color:var(--tx)"><input type="checkbox" id="tge"> Enable Telegram Alerts (Entry, Exit, COA Setup, OI Crossover)</label>
  <label>Telegram Bot Token <span id="tgh" class="mut"></span></label><input id="tgt" placeholder="Paste @BotFather token (leave blank to keep existing)">
  <label>Telegram Chat ID</label><input id="tgc">
  <div style="display:flex;gap:8px"><button onclick="saveTg(0)">Save Telegram</button><button class="go" onclick="saveTg(1)">Save &amp; Send Test Alert</button></div>
  <div id="tmsg" class="note"></div><div class="note">Create a bot via @BotFather for the Bot Token, send a message to your bot, then get your Chat ID from @userinfobot.</div></div></div></div>
</div><div class="tab" id="t-scan" style="display:none">
<div class="bar"><button class="tb sctb on" data-s="idx" onclick="scSub('idx')">Index list</button><button class="tb sctb" data-s="lvp" onclick="scSub('lvp')">Low-Volume Pullback</button><span class="tag" id="scAsof"></span></div>
<div id="sc-idx">
 <div class="card"><h3 style="margin:0 0 8px">Index list <span class="note">(click an index to see its stocks)</span></h3><div id="scIdx" style="display:flex;gap:8px;flex-wrap:wrap"></div><div id="scBr" class="note" style="margin-top:8px"></div></div>
 <div style="height:12px"></div>
 <div class="card"><h3 style="margin:0 0 8px">Rules Setup &mdash; Gainers &rarr; BULL, Losers &rarr; BEAR <span class="note">(Rule-Based engine, 15m + 1H, last closed 5m candle)</span></h3>
  <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><button class="go" onclick="scRules(true)">Scan setups now</button><label style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="scRAuto" onchange="scRules(false)"> auto-refresh (60s)</label><span class="tag" id="scRAsof"></span></div>
  <div class="scroll" style="margin-top:8px"><table id="scRT"></table></div><div id="scRErr" class="warnbox"></div></div>
 <div style="height:12px"></div>
 <div class="card"><h3 style="margin:0 0 8px">Top 5 Gainers &mdash; <span id="scN1"></span></h3><div class="scroll"><table id="scG"></table></div></div>
 <div style="height:12px"></div>
 <div class="card"><h3 style="margin:0 0 8px">Top 5 Losers &mdash; <span id="scN2"></span></h3><div class="scroll"><table id="scL"></table></div></div>
 <div style="height:12px"></div>
 <div class="card"><h3 style="margin:0 0 8px">All stocks <span class="note" id="scCnt"></span></h3><div class="scroll"><table id="scA"></table></div></div>
 <div id="scErr" class="warnbox"></div>
</div>
<div id="sc-lvp" style="display:none"><div class="card"><h3 style="margin:0">Low-Volume Pullback</h3><div class="note">This model is added in the next step (uses the 9:25 Top gainers/losers from the Index list).</div></div></div>
</div><div class="tab" id="t-bt" style="display:none">
<div class="full card">
 <div style="display:flex;gap:10px;align-items:flex-end;flex-wrap:wrap;margin-bottom:10px">
  <div><div class="k">Symbol</div><select id="btSym"></select></div>
  <div><div class="k">Strategy</div><select id="btStrat" onchange="btStratChg()"><option value="supertrend_macd">Supertrend + MACD</option></select></div>
  <div><div class="k">Days</div><select id="btDays"><option value="5">5 days</option><option value="15" selected>15 days</option><option value="30">30 days</option><option value="60">60 days</option><option value="90">90 days</option></select></div>
  <div><div class="k">Timeframe</div><select id="btTf"><option value="1">1m</option><option value="5" selected>5m</option><option value="15">15m</option><option value="25">25m</option><option value="60">60m</option></select></div>
  <div><div class="k">Lots</div><input id="btLots" type="number" min="1" value="1" style="width:70px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 8px"></div>
  <div><div class="k">ST Len / Mult</div><div style="display:flex;gap:4px"><input id="btStL" type="number" min="2" value="7" style="width:55px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 6px"><input id="btStM" type="number" step="0.5" min="0.5" value="3" style="width:55px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 6px"></div></div>
  <div id="btRulesTf" style="display:none"><div class="k">Entry / Trend TF</div><div style="display:flex;gap:4px"><select id="btEntryTf"><option value="1">1m</option><option value="3">3m</option><option value="5">5m</option><option value="10">10m</option><option value="15" selected>15m</option><option value="25">25m</option><option value="30">30m</option><option value="60">60m</option></select><select id="btTrendTf"><option value="15">15m</option><option value="30">30m</option><option value="60" selected>1H</option><option value="120">2H</option><option value="240">4H</option></select></div></div>
  <div><div class="k">SL% / TGT%</div><div style="display:flex;gap:4px"><input id="btSl" type="number" step="1" min="0" value="30" style="width:58px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 6px"><input id="btTgt" type="number" step="1" min="0" value="50" style="width:58px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 6px"></div></div>
  <div><div class="k">ATM Prem (0=Auto)</div><input id="btPrem" type="number" min="0" value="0" style="width:95px;background:var(--bg2);color:var(--tx);border:1px solid var(--line);border-radius:6px;padding:5px 8px"></div>
  <label style="display:flex;gap:5px;align-items:center;padding-bottom:4px"><input type="checkbox" id="btRe" checked> Re-enter on reversal</label>
  <button class="pri" id="btRun" onclick="runBacktest()">Run Backtest</button>
  <button onclick="dlBtCsv()" id="btDl" style="display:none">&#8681; CSV</button>
  <span id="btMsg" class="note"></span>
 </div>
 <div class="grid" style="padding:0;margin-bottom:10px" id="btK"></div>
 <div class="row" style="padding:0;margin-bottom:12px">
  <div class="box"><h4>Backtest equity curve (cumulative net P&amp;L)</h4><canvas id="btEq" height="200" style="height:200px"></canvas></div>
  <div class="box"><h4>Day-wise P&amp;L</h4><div class="scroll" style="max-height:220px;overflow:auto"><table id="btDay"></table></div></div>
 </div>
 <div class="box"><h4>Simulated trades (ATM option Delta = 0.50 on Dhan historical candles, incl. slippage &amp; charges)</h4>
  <div class="scroll" style="max-height:320px;overflow:auto"><table id="btTr"></table></div></div>
</div>
</div></div></div>
<div id="stkModal" class="sk-ov" onclick="if(event.target===this&&!STOCK_PAGE)closeStock()">
 <div class="sk-box">
  <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px">
   <h2 id="skTitle" style="margin:0;font-size:18px">-</h2>
   <span id="skLtp" style="font-size:18px;font-weight:700">-</span>
   <span id="skChg" style="font-weight:700"></span>
   <span id="skSig" class="sig NEUTRAL">-</span>
   <span class="mut" id="skAsof" style="font-size:11px"></span>
   <span style="flex:1"></span>
   <select id="skTf" onchange="loadStockDetail()"><option value="1">1m</option><option value="5" selected>5m</option><option value="15">15m</option><option value="25">25m</option><option value="60">60m</option></select>
   <button onclick="loadStockDetail()">&#8635; Refresh</button>
   <a id="skNewTab" href="#" target="_blank" style="color:var(--b);text-decoration:none;font-weight:600;padding:5px 8px;border:1px solid var(--line);border-radius:6px">&#8599; New Tab</a>
   <button id="skClose" onclick="closeStock()">&#10005; Close</button>
  </div>
  <div id="skErr" class="bad" style="margin-bottom:8px"></div>
  <div class="grid" style="padding:0;margin-bottom:12px" id="skMetrics"></div>
  <div class="row" style="padding:0">
   <div class="card tv-card" id="skChartCard">
    <div class="tv-top">
     <h3 id="skCtitle" class="tv-sym">Intraday Chart + Supertrend</h3>
     <select id="skTf2" onchange="setSkTf(this.value)" title="Timeframe" style="padding:2px 6px;font-size:12px"><option value="1">1m</option><option value="5" selected>5m</option><option value="15">15m</option><option value="25">25m</option><option value="60">60m</option></select>
     <div class="tv-dd">
      <button class="zb" onclick="event.stopPropagation();togMenu('skIndMenu')">&#9776; Indicators &#9662;</button>
      <div class="tv-menu" id="skIndMenu" onclick="event.stopPropagation()">
       <div class="tv-mi" id="sk-ind-st" onclick="togSkInd('st')"><span>Supertrend</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-renko" onclick="togSkInd('renko')"><span>Renko Channel (%)</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-ema" onclick="togSkInd('ema')"><span>Moving Avg Exponential (9/21)</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-vwap" onclick="togSkInd('vwap')"><span>VWAP (Session)</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-dc" onclick="togSkInd('dc')"><span>Donchian Channels (20)</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-piv" onclick="togSkInd('piv')"><span>Pivot Points Standard</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-bb" onclick="togSkInd('bb')"><span>Breaker [V1]</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-hl" onclick="togSkInd('hl')"><span>Day H/L &amp; PDH/PDL</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-vol" onclick="togSkInd('vol')"><span>Volume</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-macd" onclick="togSkInd('macd')"><span>MACD</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-rsi" onclick="togSkInd('rsi')"><span>RSI (14)</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-dmi" onclick="togSkInd('dmi')"><span>Directional Movement (ADX)</span><span class="tv-ey">👁</span></div>
       <div class="tv-mi" id="sk-ind-smi" onclick="togSkInd('smi')"><span>Stochastic Momentum Index</span><span class="tv-ey">👁</span></div>
      </div>
     </div>
     <span id="skDrawHint" class="mut" style="font-size:11px"></span>
     <span style="flex:1"></span>
     <span id="skCinfo" class="mut" style="font-size:11px"></span>
     <button class="zb" onclick="zoomSk(-1)" title="Zoom out (more candles)">&#8722;</button>
     <button class="zb" onclick="zoomSk(1)" title="Zoom in (fewer candles)">+</button>
     <button class="zb" onclick="resetSkZoom()" title="Reset zoom &amp; pan">Auto</button>
     <button class="zb" id="skFsBtn" onclick="toggleSkFS()" title="Full screen chart">&#x26F6; Full Screen</button>
    </div>
    <div class="tv-body">
     <div class="tv-left" title="Drawing tools">
      <button class="tv-tool on" data-tool="pan" onclick="setTool('pan')" title="Crosshair &amp; Pan (Esc)">&#10011;</button>
      <button class="tv-tool" data-tool="trend" onclick="setTool('trend')" title="Trend Line (2 clicks)">&#9585;</button>
      <button class="tv-tool" data-tool="hline" onclick="setTool('hline')" title="Horizontal Price Line (1 click)">&#8213;</button>
      <button class="tv-tool" data-tool="fib" onclick="setTool('fib')" title="Fib Retracement (2 clicks)">&#9776;</button>
      <button class="tv-tool" data-tool="long" onclick="setTool('long')" title="Long Position 1:2 RR">&#9650;</button>
      <button class="tv-tool" data-tool="short" onclick="setTool('short')" title="Short Position 1:2 RR">&#9660;</button>
      <div class="tv-tsep"></div>
      <button class="tv-tool" onclick="undoDraw('sk')" title="Undo last drawing">&#8634;</button>
      <button class="tv-tool" onclick="clearDraws('sk')" title="Clear all drawings">&#128465;</button>
     </div>
     <div class="tv-panes">
      <div class="tv-wrap"><canvas id="skCv" height="300" style="height:300px"></canvas><div class="tv-leg" id="skCvLeg"></div></div>
      <div class="tv-sub" id="w-skVol"><canvas id="skVol" height="72" style="height:72px"></canvas><button class="tv-eye" onclick="togSkInd('vol')" title="Hide Volume">&#128065;</button></div>
      <div class="tv-sub" id="w-skCm"><canvas id="skCm" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togSkInd('macd')" title="Hide MACD">&#128065;</button></div>
      <div class="tv-sub" id="w-skRsi"><canvas id="skRsi" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togSkInd('rsi')" title="Hide RSI">&#128065;</button></div>
      <div class="tv-sub" id="w-skDmi"><canvas id="skDmi" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togSkInd('dmi')" title="Hide DMI/ADX">&#128065;</button></div>
      <div class="tv-sub" id="w-skSmi"><canvas id="skSmi" height="90" style="height:90px"></canvas><button class="tv-eye" onclick="togSkInd('smi')" title="Hide SMI">&#128065;</button></div>
     </div>
    </div>
   </div>
   <div class="card">
    <h3>Market Depth (Top 5)</h3>
    <div class="scroll"><table id="skDepth"></table></div>
    <div id="skInd" class="mut" style="margin-top:10px;font-size:12px"></div>
   </div>
  </div>
 </div>
</div>
<script>
const $=id=>document.getElementById(id);let S=null;let HISTV=false;
const TC={};function readTC(){const cs=getComputedStyle(document.documentElement),v=n=>cs.getPropertyValue(n).trim();
 Object.assign(TC,{g:v('--g'),r:v('--r'),y:v('--y'),b:v('--b'),mut:v('--mut'),line:v('--line'),bg2:v('--bg2'),tx:v('--tx'),
  tvbg:v('--tvbg')||'#131722',tvbar:v('--tvbar')||'#1e222d',tvgrid:v('--tvgrid')||'#222631',tvsep:v('--tvsep')||'#2a2e39',
  tvup:v('--tvup')||'#089981',tvdn:v('--tvdn')||'#f23645',tvblue:v('--tvblue')||'#2962ff',tvtx:v('--tvtx')||'#d1d4dc'})}
function applyTheme(t,save){document.documentElement.setAttribute('data-theme',t);if(save){try{localStorage.setItem('theme',t)}catch(e){}}
 const bt=document.getElementById('themeBtn');if(bt)bt.innerHTML=t=='light'?'&#9790; Dark':'&#9728; Light';readTC();
 try{drawCharts();drawOiCharts();if(BT&&document.getElementById('btEq'))drawEq(document.getElementById('btEq'),BT.equity)}catch(e){}}
function openProfile(){showTab('profile');const t=document.getElementById('tabs');if(t)window.scrollTo({top:Math.max(0,t.getBoundingClientRect().top+scrollY-70),behavior:'smooth'})}
function toggleTheme(){applyTheme(document.documentElement.getAttribute('data-theme')=='light'?'dark':'light',true)}
readTC();
let SYM=(new URLSearchParams(location.search).get('symbol')||'').toUpperCase()||null;   // each browser tab keeps its own symbol
function q(u){return SYM?u+(u.includes('?')?'&':'?')+'symbol='+encodeURIComponent(SYM):u}
const fmt=(x,d=2)=>x==null?'-':Number(x).toLocaleString('en-IN',{minimumFractionDigits:d,maximumFractionDigits:d});
const cls=x=>x>0?'ok':x<0?'bad':'';
const money=x=>`<span class="${cls(x)}">${x>0?'+':''}${fmt(x)}</span>`;
function dur(s){const h=Math.floor(s/3600),m=Math.floor(s%3600/60);return h+'h '+m+'m'}
async function post(u,b){try{const r=await fetch(u,{method:'POST',body:JSON.stringify(b||{})});return await r.json()}catch(e){return{ok:false}}}
async function algoStart(){if(!SYM)return;await post('/api/pause',{paused:false,symbol:SYM});load();loadOverview()}
async function algoPause(){if(!SYM)return;await post('/api/pause',{paused:true,symbol:SYM});load();loadOverview()}
async function algoStop(){if(!SYM)return;if(confirm('Stop '+SYM+' algo? Open positions will be closed and new entries stopped.')){await post('/api/squareoff',{symbol:SYM});load();loadOverview()}}
async function squareOff(){if(confirm('Square off ALL open '+(SYM||'')+' positions now and pause new entries for it?')){await post('/api/squareoff',{symbol:SYM});load();loadOverview()}}
const rk=x=>'<span style="font-size:11px;white-space:normal;display:inline-block;min-width:190px;text-align:left">'+String(x==null?'':x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')+'</span>';
function table(el,head,rows){el.innerHTML='<tr>'+head.map(h=>'<th>'+h+'</th>').join('')+'</tr>'+(rows.length?rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join(''):'<tr><td colspan="'+head.length+'" class="mut" style="text-align:left">None</td></tr>')}
function setup(c,targetH){if(!c)return null;if(!c.dataset.h)c.dataset.h=c.getAttribute('height')||'200';const h=targetH||Number(c.dataset.h),d=devicePixelRatio||1,hs=h+'px';if(c.style.height!==hs)c.style.height=hs;const w=c.clientWidth;if(w<=0||h<=0)return null;const pw=Math.round(w*d),ph=Math.round(h*d);if(c.width!==pw)c.width=pw;if(c.height!==ph)c.height=ph;const x=c.getContext('2d');x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,w,h);return[x,w,h]}
let CHART_FS=false,SK_FS=false;
const VIEW_ST={main:{zwin:0,zoff:0,yScale:1,yShift:0,rPad:4,hov:null,slots:0,start:0},sk:{zwin:0,zoff:0,yScale:1,yShift:0,rPad:4,hov:null,slots:0,start:0}};
let IND={st:true,renko:true,ema:false,vwap:false,dc:false,piv:false,bb:true,hl:true,vol:true,macd:true,rsi:true,dmi:false,smi:false,oi:true};
let SK_IND={st:true,renko:true,ema:false,vwap:false,dc:false,piv:false,bb:true,hl:true,vol:true,macd:true,rsi:true,dmi:false,smi:false};
try{const sv=JSON.parse(localStorage.getItem('chart_ind')||'null');if(sv&&typeof sv=='object')Object.assign(IND,sv)}catch(e){}
try{const sv=JSON.parse(localStorage.getItem('sk_ind')||'null');if(sv&&typeof sv=='object')Object.assign(SK_IND,sv)}catch(e){}
function syncIndBtns(){
 [['ind-',IND],['sk-ind-',SK_IND]].forEach(([pfx,obj])=>Object.keys(obj).forEach(k=>{const b=$(pfx+k);if(!b)return;
  const on=!!obj[k];b.classList.toggle('on',on);b.classList.toggle('off',!on);
  const ey=b.querySelector('.tv-ey');if(ey)ey.textContent=on?'👁':'⊘'}));
}
function togMenu(id){document.querySelectorAll('.tv-menu').forEach(m=>{if(m.id!=id)m.classList.remove('open')});const m=$(id);if(m)m.classList.toggle('open')}
addEventListener('click',()=>document.querySelectorAll('.tv-menu.open').forEach(m=>m.classList.remove('open')));
function togInd(k){IND[k]=!IND[k];try{localStorage.setItem('chart_ind',JSON.stringify(IND))}catch(e){}syncIndBtns();drawCharts()}
function togSkInd(k){SK_IND[k]=!SK_IND[k];try{localStorage.setItem('sk_ind',JSON.stringify(SK_IND))}catch(e){}syncIndBtns();drawStockCharts()}
syncIndBtns();
let MAIN_TF=null,MAIN_CH=null,MAIN_TF_AT=0,CANDLE_STYLE='solid';
try{const cs=localStorage.getItem('tv_cstyle');if(cs=='hollow'||cs=='solid')CANDLE_STYLE=cs}catch(e){}
function toggleCandleStyle(){CANDLE_STYLE=CANDLE_STYLE=='solid'?'hollow':'solid';try{localStorage.setItem('tv_cstyle',CANDLE_STYLE)}catch(e){}
 const b=$('cStyleBtn');if(b)b.textContent=CANDLE_STYLE=='hollow'?'Hollow':'Candles';drawCharts();drawStockCharts()}
{const b=$('cStyleBtn');if(b)b.textContent=CANDLE_STYLE=='hollow'?'Hollow':'Candles'}
function activeMainTf(){return MAIN_TF||((S&&S.config&&S.config.tf)||5)}
function syncMainTfBtns(){const tf=activeMainTf();document.querySelectorAll('#mainTfs .tv-tf').forEach(b=>b.classList.toggle('on',Number(b.dataset.tf)===tf))}
function mainChartSrc(){const tf=activeMainTf(),def=(S&&S.config&&S.config.tf)||5;
 if(tf!==def&&MAIN_CH&&MAIN_CH.tf===tf&&MAIN_CH.candles)return{candles:MAIN_CH.candles,bb:MAIN_CH.bb,tf};
 return{candles:(S&&S.candles)||[],bb:S&&S.bb,tf:def}}
async function refreshMainTf(force){const tf=activeMainTf(),def=(S&&S.config&&S.config.tf)||5;
 if(tf===def){MAIN_CH=null;return}
 if(!force&&Date.now()-MAIN_TF_AT<10000)return;
 MAIN_TF_AT=Date.now();
 try{const r=await(await fetch(q('/api/chart')+(q('/api/chart').includes('?')?'&':'?')+'tf='+tf)).json();
  if(r&&r.ok&&activeMainTf()===tf){MAIN_CH=r;drawCharts()}}catch(e){}}
async function setMainTf(tf){MAIN_TF=Number(tf);syncMainTfBtns();Object.assign(VIEW_ST.main,{zwin:0,zoff:0,yScale:1,yShift:0});
 const def=(S&&S.config&&S.config.tf)||5;
 if(MAIN_TF===def){MAIN_CH=null;drawCharts()}else{await refreshMainTf(true);drawCharts()}}
let TOOL='pan',PEND_DRAW=null,LAST_SCALE={},DRAWS={};
try{const sd=JSON.parse(localStorage.getItem('chart_draws_v1')||'null');if(sd&&typeof sd=='object')DRAWS=sd}catch(e){}
function saveDraws(){try{localStorage.setItem('chart_draws_v1',JSON.stringify(DRAWS))}catch(e){}}
function drawKey(ctx){return ctx=='sk'?'sk:'+(SK_SYM||'STK'):'main:'+(SYM||(S&&S.symbol)||'MAIN')}
function setTool(t){TOOL=t;PEND_DRAW=null;
 document.querySelectorAll('[data-tool]').forEach(b=>b.classList.toggle('on',b.dataset.tool==t));
 const cur=t=='pan'?'crosshair':'crosshair';
 ['cv','skCv'].forEach(id=>{if($(id))$(id).style.cursor=cur});
 const hints={pan:'',trend:'Trend Line: click 1st point, then 2nd point',hline:'Horizontal Line: click any price level',fib:'Fib: click Swing 1st point, then 2nd point',long:'Long Pos: click Entry, then SL/Target',short:'Short Pos: click Entry, then SL/Target'};
 const msg=hints[t]||'';
 ['drawHint','skDrawHint'].forEach(id=>{if($(id))$(id).textContent=msg});
 drawCharts();drawStockCharts()}
function undoDraw(ctx){const k=drawKey(ctx);if(DRAWS[k]&&DRAWS[k].length){DRAWS[k].pop();saveDraws()}PEND_DRAW=null;ctx=='sk'?drawStockCharts():drawCharts()}
function clearDraws(ctx){const k=drawKey(ctx);delete DRAWS[k];saveDraws();PEND_DRAW=null;ctx=='sk'?drawStockCharts():drawCharts()}
const TV_PR=68;
function sliceView(ctx,arr,infoId){const st=VIEW_ST[ctx],tot=arr.length;
 if(!tot){st.slots=0;st.start=0;const el=$(infoId);if(el)el.textContent='';return{view:[],start:0,slots:0}}
 const slots=st.zwin>0?Math.max(8,Math.min(tot+30,st.zwin)):(tot+st.rPad);
 const maxStart=Math.max(0,tot-2),start=st.zwin>0?Math.max(0,Math.min(maxStart,tot+st.rPad-st.zoff-slots)):0;
 if(st.zwin>0)st.zoff=Math.round(tot+st.rPad-start-slots);
 const end=Math.min(tot,start+slots),el=$(infoId);
 st.slots=slots;st.start=start;
 if(el)el.textContent=st.zwin>0?`${start+1}–${end} / ${tot} bars${st.yScale!==1?' · Y '+st.yScale.toFixed(1)+'x':''}`:`${tot} bars${st.yScale!==1?' · Y '+st.yScale.toFixed(1)+'x':''}`;
 return{view:arr.slice(start,end),start,slots}}
function zoomStepCtx(ctx,tot,dir,frac){const st=VIEW_ST[ctx];if(!tot)return;
 const f=frac==null?0.5:Math.max(0,Math.min(1,frac));
 const curSlots=st.zwin>0?st.zwin:(tot+st.rPad);
 const curStart=st.zwin>0?st.start:0;
 const anchor=curStart+f*curSlots;
 const newSlots=Math.max(8,Math.min(tot+30,Math.round(curSlots*(dir>0?0.85:1.18))));
 if(newSlots>=tot+st.rPad&&dir<0){st.zwin=0;st.zoff=0;return}
 const newStart=Math.max(0,Math.min(Math.max(0,tot-2),anchor-f*newSlots));
 st.zwin=newSlots;st.zoff=Math.round(tot+st.rPad-newStart-newSlots)}
function zoomChart(dir,frac){const arr=mainChartSrc().candles;if(!arr.length)return;zoomStepCtx('main',arr.length,dir,frac);drawCharts()}
function resetZoom(){Object.assign(VIEW_ST.main,{zwin:0,zoff:0,yScale:1,yShift:0});drawCharts()}
function zoomSk(dir,frac){if(!SK_DATA||!SK_DATA.candles||!SK_DATA.candles.length)return;zoomStepCtx('sk',SK_DATA.candles.length,dir,frac);drawStockCharts()}
function resetSkZoom(){Object.assign(VIEW_ST.sk,{zwin:0,zoff:0,yScale:1,yShift:0});drawStockCharts()}
function fsHeights(isFs,indObj,keys){if(!isFs)return{cv:0,vol:0,macd:0,rsi:0,oi:0};
 const av=Math.max(360,innerHeight-60),subs=keys.filter(k=>indObj[k]),subH=subs.length?Math.max(60,Math.min(96,Math.floor(av*0.42/subs.length))):0;
 const out={cv:Math.max(200,av-subH*subs.length-4)};keys.forEach(k=>out[k]=subH);return out}
function chartHeights(){return fsHeights(CHART_FS,IND,['vol','macd','rsi','dmi','smi','oi'])}
function toggleChartFS(){CHART_FS=!CHART_FS;$('chartCard').classList.toggle('chart-fs',CHART_FS);
 $('fsBtn').textContent=CHART_FS?'✕ Exit Full Screen':'⛶ Full Screen';document.body.style.overflow=CHART_FS?'hidden':'';drawCharts()}
function toggleSkFS(){SK_FS=!SK_FS;$('skChartCard').classList.toggle('chart-fs',SK_FS);
 $('skFsBtn').textContent=SK_FS?'✕ Exit Full Screen':'⛶ Full Screen';drawStockCharts()}
addEventListener('keydown',e=>{if(e.key=='Escape'){if(PEND_DRAW){PEND_DRAW=null;setTool('pan');return}if(TOOL!='pan'){setTool('pan');return}if(SK_FS)toggleSkFS();else if(CHART_FS)toggleChartFS();else if($('stkModal')&&$('stkModal').classList.contains('open')&&!STOCK_PAGE)closeStock()}});
function tvBg(x,w,h,pw){x.fillStyle=TC.tvbg;x.fillRect(0,0,w,h);x.strokeStyle=TC.tvsep;x.lineWidth=1;x.beginPath();x.moveTo(pw+0.5,0);x.lineTo(pw+0.5,h);x.stroke()}
function drawCrosshair(x,w,h,slots,sOff,hov,paneId,arr,valAtY){
 if(!hov||!slots)return;
 const pw=w-TV_PR,bw=pw/slots,k=hov.gi-sOff,cx=k*bw+bw/2;
 x.save();x.strokeStyle=TC.mut+'99';x.setLineDash([4,4]);x.lineWidth=1;
 if(cx>=0&&cx<=pw){x.beginPath();x.moveTo(cx,0);x.lineTo(cx,h);x.stroke();
  if(paneId=='cv'||paneId=='skCv'){const bar=arr[k];const tLbl=bar?bar.t:(hov.t||'');
   if(tLbl){const tw=Math.max(46,tLbl.length*6.5+12),tx=Math.max(2,Math.min(pw-tw-2,cx-tw/2));
    x.fillStyle=TC.tvblue;x.fillRect(tx,h-17,tw,16);x.fillStyle='#fff';x.font='600 10.5px sans-serif';x.textAlign='center';x.fillText(tLbl,tx+tw/2,h-5);x.textAlign='left'}}}
 if(hov.pane==paneId&&hov.my>=0&&hov.my<=h-2){
  x.beginPath();x.moveTo(0,hov.my);x.lineTo(pw,hov.my);x.stroke();
  if(valAtY){const lbl=valAtY(hov.my);if(lbl!=null){x.fillStyle=TC.tvblue;x.fillRect(pw+1,Math.max(1,Math.min(h-17,hov.my-8)),TV_PR-2,16);x.fillStyle='#fff';x.font='600 10.5px sans-serif';x.fillText(lbl,pw+6,Math.max(12,Math.min(h-5,hov.my+3)))}}}
 x.restore()}
function renderLeg(legId,arr,sOff,indObj,togFn,hov){const el=$(legId);if(!el)return;
 if(!arr.length){el.innerHTML='';return}
 const idx=(hov&&hov.gi-sOff>=0&&hov.gi-sOff<arr.length)?(hov.gi-sOff):(arr.length-1),b=arr[idx];
 const uc=b.c>=b.o?'var(--tvup)':'var(--tvdn)',chg=b.c-b.o,pct=b.o?(chg/b.o*100):0;
 const ohlc=`<span class="tv-ohlc"><b>${b.t}</b> O <span style="color:${uc}">${fmt(b.o)}</span> H <span style="color:${uc}">${fmt(b.h)}</span> L <span style="color:${uc}">${fmt(b.l)}</span> C <span style="color:${uc}">${fmt(b.c)}</span> <span style="color:${uc}">(${chg>=0?'+':''}${pct.toFixed(2)}%)</span>${b.v?` · V ${b.v>=1e5?L5(b.v):b.v}`:''}</span>`;
 const pill=(k,lbl,val)=>`<span class="tv-pill ${indObj[k]?'':'off'}" onclick="event.stopPropagation();${togFn}('${k}')" title="Click to ${indObj[k]?'hide':'show'} ${lbl}">${indObj[k]?'👁':'⊘'} ${lbl}${indObj[k]&&val?' '+val:''}</span>`;
 const stVal=b.st!=null?`<b style="color:${b.d==1?'var(--tvup)':'var(--tvdn)'}">${fmt(b.st,1)}</b>`:'';
 const extraPills=[['renko','Renko%'],['ema','EMA 9/21'],['vwap','VWAP'],['dc','Donchian'],['piv','Pivots']].filter(([k])=>indObj[k]).map(([k,l])=>pill(k,l,'')).join('');
 el.innerHTML=ohlc+pill('st','ST',stVal)+extraPills+pill('bb','Breaker','')+pill('hl','H/L','')}

function computeExtraInds(arr){
 const n=arr.length,out={ema9:[],ema21:[],vwap:[],vwapHasVol:false,dcUp:[],dcMid:[],dcDn:[],renkoTop:[],renkoBot:[],renkoDir:[],plusDi:[],minusDi:[],adx:[],smi:[],smiSig:[]};
 if(!n)return out;
 const ema=(src,len)=>{const k=2/(len+1),r=new Array(src.length).fill(null);let prev=null;
  for(let i=0;i<src.length;i++){const v=src[i];if(v==null)continue;prev=prev==null?v:(v-prev)*k+prev;r[i]=prev}return r};
 const cl=arr.map(a=>a.c);
 out.ema9=ema(cl,9);out.ema21=ema(cl,21);
 // Donchian 20
 for(let i=0;i<n;i++){let hi=-1e18,lo=1e18;const s=Math.max(0,i-19);
  for(let j=s;j<=i;j++){if(arr[j].h>hi)hi=arr[j].h;if(arr[j].l<lo)lo=arr[j].l}
  out.dcUp[i]=hi;out.dcDn[i]=lo;out.dcMid[i]=(hi+lo)/2}
 // Session VWAP (equal-weight TWAP fallback when spot volume == 0)
 const toMin=s=>{const p=String(s||'').split(':');return p.length>=2?(+p[0])*60+(+p[1]):-1};
 let pv=0,vv=0,tpSum=0,tpCnt=0;
 out.vwapHasVol=arr.some(a=>(a.v||0)>0);
 for(let i=0;i<n;i++){if(i>0&&toMin(arr[i].t)<toMin(arr[i-1].t)){pv=0;vv=0;tpSum=0;tpCnt=0}
  const tp=(arr[i].h+arr[i].l+arr[i].c)/3,vol=arr[i].v||0;
  pv+=tp*vol;vv+=vol;tpSum+=tp;tpCnt++;
  out.vwap[i]=vv>0?(pv/vv):(tpSum/tpCnt)}
 // Percentage Renko Trend Channel (0.10% brick step, 2-brick reversal)
 const pct=0.001;let box=Math.max(0.05,arr[0].c*pct),base=Math.round(arr[0].c/box)*box,rDir=arr[0].c>=arr[0].o?1:-1;
 for(let i=0;i<n;i++){const c=arr[i].c;box=Math.max(0.05,c*pct);
  if(rDir===1){if(c>=base+box){const steps=Math.floor((c-base)/box);base+=steps*box}else if(c<=base-2*box){rDir=-1;const steps=Math.floor((base-c)/box);base-=steps*box}}
  else{if(c<=base-box){const steps=Math.floor((base-c)/box);base-=steps*box}else if(c>=base+2*box){rDir=1;const steps=Math.floor((c-base)/box);base+=steps*box}}
  out.renkoDir[i]=rDir;
  if(rDir===1){out.renkoTop[i]=base;out.renkoBot[i]=base-2*box}else{out.renkoTop[i]=base+2*box;out.renkoBot[i]=base}}
 // Directional Movement (Wilder 14)
 const lenD=14;let trR=null,pR=null,mR=null,adxR=null;
 for(let i=0;i<n;i++){if(i===0){out.plusDi[i]=null;out.minusDi[i]=null;out.adx[i]=null;continue}
  const up=arr[i].h-arr[i-1].h,dn=arr[i-1].l-arr[i].l;
  const pdm=(up>dn&&up>0)?up:0,mdm=(dn>up&&dn>0)?dn:0;
  const tr=Math.max(arr[i].h-arr[i].l,Math.abs(arr[i].h-arr[i-1].c),Math.abs(arr[i].l-arr[i-1].c));
  trR=trR==null?tr:trR-(trR/lenD)+tr;pR=pR==null?pdm:pR-(pR/lenD)+pdm;mR=mR==null?mdm:mR-(mR/lenD)+mdm;
  const pdi=trR>0?100*(pR/trR):0,mdi=trR>0?100*(mR/trR):0,dx=(pdi+mdi)>0?100*Math.abs(pdi-mdi)/(pdi+mdi):0;
  adxR=adxR==null?dx:((adxR*(lenD-1)+dx)/lenD);
  out.plusDi[i]=pdi;out.minusDi[i]=mdi;out.adx[i]=adxR}
 // Stochastic Momentum Index (10, 3, 3)
 const rel=[],rng=[];
 for(let i=0;i<n;i++){let hh=-1e18,ll=1e18;const s=Math.max(0,i-9);
  for(let j=s;j<=i;j++){if(arr[j].h>hh)hh=arr[j].h;if(arr[j].l<ll)ll=arr[j].l}
  rel[i]=arr[i].c-(hh+ll)/2;rng[i]=hh-ll}
 const r2=ema(ema(rel,3),3),g2=ema(ema(rng,3),3);
 for(let i=0;i<n;i++)out.smi[i]=(g2[i]&&g2[i]>0)?Math.max(-100,Math.min(100,100*r2[i]/(0.5*g2[i]))):0;
 out.smiSig=ema(out.smi,3);
 return out;
}

function drawUserShapes(x,w,h,sc,items){
 const pw=w-TV_PR,Y=v=>h-18-(v-sc.L)/(sc.H-sc.L)*(h-28),X=i=>(i-sc.start)*sc.bw+sc.bw/2,yd=sc.H-sc.L<20?2:0;
 items.forEach(d=>{
  if(d.tool=='hline'){
   const yy=Y(d.p0);if(yy<4||yy>h-18)return;
   x.strokeStyle=TC.tvblue;x.lineWidth=1.5;x.beginPath();x.moveTo(0,yy);x.lineTo(pw,yy);x.stroke();x.lineWidth=1;
   x.fillStyle=TC.tvblue;x.fillRect(pw+1,Math.max(1,yy-8),TV_PR-2,16);x.fillStyle='#fff';x.font='600 10px sans-serif';x.fillText(fmt(d.p0,yd),pw+5,yy+3);
   return;
  }
  if(d.tool=='trend'){
   const ax0=X(d.i0),ay0=Y(d.p0),ax1=X(d.i1),ay1=Y(d.p1);
   x.strokeStyle=TC.tvblue;x.lineWidth=1.8;x.beginPath();x.moveTo(ax0,ay0);x.lineTo(ax1,ay1);x.stroke();x.lineWidth=1;
   [[ax0,ay0],[ax1,ay1]].forEach(([px,py])=>{x.fillStyle='#fff';x.beginPath();x.arc(px,py,3.5,0,7);x.fill();x.strokeStyle=TC.tvblue;x.lineWidth=1.5;x.stroke();x.lineWidth=1});
   return;
  }
  let x0=X(Math.min(d.i0,d.i1)),x1=X(Math.max(d.i0,d.i1));
  if(x1-x0<60)x1=x0+Math.max(60,sc.bw*5);
  x0=Math.max(0,Math.min(pw-2,x0));x1=Math.max(x0+20,Math.min(pw,x1));
  if(d.tool=='long'||d.tool=='short'){
   const ent=d.p0,oth=d.p1;let sl,tgt;
   if(d.tool=='long'){if(oth<=ent){sl=oth;tgt=ent+2*(ent-sl)}else{tgt=oth;sl=ent-(tgt-ent)/2}}
   else{if(oth>=ent){sl=oth;tgt=ent-2*(sl-ent)}else{tgt=oth;sl=ent+(ent-tgt)/2}}
   const ye=Y(ent),ys=Y(sl),yt=Y(tgt);
   x.fillStyle=TC.tvdn+'33';x.fillRect(x0,Math.min(ye,ys),x1-x0,Math.max(2,Math.abs(ys-ye)));
   x.fillStyle=TC.tvup+'33';x.fillRect(x0,Math.min(ye,yt),x1-x0,Math.max(2,Math.abs(yt-ye)));
   x.strokeStyle=TC.tvtx;x.lineWidth=1.5;x.beginPath();x.moveTo(x0,ye);x.lineTo(x1,ye);x.stroke();
   x.strokeStyle=TC.tvdn;x.lineWidth=1;x.strokeRect(x0,Math.min(ye,ys),x1-x0,Math.max(2,Math.abs(ys-ye)));
   x.strokeStyle=TC.tvup;x.strokeRect(x0,Math.min(ye,yt),x1-x0,Math.max(2,Math.abs(yt-ye)));
   const sp=ent?Math.abs(ent-sl)/ent*100:0,tp=ent?Math.abs(tgt-ent)/ent*100:0;
   x.font='10.5px sans-serif';
   x.fillStyle=TC.tvup;x.fillText(`TP 1:2 ${fmt(tgt,yd)} (+${tp.toFixed(1)}%)`,x0+4,d.tool=='long'?Math.max(12,yt+12):Math.min(h-20,yt-3));
   x.fillStyle=TC.tvtx;x.fillText(`${d.tool=='long'?'LONG':'SHORT'} ${fmt(ent,yd)}`,x0+4,ye-3);
   x.fillStyle=TC.tvdn;x.fillText(`SL ${fmt(sl,yd)} (-${sp.toFixed(1)}%)`,x0+4,d.tool=='long'?Math.min(h-20,ys-3):Math.max(12,ys+12));
  }else if(d.tool=='fib'){
   const ax0=X(d.i0),ay0=Y(d.p0),ax1=X(d.i1),ay1=Y(d.p1);
   x.strokeStyle=TC.mut;x.setLineDash([4,3]);x.beginPath();x.moveTo(ax0,ay0);x.lineTo(ax1,ay1);x.stroke();x.setLineDash([]);
   const y38=Y(d.p1+(d.p0-d.p1)*0.382),y61=Y(d.p1+(d.p0-d.p1)*0.618);
   x.fillStyle=TC.y+'1a';x.fillRect(x0,Math.min(y38,y61),x1-x0,Math.abs(y61-y38));
   [[0,'0',TC.mut],[0.236,'0.236',TC.tvdn],[0.382,'0.382',TC.y],[0.5,'0.5',TC.tvup],[0.618,'0.618',TC.tvblue],[0.786,'0.786',TC.tvdn],[1,'1',TC.mut]].forEach(([r,lbl,col])=>{
    const pv=d.p1+(d.p0-d.p1)*r,yy=Y(pv);if(yy<6||yy>h-18)return;
    x.strokeStyle=col+'cc';x.lineWidth=(r==0.5||r==0.618)?1.5:1;x.beginPath();x.moveTo(x0,yy);x.lineTo(x1,yy);x.stroke();x.lineWidth=1;
    x.fillStyle=col;x.font='10.5px sans-serif';x.fillText(`${lbl} (${fmt(pv,yd)})`,x0+4,yy-2)})
  }
 });
}
function drawPrice(c,arr,th,noPos,bbData,slStart,indObj,scaleKey,slotsArg,exFull){const st=setup(c,th);if(!st)return;const[x,w,h]=st;
 const sk=scaleKey||(noPos?'sk':'main'),vst=VIEW_ST[sk],cfgInd=indObj||IND,pw=w-TV_PR;
 tvBg(x,w,h,pw);
 renderLeg(noPos?'skCvLeg':'cvLeg',arr,slStart||0,cfgInd,noPos?'togSkInd':'togInd',vst.hov);
 if(!arr.length){x.fillStyle=TC.mut;x.fillText('Waiting for first completed candle...',12,28);return}
 const bb=bbData!==undefined?bbData:(noPos?(SK_DATA&&SK_DATA.bb):(mainChartSrc().bb)),sOff=slStart||0,showST=!!cfgInd.st,showBB=!!cfgInd.bb,showHL=!!cfgInd.hl;
 const ex=exFull||computeExtraInds(arr),exOff=exFull?sOff:0;
 const lo0=Math.min(...arr.map((a,i)=>{const gi=exOff+i;return Math.min(a.l,(showST&&a.st!=null)?a.st:a.l,(showBB&&a.sl!=null)?a.sl:a.l,(cfgInd.renko&&ex.renkoBot[gi]!=null)?ex.renkoBot[gi]:a.l,(cfgInd.dc&&ex.dcDn[gi]!=null)?ex.dcDn[gi]:a.l)})),
  hi0=Math.max(...arr.map((a,i)=>{const gi=exOff+i;return Math.max(a.h,(showST&&a.st!=null)?a.st:a.h,(showBB&&a.sl!=null)?a.sl:a.h,(cfgInd.renko&&ex.renkoTop[gi]!=null)?ex.renkoTop[gi]:a.h,(cfgInd.dc&&ex.dcUp[gi]!=null)?ex.dcUp[gi]:a.h)})),pad0=(hi0-lo0)*.06||1;
 const mid=(hi0+lo0)/2+vst.yShift,half=((hi0-lo0)/2+pad0)/Math.max(0.2,vst.yScale),L=mid-half,H=mid+half;
 const n=arr.length,slots=slotsArg||n,bw=pw/slots,cw=Math.max(1.5,Math.min(28,bw*.72)),Y=v=>h-18-(v-L)/(H-L)*(h-28),yd=H-L<20?2:0;
 LAST_SCALE[sk]={start:sOff,n,slots,bw,L,H,w,h};
 x.strokeStyle=TC.tvgrid;x.fillStyle=TC.mut;x.font='10.5px sans-serif';
 for(let i=0;i<=5;i++){const v=L+(H-L)*i/5,y=Math.round(Y(v))+0.5;x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.fillText(fmt(v,yd),pw+6,y+3)}
 const vStep=Math.max(1,Math.ceil(n/6));
 for(let i=0;i<n;i+=vStep){const gx=Math.round(i*bw+bw/2)+0.5;x.beginPath();x.moveTo(gx,0);x.lineTo(gx,h-18);x.stroke()}
 x.strokeStyle=TC.tvsep;x.beginPath();x.moveTo(0,h-18.5);x.lineTo(w,h-18.5);x.stroke();
 if(cfgInd.renko){for(let i=1;i<n;i++){const g0=exOff+i-1,g1=exOff+i;if(ex.renkoTop[g0]==null||ex.renkoTop[g1]==null)continue;
   const x0=(i-1)*bw+bw/2,x1=i*bw+bw/2,up=ex.renkoDir[g1]===1;
   x.fillStyle=(up?TC.tvup:TC.tvdn)+'26';x.beginPath();x.moveTo(x0,Y(ex.renkoTop[g0]));x.lineTo(x1,Y(ex.renkoTop[g1]));x.lineTo(x1,Y(ex.renkoBot[g1]));x.lineTo(x0,Y(ex.renkoBot[g0]));x.closePath();x.fill()}
  [[ex.renkoTop,1],[ex.renkoBot,0]].forEach(([sArr])=>{x.lineWidth=1.5;for(let i=1;i<n;i++){const g0=exOff+i-1,g1=exOff+i;if(sArr[g0]==null||sArr[g1]==null)continue;
   x.strokeStyle=ex.renkoDir[g1]===1?TC.tvup:TC.tvdn;x.beginPath();x.moveTo((i-1)*bw+bw/2,Y(sArr[g0]));x.lineTo(i*bw+bw/2,Y(sArr[g1]));x.stroke()}x.lineWidth=1})}
 if(cfgInd.dc){x.fillStyle='#26c6da18';x.beginPath();
  for(let i=0;i<n;i++){const px=i*bw+bw/2,py=Y(ex.dcUp[exOff+i]);i?x.lineTo(px,py):x.moveTo(px,py)}
  for(let i=n-1;i>=0;i--){x.lineTo(i*bw+bw/2,Y(ex.dcDn[exOff+i]))}x.closePath();x.fill();
  [[ex.dcUp,'#26c6da',[]],[ex.dcDn,'#26c6da',[]],[ex.dcMid,'#ff9800',[3,3]]].forEach(([sArr,col,ds])=>{
   x.strokeStyle=col;x.setLineDash(ds);x.beginPath();arr.forEach((_,i)=>{const px=i*bw+bw/2,py=Y(sArr[exOff+i]);i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke();x.setLineDash([])})}
 if(cfgInd.piv&&bb&&bb.levels&&bb.levels.pdh!=null&&bb.levels.pdl!=null&&bb.levels.pdc!=null){
  const ph=bb.levels.pdh,pl=bb.levels.pdl,pc=bb.levels.pdc,pp=(ph+pl+pc)/3,r1=2*pp-pl,s1=2*pp-ph,r2=pp+(ph-pl),s2=pp-(ph-pl);
  [[r2,'R2',TC.tvdn],[r1,'R1',TC.tvdn],[pp,'PP',TC.y],[s1,'S1',TC.tvup],[s2,'S2',TC.tvup]].forEach(([pv,lbl,col])=>{
   const y=Y(pv);if(y<10||y>h-22)return;x.strokeStyle=col+'aa';x.setLineDash([6,4]);x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.setLineDash([]);
   x.fillStyle=col;x.fillText(`${lbl} ${fmt(pv,yd)}`,8,y-3)})}
 if(showBB&&bb&&bb.boxes){bb.boxes.forEach(bx=>{const x0=Math.max(0,(bx.i0-sOff)*bw+bw/2),yT=Y(bx.top),yB=Y(bx.btm),bh=Math.max(2,Math.abs(yB-yT));
  const preC=bx.kind=='bull'?'#2157f3':'#ff5d00',brkC=bx.kind=='bull'?'#ff1100':'#0cb51a';
  if(bx.breaker&&bx.bi!=null){const xb=Math.max(0,Math.min(pw,(bx.bi-sOff)*bw+bw/2));
   if(xb>x0){x.fillStyle=preC+'2e';x.fillRect(x0,Math.min(yT,yB),xb-x0,bh);x.strokeStyle=preC+'aa';x.strokeRect(x0,Math.min(yT,yB),xb-x0,bh)}
   if(xb<pw){x.fillStyle=brkC+'2e';x.fillRect(xb,Math.min(yT,yB),pw-xb,bh);x.strokeStyle=brkC;x.setLineDash([4,3]);x.beginPath();x.moveTo(xb,yT);x.lineTo(pw,yT);x.moveTo(xb,yB);x.lineTo(pw,yB);x.stroke();x.setLineDash([])}}
  else if(x0<pw){x.fillStyle=preC+'2e';x.fillRect(x0,Math.min(yT,yB),pw-x0,bh);x.strokeStyle=preC+'aa';x.beginPath();x.moveTo(x0,yT);x.lineTo(pw,yT);x.moveTo(x0,yB);x.lineTo(pw,yB);x.stroke()}})}
 if(showHL&&bb&&bb.levels){const lv=bb.levels;
  [['th','High',TC.tvdn,[2,3]],['tl','Low',TC.tvup,[2,3]],['pdh','PDH',TC.tvdn,[5,3]],['pdl','PDL',TC.tvup,[5,3]],['pdc','PDC',TC.tvblue,[4,4]]].forEach(([k,lbl,col,ds])=>{
   if(lv[k]==null)return;const y=Y(lv[k]);if(y<10||y>h-22)return;
   x.strokeStyle=col+'aa';x.setLineDash(ds);x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.setLineDash([]);
   x.fillStyle=col;x.fillText(lbl+' '+fmt(lv[k],yd),pw-90,y-3)})}
 arr.forEach((a,i)=>{const cx=i*bw+bw/2,up=a.c>=a.o,col=up?TC.tvup:TC.tvdn;
  x.strokeStyle=x.fillStyle=col;
  x.beginPath();x.moveTo(cx,Y(a.h));x.lineTo(cx,Y(a.l));x.stroke();
  const t=Y(Math.max(a.o,a.c)),b=Y(Math.min(a.o,a.c)),bh=Math.max(1.2,b-t);
  if(CANDLE_STYLE=='hollow'&&up&&cw>=3){x.fillStyle=TC.tvbg;x.fillRect(cx-cw/2,t,cw,bh);x.strokeRect(cx-cw/2,t,cw,bh)}
  else x.fillRect(cx-cw/2,t,Math.max(1,cw),bh)});
 if(cfgInd.ema){[[ex.ema9,TC.tvblue],[ex.ema21,'#ff9800']].forEach(([sArr,col])=>{
  x.strokeStyle=col;x.lineWidth=1.5;x.beginPath();let s0=false;
  arr.forEach((_,i)=>{const v=sArr[exOff+i];if(v==null)return;const px=i*bw+bw/2,py=Y(v);if(!s0){x.moveTo(px,py);s0=true}else x.lineTo(px,py)});x.stroke();x.lineWidth=1})}
 if(cfgInd.vwap){x.strokeStyle='#e040fb';x.lineWidth=1.7;x.beginPath();let s0=false;
  arr.forEach((_,i)=>{const v=ex.vwap[exOff+i];if(v==null)return;const px=i*bw+bw/2,py=Y(v);if(!s0){x.moveTo(px,py);s0=true}else x.lineTo(px,py)});x.stroke();x.lineWidth=1}
 if(showST){x.lineWidth=2;for(let i=1;i<n;i++){const a=arr[i],p=arr[i-1];if(p.st==null||a.st==null)continue;x.strokeStyle=a.d==1?TC.tvup:TC.tvdn;x.beginPath();x.moveTo((i-1)*bw+bw/2,Y(p.st));x.lineTo(i*bw+bw/2,Y(a.st));x.stroke()}x.lineWidth=1}
 if(showBB){x.lineWidth=2;x.strokeStyle=TC.tvdn+'cc';let inSl=false;x.beginPath();
  arr.forEach((a,i)=>{const cx=i*bw+bw/2;if(a.sl==null){inSl=false;return}const sy=Y(a.sl);if(!inSl){x.moveTo(cx,sy);inSl=true}else{x.lineTo(cx,Y(arr[i-1].sl??a.sl));x.lineTo(cx,sy)}});x.stroke();x.lineWidth=1;
  arr.forEach((a,i)=>{const cx=i*bw+bw/2;
   if(a.bl){const y=Math.min(h-22,Y(a.l)+11);x.fillStyle=TC.tvup;x.fillText('▲L',cx-7,y)}
   if(a.bs){const y=Math.max(12,Y(a.h)-5);x.fillStyle=TC.tvdn;x.fillText('▼S',cx-7,y)}})}
 const last=arr[n-1];
 if(last&&last.c!=null){const ly=Y(last.c),lCol=last.c>=last.o?TC.tvup:TC.tvdn;
  if(ly>=4&&ly<=h-20){x.strokeStyle=lCol+'cc';x.setLineDash([3,3]);x.beginPath();x.moveTo(0,ly);x.lineTo(pw,ly);x.stroke();x.setLineDash([]);
   x.fillStyle=lCol;x.fillRect(pw+1,Math.max(1,Math.min(h-34,ly-8)),TV_PR-2,16);x.fillStyle='#fff';x.font='700 10.5px sans-serif';x.fillText(fmt(last.c,yd),pw+6,Math.max(12,Math.min(h-22,ly+3)))}}
 x.fillStyle=TC.mut;x.font='10.5px sans-serif';
 for(let i=0;i<n;i+=vStep){x.fillText(arr[i].t,Math.max(2,Math.min(pw-42,i*bw+bw/2-14)),h-4)}
 if(n>1)x.fillText(arr[n-1].t,Math.max(2,Math.min(pw-42,(n-1)*bw+bw/2-14)),h-4);
 if(!noPos&&S&&S.accounts)(S.accounts||[]).forEach(a=>{if(a.position){const y=Y(a.position.strike);if(y>4&&y<h-20){x.strokeStyle=TC.y;x.setLineDash([4,3]);x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.setLineDash([]);x.fillStyle=TC.y;x.fillText((a.position.direction||'SHORT')+' '+a.position.option_type+' '+a.position.strike,6,y-3)}}})
 const dk=drawKey(sk),shapes=(DRAWS[dk]||[]).concat(PEND_DRAW&&PEND_DRAW.ctx==sk?[PEND_DRAW]:[]);
 if(shapes.length)drawUserShapes(x,w,h,LAST_SCALE[sk],shapes);
 drawCrosshair(x,w,h,slots,sOff,vst.hov,c.id,arr,my=>fmt(L+(h-18-my)/(h-28)*(H-L),yd))}
function drawVol(c,arr,th,slotsArg,sOffArg,hov){const st=setup(c,th);if(!st)return;const[x,w,h]=st;if(!arr.length)return;
 const pw=w-TV_PR,n=arr.length,slots=slotsArg||n,bw=pw/slots,vw=Math.max(1.5,Math.min(28,bw*.72)),vols=arr.map(a=>a.v||0),mx=Math.max(...vols);
 tvBg(x,w,h,pw);
 if(mx<=0){x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText('Volume: 0 (spot index has no exchange volume)',8,Math.round(h/2)+3);drawCrosshair(x,w,h,slots,sOffArg||0,hov,c.id,arr);return}
 const Y=v=>h-4-(v/mx)*(h-18);
 arr.forEach((a,i)=>{const v=a.v||0,y=Y(v),cx=i*bw+bw/2;x.fillStyle=(a.c>=a.o?TC.tvup:TC.tvdn)+'88';x.fillRect(cx-vw/2,y,vw,Math.max(1,h-4-y))});
 const lv=vols[n-1];x.fillStyle=TC.mut;x.font='10.5px sans-serif';
 x.fillText(mx>=1e5?L5(mx):mx.toLocaleString('en-IN'),pw+6,14);
 x.fillText('Volume: '+(lv>=1e5?L5(lv):lv.toLocaleString('en-IN')),8,13);
 drawCrosshair(x,w,h,slots,sOffArg||0,hov,c.id,arr,my=>{const v=(h-4-my)/(h-18)*mx;return v>=0?(v>=1e5?L5(v):Math.round(v).toLocaleString('en-IN')):null})}
function drawMacd(c,arr,th,slotsArg,sOffArg,hov){const st=setup(c,th);if(!st)return;const[x,w,h]=st;if(!arr.length)return;
 const pw=w-TV_PR,n=arr.length,slots=slotsArg||n,bw=pw/slots,mw=Math.min(28,bw*.72),m=Math.max(...arr.map(a=>Math.max(Math.abs(a.m||0),Math.abs(a.s||0),Math.abs(a.hi||0))))||1,Y=v=>h/2-v/m*(h/2-8);
 tvBg(x,w,h,pw);
 x.strokeStyle=TC.tvgrid;x.beginPath();x.moveTo(0,h/2);x.lineTo(pw,h/2);x.stroke();
 arr.forEach((a,i)=>{x.fillStyle=a.hi>=0?TC.tvup+'99':TC.tvdn+'99';const y=Y(a.hi),cx=i*bw+bw/2;x.fillRect(cx-mw/2,Math.min(y,h/2),Math.max(1.2,mw),Math.abs(y-h/2))});
 [['m',TC.tvblue],['s','#ff9800']].forEach(([k,col])=>{x.strokeStyle=col;x.lineWidth=1.5;x.beginPath();arr.forEach((a,i)=>{const px=i*bw+bw/2,py=Y(a[k]);i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke();x.lineWidth=1});
 x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText('MACD (12, 26, 9)',8,13);x.fillText(m.toFixed(1),pw+6,13);x.fillText((-m).toFixed(1),pw+6,h-4);
 drawCrosshair(x,w,h,slots,sOffArg||0,hov,c.id,arr,my=>((h/2-my)/(h/2-8)*m).toFixed(2))}
function drawRsi(c,arr,th,slotsArg,sOffArg,hov){const st=setup(c,th);if(!st)return;const[x,w,h]=st;if(!arr.length)return;
 const pw=w-TV_PR,n=arr.length,slots=slotsArg||n,bw=pw/slots,Y=v=>h-8-(v/100)*(h-22);
 tvBg(x,w,h,pw);
 x.fillStyle='#7e57c218';x.fillRect(0,Y(70),pw,Y(30)-Y(70));
 [[70,TC.tvdn,[3,3]],[50,TC.tvgrid,[2,4]],[30,TC.tvup,[3,3]]].forEach(([lvl,col,ds])=>{const y=Y(lvl);x.strokeStyle=col;x.setLineDash(ds);x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.setLineDash([]);x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText(lvl,pw+6,y+3)});
 const hasR=arr.some(a=>a.r!=null);
 if(!hasR){x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText('RSI (14): waiting for next candle update...',8,14);drawCrosshair(x,w,h,slots,sOffArg||0,hov,c.id,arr);return}
 x.strokeStyle='#ab47bc';x.lineWidth=1.8;x.beginPath();let started=false;
 arr.forEach((a,i)=>{if(a.r==null)return;const px=i*bw+bw/2,py=Y(a.r);if(!started){x.moveTo(px,py);started=true}else x.lineTo(px,py)});
 x.stroke();x.lineWidth=1;
 const lr=arr[n-1].r;x.font='10.5px sans-serif';x.fillStyle=lr>=70?TC.tvdn:lr<=30?TC.tvup:'#ab47bc';
 x.fillText('RSI (14): '+(lr==null?'-':lr.toFixed(1)),8,13);
 drawCrosshair(x,w,h,slots,sOffArg||0,hov,c.id,arr,my=>Math.max(0,Math.min(100,(h-8-my)/(h-22)*100)).toFixed(1))}
function drawDhanOi(c,arr,th,slotsArg,sOffArg,hov,today0){const st=setup(c,th);if(!st)return;const[x,w,h]=st;if(!arr.length)return;
 const pw=w-TV_PR;tvBg(x,w,h,pw);
 const log=(C&&C.oi_log)||[],hist=(C&&C.history)||[],toMin=s=>{const p=String(s||'').split(':');return p.length>=2?(+p[0])*60+(+p[1]):-1};
 const pts=log.length?log.map(r=>({m:toMin(r.time),ce:r.ce_coi,pe:r.pe_coi,pcr:r.pcr})):hist.map(r=>({m:toMin(r.t),ce:r.ce_doi,pe:r.pe_doi,pcr:r.pcr}));
 if(!pts.length){x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText('Dhan OI: waiting for option chain data...',8,Math.round(h/2)+3);return}
 const n=arr.length,slots=slotsArg||n,sOff=sOffArg||0,bw=pw/slots,tf=activeMainTf();
 const tStart=today0!=null?today0:0;
 const aligned=arr.map((a,i)=>{if(sOff+i<tStart)return null;const cm=toMin(a.t)+tf;let best=null;for(let j=0;j<pts.length;j++){if(pts[j].m<=cm)best=pts[j]}return best});
 const valid=aligned.filter(Boolean);
 if(!valid.length){x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText('Dhan OI: no matching session bars yet',8,Math.round(h/2)+3);drawCrosshair(x,w,h,slots,sOff,hov,c.id,arr);return}
 const vals=valid.flatMap(v=>[v.ce,v.pe]),hi=Math.max(...vals),lo=Math.min(...vals),pad=(hi-lo)*.1||1,H=hi+pad,L=lo-pad,rg=(H-L)||1,Y=v=>h-8-(v-L)/rg*(h-24);
 x.strokeStyle=TC.tvgrid;x.font='10.5px sans-serif';for(let i=0;i<=2;i++){const v=L+rg*i/2,y=Y(v);x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.fillStyle=TC.mut;x.fillText(L5(v),pw+6,y+3)}
 [['ce',TC.tvdn],['pe',TC.tvup]].forEach(([k,col])=>{x.strokeStyle=col;x.fillStyle=col;x.lineWidth=1.8;let s0=false,cnt=0,lx=0,ly=0;x.beginPath();
  aligned.forEach((v,i)=>{if(!v)return;const px=i*bw+bw/2,py=Y(v[k]);lx=px;ly=py;cnt++;if(!s0){x.moveTo(px,py);s0=true}else x.lineTo(px,py)});
  if(cnt===1){x.beginPath();x.arc(lx,ly,3,0,7);x.fill()}else x.stroke();x.lineWidth=1});
 const lp=valid[valid.length-1],net=lp.pe-lp.ce;
 x.fillStyle=TC.mut;x.fillText(`Dhan OI (${log.length?'COI':'ΔOI'}):`,8,13);
 x.fillStyle=TC.tvup;x.fillText('PE '+sgn(lp.pe),102,13);
 x.fillStyle=TC.tvdn;x.fillText('CE '+sgn(lp.ce),174,13);
 x.fillStyle=net>=0?TC.tvup:TC.tvdn;x.fillText('Net '+sgn(net)+(lp.pcr!=null?' · PCR '+Number(lp.pcr).toFixed(2):''),244,13);
 drawCrosshair(x,w,h,slots,sOff,hov,c.id,arr,my=>L5(L+(h-8-my)/(h-24)*rg))}
function drawDmi(c,arr,th,slotsArg,sOffArg,hov,exFull){const st=setup(c,th);if(!st)return;const[x,w,h]=st;if(!arr.length)return;
 const pw=w-TV_PR,n=arr.length,slots=slotsArg||n,bw=pw/slots,sOff=sOffArg||0,ex=exFull||computeExtraInds(arr),exOff=exFull?sOff:0;
 tvBg(x,w,h,pw);
 const vals=[];for(let i=0;i<n;i++){const g=exOff+i;[ex.plusDi[g],ex.minusDi[g],ex.adx[g]].forEach(v=>{if(v!=null)vals.push(v)})}
 const mx=Math.max(40,...vals,1),Y=v=>h-6-(v/mx)*(h-20);
 [[25,TC.tvgrid,[3,3]],[50,TC.tvgrid,[2,4]]].forEach(([lvl,col,ds])=>{const y=Y(lvl);if(y>10&&y<h-6){x.strokeStyle=col;x.setLineDash(ds);x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.setLineDash([]);x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText(lvl,pw+6,y+3)}});
 [[ex.plusDi,TC.tvup],[ex.minusDi,TC.tvdn],[ex.adx,'#ff9800']].forEach(([sArr,col])=>{
  x.strokeStyle=col;x.lineWidth=1.5;x.beginPath();let s0=false;
  arr.forEach((_,i)=>{const v=sArr[exOff+i];if(v==null)return;const px=i*bw+bw/2,py=Y(v);if(!s0){x.moveTo(px,py);s0=true}else x.lineTo(px,py)});x.stroke();x.lineWidth=1});
 const lg=exOff+n-1;x.font='10.5px sans-serif';
 x.fillStyle=TC.mut;x.fillText('DMI (14):',8,13);
 x.fillStyle=TC.tvup;x.fillText('+DI '+(ex.plusDi[lg]!=null?ex.plusDi[lg].toFixed(1):'-'),68,13);
 x.fillStyle=TC.tvdn;x.fillText('-DI '+(ex.minusDi[lg]!=null?ex.minusDi[lg].toFixed(1):'-'),126,13);
 x.fillStyle='#ff9800';x.fillText('ADX '+(ex.adx[lg]!=null?ex.adx[lg].toFixed(1):'-'),184,13);
 drawCrosshair(x,w,h,slots,sOff,hov,c.id,arr,my=>((h-6-my)/(h-20)*mx).toFixed(1))}
function drawSmi(c,arr,th,slotsArg,sOffArg,hov,exFull){const st=setup(c,th);if(!st)return;const[x,w,h]=st;if(!arr.length)return;
 const pw=w-TV_PR,n=arr.length,slots=slotsArg||n,bw=pw/slots,sOff=sOffArg||0,ex=exFull||computeExtraInds(arr),exOff=exFull?sOff:0;
 tvBg(x,w,h,pw);const Y=v=>h-6-((v+100)/200)*(h-20);
 [[40,TC.tvdn,[3,3]],[0,TC.tvgrid,[2,4]],[-40,TC.tvup,[3,3]]].forEach(([lvl,col,ds])=>{const y=Y(lvl);x.strokeStyle=col;x.setLineDash(ds);x.beginPath();x.moveTo(0,y);x.lineTo(pw,y);x.stroke();x.setLineDash([]);x.fillStyle=TC.mut;x.font='10.5px sans-serif';x.fillText(lvl,pw+6,y+3)});
 [[ex.smi,'#26c6da'],[ex.smiSig,'#ff9800']].forEach(([sArr,col])=>{
  x.strokeStyle=col;x.lineWidth=1.5;x.beginPath();let s0=false;
  arr.forEach((_,i)=>{const v=sArr[exOff+i];if(v==null)return;const px=i*bw+bw/2,py=Y(v);if(!s0){x.moveTo(px,py);s0=true}else x.lineTo(px,py)});x.stroke();x.lineWidth=1});
 const lg=exOff+n-1;x.font='10.5px sans-serif';
 x.fillStyle='#26c6da';x.fillText('SMI: '+(ex.smi[lg]!=null?ex.smi[lg].toFixed(1):'-'),8,13);
 x.fillStyle='#ff9800';x.fillText('Sig: '+(ex.smiSig[lg]!=null?ex.smiSig[lg].toFixed(1):'-'),86,13);
 drawCrosshair(x,w,h,slots,sOff,hov,c.id,arr,my=>(((h-6-my)/(h-20)*200)-100).toFixed(1))}
function drawEq(c,pts){const st=setup(c);if(!st)return;const[x,w,h]=st;if(pts.length<1){x.fillStyle=TC.mut;x.fillText('No closed trades yet',10,20);return}
 const ys=[0,...pts],lo=Math.min(...ys),hi=Math.max(...ys),pad=(hi-lo)*.1||1,L=lo-pad,H=hi+pad,Y=v=>h-12-(v-L)/(H-L)*(h-24),n=ys.length,X=i=>8+i*(w-16)/Math.max(1,n-1);
 x.strokeStyle=TC.line;x.beginPath();x.moveTo(0,Y(0));x.lineTo(w,Y(0));x.stroke();
 const last=ys[n-1];x.strokeStyle=last>=0?TC.g:TC.r;x.lineWidth=2;x.beginPath();ys.forEach((v,i)=>i?x.lineTo(X(i),Y(v)):x.moveTo(X(i),Y(v)));x.stroke();x.lineWidth=1;
 x.fillStyle=TC.mut;x.font='10px sans-serif';x.fillText(fmt(last,0),w-60,12)}
function renderTopPnl(){
 const s=S,t=OV&&OV.totals;
 const symTr=s?s.accounts.flatMap(a=>a.trades):[];
 const symWins=symTr.filter(x=>x.pnl>0).length;
 const symWr=symTr.length?Math.round(symWins*100/symTr.length)+'%':'-';
 if(t){
  $('net').innerHTML=money(t.net);$('real').innerHTML=money(t.realized);$('unreal').innerHTML=money(t.unrealized);
  const allWr=t.trades?Math.round((t.wins||0)*100/t.trades)+'%':'-';
  $('wr').textContent=t.trades+' / '+allWr;
  const symTag=s?` &middot; ${s.symbol}: `:'';
  $('netSub').innerHTML=`All symbols (${t.open_positions} open)`+(s?symTag+money(s.totals.net):'');
  $('realSub').innerHTML='All symbols'+(s?symTag+money(s.totals.realized):'');
  $('unrealSub').innerHTML=`${t.open_positions} open position${t.open_positions==1?'':'s'}`+(s?symTag+money(s.totals.unrealized):'');
  $('wrSub').innerHTML='All symbols'+(s?`${symTag}${symTr.length} / ${symWr}`:'');
 }else if(s){
  $('net').innerHTML=money(s.totals.net);$('real').innerHTML=money(s.totals.realized);$('unreal').innerHTML=money(s.totals.unrealized);
  $('wr').textContent=symTr.length+' / '+symWr;
  $('netSub').textContent=$('realSub').textContent=$('unrealSub').textContent=$('wrSub').textContent=s.symbol;
 }
}
async function load(){let s;try{s=await(await fetch(q('/api/status'))).json()}catch(e){$('status').textContent='DISCONNECTED';$('status').className='badge bad';return}
 if(s.error){$('status').textContent=s.error;$('status').className='badge bad';return}
 if(!SYM)SYM=s.symbol;S=s;$('strat').textContent=((ST&&ST.ui.title)||s.strategy)+' · '+s.config.symbol+(s.trade_enabled?'':' (watch only)');document.title=((ST&&ST.ui.title)||'Treemurti Bot')+' · '+s.config.symbol;const mtf=activeMainTf();$('ctitle').textContent=s.config.symbol+' · '+(mtf==60?'1H':mtf+'m');syncMainTfBtns();$('clsSymBtn').textContent='Close '+s.config.symbol+' Positions';$('dlTr').href=q('/api/trades.csv');$('dlPos').href=q('/api/positions.csv');$('dlOi').href=q('/api/oi_log.csv');$('mode').textContent=s.mode;$('mode').className='badge '+(s.mode=='LIVE'?'live':'paper');
 $('status').textContent=s.status+(s.paused?' · ENTRIES PAUSED':'')+(s.trade_enabled?'':' · WATCH ONLY'+(s.watch_reason?' ('+s.watch_reason+')':''));$('status').className='badge '+(s.paused?'bad':s.status=='RUNNING'?'ok':'mut');
 $('sig').textContent=s.signal||'-';$('sig').className='sig '+(s.signal||'NEUTRAL');
 const m=Math.floor(s.next_candle_in/60),sec=s.next_candle_in%60;$('nxt').textContent=m+':'+String(sec).padStart(2,'0');$('clock').textContent=s.now+' IST';
 $('startBtn').disabled=!s.paused;$('pauseBtn').disabled=!!s.paused;$('startBtn').textContent=s.paused?'\u25B6 Start algo':'\u25CF Running';
 renderTopPnl();
 $('spot').textContent=fmt(s.spot);const lc=s.last_candle;
 $('ind').innerHTML=lc?`<span class="${lc.st_dir==1?'ok':'bad'}">${lc.st_dir==1?'GREEN':'RED'}</span> ${fmt(lc.st_line,1)}<br><span class="mut">MACD ${fmt(lc.macd,2)} / Sig ${fmt(lc.macd_signal,2)}</span>`:'-';
 $('err').textContent=s.errors+' / '+dur(s.uptime);
 const c=s.config;$('cfg').innerHTML=c.strategy_mode==='day_low_breaker'
  ?`Day Low/High Breaker · ${c.tf}m<br>SL: OB / Swing (spot) · TP1: 1.5R book 50% (1 lot closes fully)<br>Runner: cost then new OB trail<br>No new entry after ${c.no_entry_after} · Force close ${c.force_close}`
  :`ST ${c.st} · MACD ${c.macd} · ${c.tf}m<br>SL ${c.sl_pct}% · Target ${c.tgt_pct}%${c.sl_to_cost_pnl>0?' · SL→Cost ₹'+c.sl_to_cost_pnl:''}<br>Hedge: ${c.hedge?'ON':'OFF'}<br>No new entry after ${c.no_entry_after} · Force close ${c.force_close}`;
 renderLiveTrades();
 refreshMainTf(false);loadOrders();drawCharts()}
let SC={idx:'F&O STOCKS',sub:'idx'};
function scSub(x){SC.sub=x;$('sc-idx').style.display=x=='idx'?'':'none';$('sc-lvp').style.display=x=='lvp'?'':'none';document.querySelectorAll('.sctb').forEach(b=>b.classList.toggle('on',b.dataset.s==x))}
function scPick(n){SC.idx=n;SC.rules={};loadScan()}
SC.rules={};
function scRuleCell(sym){const x=SC.rules[sym];if(!x)return '<span class="mut">-</span>';if(x.signal=='NA')return '<span class="mut">no data</span>';
 return '<span class="'+(x.match?(x.want=='BULL'?'ok':'bad'):'mut')+'"><b>'+x.signal+'</b></span> <span class="mut">'+x.score+'</span>'+(x.match?' &#10003;':'')}
async function scRules(force){if(TAB!='scan')return;try{
 if(!force&&!$('scRAuto').checked)return;
 $('scRAsof').textContent='scanning...';
 const r=await(await fetch('/api/scan/rules?index='+encodeURIComponent(SC.idx))).json();
 if(r.error){$('scRErr').textContent='Rules scan error: '+r.error;$('scRAsof').textContent='';return}$('scRErr').textContent='';
 $('scRAsof').textContent='as of '+r.asof+' (candle '+((r.rows.find(x=>x.bar)||{}).bar||'-')+')';
 SC.rules={};r.rows.forEach(x=>SC.rules[x.stock]=x);
 const H=['Stock','List','Needs','Signal','Score','Quality','Patterns','ATR','Setup?'];
 table($('scRT'),H,r.rows.map(x=>['<b>'+x.stock+'</b>',x.list,x.want,x.signal||'-',x.score==null?'-':x.score,x.quality||'-',(x.patterns||[]).join(', ')||'-',x.atr?x.atr.toFixed(2):'-',x.match?'<span class="ok"><b>YES &#10003; '+(x.want=='BULL'?'BUY FUT':'SELL FUT')+'</b></span>':'<span class="mut">no</span>']));
 loadScan();
}catch(e){$('scRErr').textContent='Rules scan error: '+e;$('scRAsof').textContent=''}}
function scPct(v){return v==null?'-':'<span class="'+(v>0?'ok':v<0?'bad':'')+'">'+(v>0?'+':'')+v.toFixed(2)+'%</span>'}
async function loadScan(){if(TAB!='scan'||SC.sub!='idx')return;try{
 const r=await(await fetch('/api/scan?index='+encodeURIComponent(SC.idx))).json();
 if(r.error){$('scErr').textContent='Scanner error: '+r.error;return}$('scErr').textContent='';
 $('scAsof').textContent='as of '+r.asof;
 const cards=[{symbol:'F&O STOCKS',ltp:null,pct:null}].concat(r.indices);
 const extra=(r.names||[]).filter(n=>n!='F&O STOCKS'&&!r.indices.some(i=>i.symbol==n)).map(n=>({symbol:n,ltp:null,pct:null}));
 $('scIdx').innerHTML=cards.concat(extra).map(i=>'<button class="'+(i.symbol==r.name?'pri':'')+'" data-n="'+i.symbol.replace(/"/g,'')+'" onclick="scPick(this.dataset.n)" style="min-width:120px;text-align:left"><b>'+i.symbol+'</b><br><span style="font-size:11px">'+(i.ltp==null?'':fmt(i.ltp)+' ')+scPct(i.pct)+'</span></button>').join('');
 const b=r.breadth;$('scBr').innerHTML='<b>'+r.name+'</b> &middot; Advances <span class="ok">'+b.adv+'</span> &middot; Declines <span class="bad">'+b.dec+'</span> &middot; Unchanged '+b.unch+' &middot; '+b.total+' of '+b.listed+' stocks with live data'+(b.total==0?' &mdash; list is empty: put a CSV with a Symbol column in data/indices/'+r.name+'.csv':'');
 $('scN1').textContent=$('scN2').textContent=r.name;
 const H=['Symbol','LTP','Change','% Chg','Volume'],HG=H.concat(['Rules setup']),RG=x=>R(x).concat([scRuleCell(x.symbol)]),R=x=>{const sym=x.symbol.replace(/'/g,'');return[`<a class="stklink" href="?stock=${encodeURIComponent(x.symbol)}" onclick="event.preventDefault();event.stopPropagation();openStock('${sym}')">${x.symbol}</a> <a class="nt" href="?stock=${encodeURIComponent(x.symbol)}" target="stk_${sym}" onclick="event.stopPropagation()" title="Open ${x.symbol} in new tab">&#8599;</a>`,fmt(x.ltp),fmt(x.chg),scPct(x.pct),x.vol.toLocaleString('en-IN')]};
 table($('scG'),HG,r.gainers.map(RG));table($('scL'),HG,r.losers.map(RG));table($('scA'),H,r.rows.map(R));$('scCnt').textContent='('+r.rows.length+')';
 [['scG',r.gainers],['scL',r.losers],['scA',r.rows]].forEach(([id,arr])=>{
  const trs=$(id).querySelectorAll('tr');
  arr.forEach((x,i)=>{if(trs[i+1])trs[i+1].onclick=()=>openStock(x.symbol)});
 });
}catch(e){$('scErr').textContent='Scanner error: '+e}}
let SK_SYM=(new URLSearchParams(location.search).get('stock')||'').toUpperCase()||null,SK_DATA=null;
const STOCK_PAGE=!!SK_SYM;
function setSkTf(v){if($('skTf'))$('skTf').value=v;if($('skTf2'))$('skTf2').value=v;loadStockDetail()}
function openStock(sym){
 SK_SYM=String(sym||'').toUpperCase().trim();if(!SK_SYM)return;
 Object.assign(VIEW_ST.sk,{zwin:0,zoff:0,yScale:1,yShift:0,hov:null});
 $('stkModal').classList.add('open');
 $('skTitle').textContent=SK_SYM;$('skLtp').textContent='loading...';$('skChg').textContent='';$('skErr').textContent='';
 $('skNewTab').href='?stock='+encodeURIComponent(SK_SYM);
 $('skNewTab').target='stk_'+SK_SYM;
 loadStockDetail();
}
function closeStock(){if(SK_FS)toggleSkFS();$('stkModal').classList.remove('open');SK_SYM=null;SK_DATA=null;PEND_DRAW=null}
function drawStockCharts(){
 if(!SK_DATA||!$('stkModal').classList.contains('open'))return;
 const full=SK_DATA.candles||[],sr=sliceView('sk',full,'skCinfo'),ca=sr.view,hs=fsHeights(SK_FS,SK_IND,['vol','macd','rsi','dmi','smi']),hov=VIEW_ST.sk.hov;
 const ex=computeExtraInds(full);
 drawPrice($('skCv'),ca,hs.cv,true,SK_DATA.bb,sr.start,SK_IND,'sk',sr.slots,ex);
 [['w-skVol','skVol','vol',drawVol,hs.vol],['w-skCm','skCm','macd',drawMacd,hs.macd],['w-skRsi','skRsi','rsi',drawRsi,hs.rsi],['w-skDmi','skDmi','dmi',drawDmi,hs.dmi],['w-skSmi','skSmi','smi',drawSmi,hs.smi]].forEach(([wid,cid,k,fn,hh])=>{
  const wr=$(wid),el=$(cid);if(wr)wr.style.display=SK_IND[k]?'':'none';else if(el)el.style.display=SK_IND[k]?'':'none';
  if(el&&SK_IND[k])fn(el,ca,hh,sr.slots,sr.start,hov,ex)});
}
async function loadStockDetail(){
 if(!SK_SYM)return;
 const tf=$('skTf')?$('skTf').value:5;
 if($('skTf2'))$('skTf2').value=tf;
 $('skCtitle').textContent=SK_SYM+' '+tf+'m + Chart';
 try{
  const r=await(await fetch('/api/scan/stock?stock='+encodeURIComponent(SK_SYM)+'&tf='+encodeURIComponent(tf))).json();
  if(!r.ok){$('skErr').textContent=r.error||'Failed to load stock details';return}
  SK_DATA=r;$('skErr').textContent='';
  const q=r.quote||{};
  $('skTitle').textContent=r.symbol;
  $('skLtp').textContent=fmt(q.ltp);
  $('skChg').innerHTML=`<span class="${cls(q.chg)}">${q.chg>0?'+':''}${fmt(q.chg)} (${q.pct>0?'+':''}${fmt(q.pct)}%)</span>`;
  $('skSig').textContent=r.signal||'-';$('skSig').className='sig '+(r.signal||'NEUTRAL');
  $('skAsof').textContent='as of '+r.asof;
  $('skMetrics').innerHTML=[
   ['Open',fmt(q.open)],['High / Low',`${fmt(q.high)} / ${fmt(q.low)}`],['Prev Close',fmt(q.prev_close)],
   ['Volume',q.volume!=null?q.volume.toLocaleString('en-IN'):'-'],['Avg Price',fmt(q.avg_price)],
   ['Circuit (L / U)',`${fmt(q.lcl)} / ${fmt(q.ucl)}`],['Buy / Sell Qty',`${(q.buy_qty||0).toLocaleString('en-IN')} / ${(q.sell_qty||0).toLocaleString('en-IN')}`]
  ].map(([k,v])=>`<div class="card" style="padding:9px"><div class="k">${k}</div><div class="v" style="font-size:16px">${v}</div></div>`).join('');
  const buy=(q.depth&&q.depth.buy)||[],sell=(q.depth&&q.depth.sell)||[],mx=Math.max(buy.length,sell.length);
  const dRows=[];for(let i=0;i<mx;i++){const b=buy[i]||{},s=sell[i]||{};dRows.push([b.orders||'-',b.qty!=null?b.qty.toLocaleString('en-IN'):'-',b.price?`<span class="ok">${fmt(b.price)}</span>`:'-',s.price?`<span class="bad">${fmt(s.price)}</span>`:'-',s.qty!=null?s.qty.toLocaleString('en-IN'):'-',s.orders||'-'])}
  table($('skDepth'),['Orders','Bid Qty','Bid','Ask','Ask Qty','Orders'],dRows);
  const lc=r.last_candle;
  $('skInd').innerHTML=lc?`Last ${r.tf}m bar (${lc.time}): <b class="${lc.st_dir==1?'ok':'bad'}">${lc.st_dir==1?'GREEN':'RED'}</b> ST ${fmt(lc.st_line)} &middot; MACD ${fmt(lc.macd)} / Sig ${fmt(lc.macd_signal)}`:'No intraday candles available.';
  drawStockCharts();
 }catch(e){$('skErr').textContent='Error: '+e}
}
async function loadOrders(){try{const f=$('obf')?$('obf').value:'ALL';const sy=(f=='CUR'&&SYM)?SYM:'ALL';
 const o=await(await fetch('/api/orders?symbol='+encodeURIComponent(sy))).json();
 const ok=o.filter(x=>x.status=='COMPLETE').length;if($('obsum'))$('obsum').textContent=o.length+' orders · '+ok+' complete';
 table($('ob'),['Time','Symbol','Account','Contract','Side','Qty','Filled','Price','Status','Purpose','Mode'],
  o.map(x=>[(x.time||'').slice(11),x.symbol_key,x.acct,x.symbol,'<b class="'+(x.side=='BUY'?'ok':'bad')+'">'+x.side+'</b>',x.qty,x.filled_qty,x.price==null?'-':fmt(x.price),
   '<span class="'+(x.status=='COMPLETE'?'ok':x.status=='PARTIAL'?'mut':'bad')+'" title="'+String(x.error||'').replace(/"/g,'')+'">'+x.status+'</span>',x.purpose,x.mode]))}catch(e){}}
async function loadLog(){try{const l=await(await fetch(q('/api/log'))).json();const p=$('log'),atEnd=p.scrollTop+p.clientHeight>=p.scrollHeight-20;p.textContent=l.join('\n');if(atEnd)p.scrollTop=p.scrollHeight}catch(e){}}

let C=null,OCH=[];
const L5=v=>(v/1e5).toFixed(Math.abs(v)>=1e6?0:1)+'L';
const sgn=v=>(v>0?'+':'')+L5(v);
async function setExp(e){await post(q('/api/chain_expiry'),{expiry:e});loadChain()}
function barChart(c,rows,key,title,spot){const st=setup(c);if(!st)return;const[x,w,h]=st;x.fillStyle=TC.mut;x.font='11px sans-serif';x.fillText(title,6,12);const n=rows.length;if(!n)return;
 const vals=rows.flatMap(r=>[r.ce[key],r.pe[key]]),mx=Math.max(0,...vals),mn=Math.min(0,...vals),rg=(mx-mn)||1,Lm=44,Tm=20,Bm=16,pw=w-Lm-6,ph=h-Tm-Bm,Y=v=>Tm+(mx-v)/rg*ph,gw=pw/n,bw=gw*.4;
 x.strokeStyle=TC.line;x.font='10px sans-serif';for(let i=0;i<=3;i++){const v=mn+rg*i/3,y=Y(v);x.beginPath();x.moveTo(Lm,y);x.lineTo(w-6,y);x.stroke();x.fillStyle=TC.mut;x.fillText(L5(v),2,y+3)}
 x.strokeStyle=TC.mut;x.beginPath();x.moveTo(Lm,Y(0));x.lineTo(w-6,Y(0));x.stroke();
 rows.forEach((r,i)=>{const cx=Lm+i*gw+gw/2;[[r.ce[key],TC.r,-bw],[r.pe[key],TC.g,0]].forEach(([v,col,off])=>{x.fillStyle=col;const y0=Y(0),y1=Y(v);x.fillRect(cx+off,Math.min(y0,y1),bw,Math.max(1,Math.abs(y1-y0)))});
  if(i%Math.ceil(n/8)==0){x.fillStyle=TC.mut;x.fillText(r.strike,cx-12,h-3)}});
 const k=rows.findIndex(r=>r.strike>spot);if(k>0){const pos=(k-1)+(spot-rows[k-1].strike)/(rows[k].strike-rows[k-1].strike),xs=Lm+pos*gw+gw/2;x.strokeStyle=TC.y;x.setLineDash([4,3]);x.beginPath();x.moveTo(xs,Tm);x.lineTo(xs,h-Bm);x.stroke();x.setLineDash([]);x.fillStyle=TC.y;x.fillText('spot '+fmt(spot,0),Math.min(xs+3,w-70),Tm+9)}
 x.fillStyle=TC.r;x.fillText('CE',w-48,12);x.fillStyle=TC.g;x.fillText('PE',w-26,12)}
function ivChart(c,rows){const st=setup(c);if(!st)return;const[x,w,h]=st;x.fillStyle=TC.mut;x.font='11px sans-serif';x.fillText('IV smile (%)',6,12);
 const pts=k=>rows.map((r,i)=>[i,r[k].iv]).filter(p=>p[1]>0);const a=pts('ce'),b=pts('pe');const all=a.concat(b);if(!all.length)return;
 const lo=Math.min(...all.map(p=>p[1])),hi=Math.max(...all.map(p=>p[1])),rg=(hi-lo)||1,n=rows.length,Lm=36,Tm=20,Bm=16,X=i=>Lm+i*(w-Lm-8)/Math.max(1,n-1),Y=v=>Tm+(hi-v)/rg*(h-Tm-Bm);
 x.strokeStyle=TC.line;x.font='10px sans-serif';for(let i=0;i<=3;i++){const v=lo+rg*i/3,y=Y(v);x.beginPath();x.moveTo(Lm,y);x.lineTo(w-8,y);x.stroke();x.fillStyle=TC.mut;x.fillText(v.toFixed(1),2,y+3)}
 [[a,TC.r],[b,TC.g]].forEach(([p,col])=>{x.strokeStyle=col;x.lineWidth=2;x.beginPath();p.forEach((q,i)=>i?x.lineTo(X(q[0]),Y(q[1])):x.moveTo(X(q[0]),Y(q[1])));x.stroke();x.lineWidth=1});
 rows.forEach((r,i)=>{if(i%Math.ceil(n/8)==0){x.fillStyle=TC.mut;x.fillText(r.strike,X(i)-12,h-3)}});
 const ai=rows.findIndex(r=>r.strike==C.data.atm);if(ai>=0){x.strokeStyle=TC.b;x.setLineDash([3,3]);x.beginPath();x.moveTo(X(ai),Tm);x.lineTo(X(ai),h-Bm);x.stroke();x.setLineDash([])}}
function trendChart(c,hist){const st=setup(c);if(!st)return;const[x,w,h]=st;x.fillStyle=TC.mut;x.font='11px sans-serif';x.fillText('PCR (OI) trend this session',6,12);if(hist.length<2){x.fillText('collecting data...',10,40);return}
 const v=hist.map(a=>a.pcr),lo=Math.min(...v),hi=Math.max(...v),rg=(hi-lo)||.01,Lm=36,Tm=20,Bm=16,X=i=>Lm+i*(w-Lm-8)/(v.length-1),Y=q=>Tm+(hi-q)/rg*(h-Tm-Bm);
 x.strokeStyle=TC.line;for(let i=0;i<=3;i++){const q=lo+rg*i/3,y=Y(q);x.beginPath();x.moveTo(Lm,y);x.lineTo(w-8,y);x.stroke();x.fillStyle=TC.mut;x.font='10px sans-serif';x.fillText(q.toFixed(2),2,y+3)}
 x.strokeStyle=TC.b;x.lineWidth=2;x.beginPath();v.forEach((q,i)=>i?x.lineTo(X(i),Y(q)):x.moveTo(X(i),Y(q)));x.stroke();x.lineWidth=1;
 x.fillStyle=TC.mut;x.fillText(hist[0].t,Lm,h-3);x.fillText(hist[hist.length-1].t,w-58,h-3)}
function oiCross(hist){const ev=[];let prev=0;for(let i=0;i<hist.length;i++){const d=hist[i].pe_doi-hist[i].ce_doi,sg=d>0?1:d<0?-1:0;if(sg==0)continue;
  if(prev!=0&&sg!=prev){const d0=hist[i-1].pe_doi-hist[i-1].ce_doi,f=(d0==d)?1:d0/(d0-d);ev.push({i:i-1+Math.max(0,Math.min(1,f)),t:hist[i].t,up:sg>0,v:hist[i].pe_doi})}prev=sg}return ev}
function oiCrossChart(c,hist){const st=setup(c);if(!st)return;const[x,w,h]=st;x.fillStyle=TC.mut;x.font='11px sans-serif';x.fillText('Change in OI crossover (CE ΔOI vs PE ΔOI, this session)',6,12);
 const el=$('oiX');if(hist.length<2){x.fillText('collecting data...',10,40);el.textContent='';return}
 const ce=hist.map(a=>a.ce_doi),pe=hist.map(a=>a.pe_doi),all=ce.concat(pe,[0]),hi=Math.max(...all),lo=Math.min(...all),rg=(hi-lo)||1,Lm=48,Tm=22,Bm=16,n=hist.length,
  X=i=>Lm+i*(w-Lm-10)/(n-1),Y=v=>Tm+(hi-v)/rg*(h-Tm-Bm);
 x.strokeStyle=TC.line;x.font='10px sans-serif';for(let i=0;i<=4;i++){const v=lo+rg*i/4,y=Y(v);x.beginPath();x.moveTo(Lm,y);x.lineTo(w-10,y);x.stroke();x.fillStyle=TC.mut;x.fillText(L5(v),2,y+3)}
 x.strokeStyle=TC.mut;x.beginPath();x.moveTo(Lm,Y(0));x.lineTo(w-10,Y(0));x.stroke();
 [[ce,TC.r],[pe,TC.g]].forEach(([a,col])=>{x.strokeStyle=col;x.lineWidth=2;x.beginPath();a.forEach((v,i)=>i?x.lineTo(X(i),Y(v)):x.moveTo(X(i),Y(v)));x.stroke();x.lineWidth=1});
 const ev=oiCross(hist);ev.forEach(e=>{const px=X(e.i),py=Y(e.v);x.strokeStyle=TC.y;x.setLineDash([3,3]);x.beginPath();x.moveTo(px,Tm);x.lineTo(px,h-Bm);x.stroke();x.setLineDash([]);
  x.fillStyle=e.up?TC.g:TC.r;x.beginPath();x.arc(px,py,5,0,7);x.fill();x.strokeStyle=TC.bg2;x.stroke();x.fillStyle=TC.y;x.fillText((e.up?'▲ ':'▼ ')+e.t,Math.min(px+4,w-62),Tm+9)});
 x.fillStyle=TC.r;x.fillText('CE ΔOI',w-110,12);x.fillStyle=TC.g;x.fillText('PE ΔOI',w-58,12);
 x.fillStyle=TC.mut;x.fillText(hist[0].t,Lm,h-3);x.fillText(hist[n-1].t,w-58,h-3);
 const last=hist[n-1],df=last.pe_doi-last.ce_doi,lc=ev[ev.length-1];
 el.innerHTML=`Now: PE ΔOI <b class="ok">${sgn(last.pe_doi)}</b> vs CE ΔOI <b class="bad">${sgn(last.ce_doi)}</b> &middot; gap <b class="${cls(df)}">${sgn(df)}</b> &mdash; `+
  (df>0?'<span class="ok">PE writing dominant (bullish lean)</span>':df<0?'<span class="bad">CE writing dominant (bearish lean)</span>':'balanced')+
  ` &middot; crossovers: <b>${ev.length}</b>`+(lc?` &middot; last at <b>${lc.t}</b> (${lc.up?'<span class="ok">PE crossed above CE</span>':'<span class="bad">CE crossed above PE</span>'})`:'')}
let C6_HOV=null;
function coiLogChart(c,rows){const st=setup(c);if(!st)return;const[x,w,h]=st,el=$('oiCoiSum');
 x.fillStyle=TC.mut;x.font='11px sans-serif';x.fillText('Call COI, Put COI & COI Diff (3-min OI log)',6,12);
 if(!rows||!rows.length){x.fillText('Waiting for first 3-minute OI log row...',10,40);if(el)el.textContent='';return}
 const n=rows.length,Lm=52,Rm=12,pw=Math.max(40,w-Lm-Rm),xp=Math.min(18,pw/Math.max(2,n*2)),
  X=i=>n===1?Lm+pw/2:Lm+xp+i*(pw-2*xp)/(n-1);
 const Tm=22,topH=Math.round((h-58)*0.56),topBot=Tm+topH,botTop=topBot+20,Bm=16,botH=Math.max(40,h-botTop-Bm);
 const ce=rows.map(r=>r.ce_coi),pe=rows.map(r=>r.pe_coi),all1=ce.concat(pe),hi0=Math.max(...all1),lo0=Math.min(...all1),
  pad1=(hi0-lo0)*0.08||Math.abs(hi0)*0.1||1,H1=hi0+pad1,L1=lo0-pad1,rg1=(H1-L1)||1,Y1=v=>Tm+(H1-v)/rg1*topH;
 x.strokeStyle=TC.line;x.font='10px sans-serif';
 for(let i=0;i<=3;i++){const v=L1+rg1*i/3,y=Y1(v);x.beginPath();x.moveTo(Lm,y);x.lineTo(w-Rm,y);x.stroke();x.fillStyle=TC.mut;x.fillText(L5(v),2,y+3)}
 if(L1<=0&&H1>=0){x.strokeStyle=TC.mut;x.setLineDash([2,2]);x.beginPath();x.moveTo(Lm,Y1(0));x.lineTo(w-Rm,Y1(0));x.stroke();x.setLineDash([])}
 [[ce,TC.r],[pe,TC.g]].forEach(([a,col])=>{x.strokeStyle=col;x.fillStyle=col;x.lineWidth=2;
  if(n===1){x.beginPath();x.arc(X(0),Y1(a[0]),3.5,0,7);x.fill()}
  else{x.beginPath();a.forEach((v,i)=>i?x.lineTo(X(i),Y1(v)):x.moveTo(X(i),Y1(v)));x.stroke()}
  x.lineWidth=1});
 x.fillStyle=TC.mut;x.font='10px sans-serif';x.fillText('COI Diff (3-min Δ)',Lm,topBot+14);
 const df=rows.map(r=>r.coi_diff),valid=df.filter(v=>v!=null);
 if(!valid.length){x.fillStyle=TC.mut;x.fillText('COI Diff starts from 2nd 3-minute row',Lm,botTop+botH/2)}
 else{const hi2=Math.max(0,...valid),lo2=Math.min(0,...valid),rg2=(hi2-lo2)||1,Y2=v=>botTop+(hi2-v)/rg2*botH,bw=Math.max(3,Math.min(20,(pw/Math.max(1,n))*0.65));
  x.strokeStyle=TC.line;for(let i=0;i<=2;i++){const v=lo2+rg2*i/2,y=Y2(v);x.beginPath();x.moveTo(Lm,y);x.lineTo(w-Rm,y);x.stroke();x.fillStyle=TC.mut;x.fillText(L5(v),2,y+3)}
  x.strokeStyle=TC.mut;x.beginPath();x.moveTo(Lm,Y2(0));x.lineTo(w-Rm,Y2(0));x.stroke();
  df.forEach((v,i)=>{if(v==null)return;const y0=Y2(0),y1=Y2(v);x.fillStyle=v>=0?TC.g+'cc':TC.r+'cc';x.fillRect(X(i)-bw/2,Math.min(y0,y1),bw,Math.max(1.5,Math.abs(y1-y0)))})}
 const step=Math.max(1,Math.ceil(n/8));x.fillStyle=TC.mut;
 rows.forEach((r,i)=>{if(i===0||i===n-1||i%step===0)x.fillText(r.time,Math.min(Math.max(Lm,X(i)-14),w-Rm-30),h-3)});
 x.fillStyle=TC.r;x.fillText('■ Call COI',w-210,12);x.fillStyle=TC.g;x.fillText('■ Put COI',w-142,12);x.fillStyle=TC.g;x.fillText('+',w-78,12);x.fillStyle=TC.r;x.fillText('-',w-70,12);x.fillStyle=TC.mut;x.fillText('COI Diff',w-62,12);
 const idx=(C6_HOV!=null&&C6_HOV>=0&&C6_HOV<n)?C6_HOV:n-1,r=rows[idx];
 if(C6_HOV!=null&&C6_HOV>=0&&C6_HOV<n){const px=X(idx);x.strokeStyle=TC.y;x.setLineDash([3,3]);x.beginPath();x.moveTo(px,Tm);x.lineTo(px,botTop+botH);x.stroke();x.setLineDash([]);
  [[r.ce_coi,TC.r],[r.pe_coi,TC.g]].forEach(([v,col])=>{x.fillStyle=col;x.beginPath();x.arc(px,Y1(v),4,0,7);x.fill()})}
 if(el){const n0=v=>Number(v).toLocaleString('en-IN',{maximumFractionDigits:0}),lbl=C6_HOV!=null&&C6_HOV>=0&&C6_HOV<n?'At':'Latest';
  el.innerHTML=`${lbl} <b>${r.time}</b> &middot; Call COI: <b class="bad">${n0(r.ce_coi)}</b> (${L5(r.ce_coi)}) &middot; Put COI: <b class="ok">${n0(r.pe_coi)}</b> (${L5(r.pe_coi)}) &middot; COI Diff: <b class="${cls(r.coi_diff)}">${r.coi_diff==null?'-':n0(r.coi_diff)+' ('+sgn(r.coi_diff)+')'}</b>`}}
function oiLogTable(p){const rows=(p.oi_log||[]).slice().reverse(),w=p.oi_win;
 $('oiWin').textContent=w?`ATM ±10 strikes (${w.lo}–${w.hi}, ${w.n} strikes) · recorded every ${w.minutes} min · newest first`:'waiting for data';
 const H=[['Time','#e3b341'],['Call Open Interest',TC.r],['Put Open Interest',TC.g],['Call Change in OI',TC.r],['Put Change in OI',TC.g],['Diff. Open Interest (CE OI-PE OI)',TC.y],['Diff. Change in OI (CE COI-PE COI)',TC.tx],['COI Diff',TC.tx],['PCR',TC.y],['PCR COI',TC.y],['Spot',TC.y],['Scenario',TC.tx],['Remark',TC.tx]];
 const n0=v=>Number(v).toLocaleString('en-IN',{maximumFractionDigits:0}),inv=x=>x>0?'bad':x<0?'ok':'';
 $('oiLog').innerHTML='<tr>'+H.map(h=>`<th style="background:${h[1]}">${h[0]}</th>`).join('')+'</tr>'+(rows.length?rows.map(r=>`<tr><td>${r.time}</td><td>${n0(r.ce_oi)}</td><td>${n0(r.pe_oi)}</td><td>${n0(r.ce_coi)}</td><td>${n0(r.pe_coi)}</td><td class="${inv(r.diff_oi)}">${n0(r.diff_oi)}</td><td class="${inv(r.diff_coi)}">${n0(r.diff_coi)}</td><td class="${cls(r.coi_diff)}">${r.coi_diff==null?'':n0(r.coi_diff)}</td><td>${Number(r.pcr).toFixed(2)}</td><td>${Number(r.pcr_coi).toFixed(2)}</td><td>${fmt(r.spot)}</td><td style="text-align:center"><b>${r.scenario==null?'':r.scenario}</b></td><td style="text-align:left;font-weight:600" class="${/CE/.test(r.remark)&&!/PE/.test(r.remark)?'ok':/PE/.test(r.remark)&&!/CE/.test(r.remark)?'bad':'mut'}">${r.remark||''}</td></tr>`).join(''):'<tr><td colspan="13" class="mut" style="text-align:left">First row appears at the next 3-minute mark during market hours</td></tr>')}
const COAT=[['S','S','CE + PE'],['S','U','PE'],['S','D','CE'],['U','S','PE'],['D','S','CE'],['U','U','PE'],['D','D','CE'],['U','D','–'],['D','U','–']];
const SYMLBL={S:'Strong',U:'▲ WTT',D:'▼ WTB'};let COA_M='oi';
function setCM(m){COA_M=m;C&&coaPanel(C)}
function coaSide(name,o,lvl,lvlName,mt){if(!o)return`<div><div class="k">${name}</div><div class="mut">not found</div></div>`;
 const w=o.state=='STRONG'?'<span class="tag">Strong</span>':`<span class="tag" style="background:#d2992233;color:var(--y)">${o.state=='UP'?'Weak towards top (WTT)':'Weak towards bottom (WTB)'}</span>`;
 const sec=o.second?`<div class="mut" style="font-size:11px">2nd highest ${o.second.strike} = ${o.second.pct}%${o.second.pct>=100?' &mdash; overtaken, level is shifting':''}</div>`:'';
 return`<div><div class="k">${name}</div><div class="v" style="font-size:22px">${o.strike}</div><div>${w}</div>${sec}<div class="mut" style="font-size:11px">${mt} ${n0(o.value)} &middot; LTP ${fmt(o.ltp)}</div><div style="margin-top:4px"><span class="k">${lvlName}</span> <b style="font-size:15px">${fmt(lvl,1)}</b></div></div>`}
function coaPanel(p){const el=$('coa'),c=p.coa&&p.coa[COA_M],mt=COA_M=='oi'?'OI':'Volume',
 btn=(k,n)=>`<button class="${COA_M==k?'on':''}" style="padding:2px 9px;font-size:11px" onclick="setCM('${k}')">${n}</button>`,
 hd=`<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px"><h4 style="margin:0">Chart of Accuracy (COA 1.0) &middot; support / resistance by highest ${mt}</h4><span style="flex:1"></span>${btn('oi','By OI')}${btn('vol','By Volume')}</div>`;
 if(!c){el.innerHTML=hd+'<span class="mut">Waiting for option chain...</span>';return}
 if(!c.scenario){el.innerHTML=hd+'<span class="mut">Support or resistance could not be found (no '+mt+' on one side).</span>';return}
 const go=c.trade!='NONE',sg=S&&S.signal;let al='';
 if(sg&&sg!='NEUTRAL'){if(c.trade=='CE'||c.trade=='PE'){const ok=(sg=='BULL'&&c.trade=='CE')||(sg=='BEAR'&&c.trade=='PE');al=`<span class="tag ${ok?'ok':'bad'}">Algo signal ${sg}: ${ok?'ALIGNED':'CONFLICT'} with COA</span>`}else al='<span class="tag mut">COA neutral / no-trade</span>'}
 const col=i=>i==c.scenario-1?' class="act"':'',nr=c.near=='EOS'?'<span class="tag ok">Spot near EOS</span>':c.near=='EOR'?'<span class="tag bad">Spot near EOR</span>':'<span class="tag mut">Spot between EOS and EOR</span>';
 el.innerHTML=hd+`<div class="coa">
  <div><div class="k">Running now</div><div class="coaN">Scenario ${c.scenario}</div><div style="margin-top:6px"><span class="chip ${go?'go':'no'}">${c.trade=='NONE'?'NO TRADE':c.trade=='BOTH'?'CE at EOS · PE at EOR':'BUY '+c.trade+' only'}</span></div>
   <div style="margin-top:6px;max-width:250px">${c.note}</div><div style="margin-top:6px">${al}</div></div>
  <div style="display:flex;gap:22px;flex-wrap:wrap">${coaSide('Support (PE side)',c.support,c.eos,'EOS',mt)}${coaSide('Resistance (CE side)',c.resistance,c.eor,'EOR',mt)}</div>
  <div><div class="k">Spot ${fmt(c.spot,1)}</div><div>${fmt(Math.abs(c.dist_eos),0)} pts ${c.dist_eos>=0?'above':'below'} EOS</div><div>${fmt(Math.abs(c.dist_eor),0)} pts ${c.dist_eor>=0?'below':'above'} EOR</div><div style="margin-top:6px">${nr}</div></div>
  <div class="scroll"><table class="coat"><tr><th></th>${COAT.map((_,i)=>`<th${col(i)}>${i+1}</th>`).join('')}</tr>
   <tr><td>Support</td>${COAT.map((r,i)=>`<td${col(i)}>${SYMLBL[r[0]]}</td>`).join('')}</tr><tr><td>Resistance</td>${COAT.map((r,i)=>`<td${col(i)}>${SYMLBL[r[1]]}</td>`).join('')}</tr>
   <tr><td>Buy</td>${COAT.map((r,i)=>`<td${col(i)}>${r[2]}</td>`).join('')}</tr></table></div></div>
  <div class="mut" style="font-size:11px;margin-top:8px">Support = highest PE ${mt} below spot, resistance = highest CE ${mt} above spot. Strong if the 2nd-highest strike in that column is &lt; ${c.pct}% of the highest; &ge; ${c.pct}% = weak (WTT if the 2nd strike is higher, WTB if lower). EOS = support &minus; PE LTP, EOR = resistance + CE LTP (approx. writer breakeven; the original calculator uses Greeks). Informational only: COA is an option-<b>buying</b> framework, this algo <b>sells</b> options and places no orders from it. Not investment advice.</div>`}
let PV='doi';const n0=v=>Number(v).toLocaleString('en-IN',{maximumFractionDigits:0});
function setPV(v){PV=v;C&&stancePanel(C)}
function arcP(a,b,r,cx,cy){const P=t=>{const f=Math.PI*(1-t/100);return[cx+r*Math.cos(f),cy-r*Math.sin(f)]};const[x0,y0]=P(a),[x1,y1]=P(b);return`M${x0.toFixed(1)} ${y0.toFixed(1)}A${r} ${r} 0 0 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`}
function gauge(bull){const cx=100,cy=100,r=78,f=Math.PI*(1-bull/100),nx=cx+r*.8*Math.cos(f),ny=cy-r*.8*Math.sin(f),a=(x,y,c)=>`<path d="${arcP(x,y,r,cx,cy)}" stroke="${c}" stroke-width="16" fill="none"/>`;
 return`<svg viewBox="0 0 200 112" style="width:100%;max-width:250px">${a(0,45,TC.r)}${a(45,55,'#6e7681')}${a(55,100,TC.g)}<line x1="${cx}" y1="${cy}" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" stroke="var(--tx)" stroke-width="3" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="6" fill="var(--tx)"/></svg>`}
function sigBar(s){const v=s.score,c=v==null?'#6e7681':v>55?TC.g:v<45?TC.r:'#6e7681';
 return`<div style="flex:1;text-align:center;min-width:62px"><div style="font-weight:700;font-size:13px">${v==null?'&ndash;':v}</div><div style="height:84px;display:flex;align-items:flex-end;justify-content:center;border-bottom:1px solid var(--line)"><div style="width:64%;height:${v==null?3:Math.max(3,v)}%;background:${c};border-radius:3px 3px 0 0"></div></div><div style="font-size:11px;margin-top:4px">${s.label}</div><div class="mut" style="font-size:10px">${s.note}</div></div>`}
function totBar(lbl,v,mx,col,chg){return`<div style="display:grid;grid-template-columns:92px 1fr 96px;gap:8px;align-items:center;margin:3px 0"><span class="mut">${lbl}</span><div style="background:var(--el);border-radius:4px;height:9px"><div style="width:${Math.abs(v)/(mx||1)*100}%;height:100%;background:${col};border-radius:4px;opacity:${v<0?.5:1}"></div></div><span style="text-align:right">${chg&&v>0?'+':''}${n0(v)}</span></div>`}
function stancePanel(p){const el=$('stance'),z=p.stance,d=p.data;if(!z||!d){el.innerHTML='';return}
 const dir=z.direction,lab=dir=='BULL'?'Bullish':dir=='BEAR'?'Bearish':'Neutral',pct=dir=='BEAR'?z.bear_pct:z.bull_pct,col=dir=='BULL'?'var(--g)':dir=='BEAR'?'var(--r)':'var(--mut)',t=z.totals;
 const ag=dir=='NEUTRAL'?'mixed signals':`${z.agree} of ${z.n} signals agree &middot; ${z.against} against`,w=(o,c)=>o?`<div class="v" style="font-size:20px;color:${c}">${o.strike}</div><div class="mut" style="font-size:11px">${o.strength}% strength</div>`:'<div class="mut">-</div>';
 const mxp=Math.max(...d.rows.flatMap(r=>[Math.abs(r.ce[PV]),Math.abs(r.pe[PV])]))||1,sum=sd=>d.rows.reduce((a,r)=>a+r[sd][PV],0);
 const sS=z.support&&z.support.strike,rS=z.resistance&&z.resistance.strike,mpS=z.max_pain;let done=false,rows='';
 const bar=(v,c,left)=>{const b=`<i style="width:calc((100% - 78px)*${Math.abs(v)/mxp});background:${c};opacity:${v<0?.45:1}"></i>`,tx=`<span class="pv">${PV=='doi'&&v>0?'+':''}${n0(v)}</span>`;return`<div class="pb" style="justify-content:flex-${left?'end':'start'}">${left?tx+b:b+tx}</div>`};
 const spl=`<div class="pf"><div class="spl"><span>Spot ${fmt(d.spot,2)}</span></div></div>`;
 d.rows.forEach(r=>{if(!done&&r.strike>d.spot){rows+=spl;done=true}
  const mk=(on,t,c)=>on?`<span class="mk" style="background:${c}">${t}</span>`:'';
  rows+=`<div class="pf ${r.strike==d.atm?'atm':''}">${bar(r.ce[PV],TC.r,true)}<div class="stk">${mk(r.strike==sS,'S',TC.g)}${mk(r.strike==mpS,'MP',TC.y)}${r.strike}${mk(r.strike==rS,'R',TC.r)}</div>${bar(r.pe[PV],TC.g,false)}</div>`});
 if(!done)rows+=spl;
 const btn=(k,n)=>`<button class="${PV==k?'on':''}" style="padding:3px 10px;font-size:12px" onclick="setPV('${k}')">${n}</button>`;
 const pair=(a,b)=>Math.max(Math.abs(a),Math.abs(b));
 el.innerHTML=`<div class="stg"><div class="box"><h4>Market stance &middot; whole chain</h4>
  <div style="display:flex;gap:14px;align-items:center;flex-wrap:wrap"><div style="flex:0 0 auto;text-align:center">${gauge(z.bull_pct)}</div>
   <div><div class="v" style="color:${col};font-size:28px">${pct}% ${lab}</div><div class="mut">${ag}</div></div></div>
  <div class="k" style="margin-top:8px">Sentiment (option sellers)</div><div class="sbar"><i style="width:${z.bear_pct}%;background:var(--r)"></i><i style="width:${z.bull_pct}%;background:var(--g)"></i></div>
  <div style="display:flex;justify-content:space-between"><span class="bad"><b>${z.bear_pct}%</b> Bearish</span><span class="ok">Bullish <b>${z.bull_pct}%</b></span></div>
  <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-top:12px"><div><div class="k">Key support (max PE OI)</div>${w(z.support,'var(--g)')}</div><div><div class="k">Key resistance (max CE OI)</div>${w(z.resistance,'var(--r)')}</div>
   <div><div class="k">Spot</div><div class="v" style="font-size:20px">${fmt(z.spot,2)}</div></div><div><div class="k">Max pain</div><div class="v" style="font-size:20px">${z.max_pain}</div></div></div></div>
 <div class="box"><h4>Signals &middot; above 55 bullish &middot; below 45 bearish</h4><div style="display:flex;gap:4px;flex-wrap:wrap">${z.signals.map(sigBar).join('')}</div>
  <div style="margin-top:12px">${totBar('Call OI',t.ce_oi,pair(t.ce_oi,t.pe_oi),TC.r)}${totBar('Put OI',t.pe_oi,pair(t.ce_oi,t.pe_oi),TC.g)}
   ${totBar('Call OI chng',t.ce_doi,pair(t.ce_doi,t.pe_doi),TC.r,1)}${totBar('Put OI chng',t.pe_doi,pair(t.ce_doi,t.pe_doi),TC.g,1)}
   ${totBar('Call Vol',t.ce_vol,pair(t.ce_vol,t.pe_vol),TC.r)}${totBar('Put Vol',t.pe_vol,pair(t.ce_vol,t.pe_vol),TC.g)}</div></div></div>
 <div class="box" style="margin-bottom:12px"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:8px"><h4 style="margin:0">Strike profile &middot; ATM &plusmn;10</h4><span style="flex:1"></span>${btn('oi','OI')}${btn('doi','OI Chng')}${btn('vol','Volume')}</div>
  <div class="pf" style="font-size:11px;color:var(--mut);font-weight:700"><div style="text-align:right;padding-right:84px" class="bad">CALL ${n0(sum('ce'))}</div><div style="text-align:center">STRIKE</div><div style="padding-left:84px" class="ok">PUT ${n0(sum('pe'))}</div></div>${rows}
  <div class="mut" style="font-size:11px;margin-top:8px"><span class="mk" style="background:#3fb950">S</span> support (max PE OI) <span class="mk" style="background:#f85149">R</span> resistance (max CE OI) <span class="mk" style="background:#d29922">MP</span> max pain. Each signal is scored 0-100 from exchange data and averaged; informational only, not investment advice.</div></div>`}
const BU={LONG_BUILDUP:'Long buildup',SHORT_BUILDUP:'Short buildup',SHORT_COVERING:'Short covering',LONG_UNWINDING:'Long unwinding',NEUTRAL:'Neutral'};
function kcard(k,v,sub){return `<div class="card" style="padding:9px"><div class="k">${k}</div><div class="v" style="font-size:18px">${v}</div><div class="mut" style="font-size:11px">${sub||''}</div></div>`}
function wallList(a,doiList){return a.map(r=>`<li><b>${r.strike}</b> &middot; OI ${L5(r.oi)} <span class="${cls(r.doi)}">(${sgn(r.doi)})</span></li>`).join('')||'<li class="mut">-</li>'}
async function loadChain(){let p;try{p=await(await fetch(q('/api/chain'))).json()}catch(e){return}
 if(p.error)return;
 const sel=$('ocExp');if(sel.options.length!=p.expiries.length||sel.value!=p.expiry){sel.innerHTML=p.expiries.map(e=>`<option ${e==p.expiry?'selected':''}>${e}</option>`).join('')}
 $('ocUpd').textContent=p.updated?'updated '+p.updated:'';$('ocErr').textContent=p.error?('Option chain error: '+p.error):'';
 coaPanel(p);
 if(!p.enabled){$('ocK').innerHTML='<div class="mut">Option chain disabled in config.json</div>';return}
 if(!p.data){if(!p.error)$('ocK').innerHTML='<div class="mut">Loading option chain...</div>';return}
 C=p;stancePanel(p);const d=p.data,t=d.totals,h=p.history,h0=h[0]||{};
 $('ocBias').textContent=d.bias+' ('+(d.score>0?'+':'')+d.score+')';$('ocBias').className='sig '+(d.bias=='BULLISH'?'BULL':d.bias=='BEARISH'?'BEAR':'NEUTRAL');
 const al=$('ocAlign');const sg=S&&S.signal;if(sg&&sg!='NEUTRAL'){const ok=(sg=='BULL'&&d.bias=='BULLISH')||(sg=='BEAR'&&d.bias=='BEARISH');const cf=(sg=='BULL'&&d.bias=='BEARISH')||(sg=='BEAR'&&d.bias=='BULLISH');al.textContent=ok?'Algo signal: ALIGNED':cf?'Algo signal: CONFLICT':'Algo signal: neutral chain';al.className='tag '+(ok?'ok':cf?'bad':'mut')}else{al.textContent='';}
 const dp=d.pcr-(h0.pcr||d.pcr),di=d.atm_iv-(h0.iv||d.atm_iv),mp=d.max_pain-d.spot;
 $('ocK').innerHTML=kcard('Expiry',d.expiry,(d.dte!=null?d.dte+' day(s) left':''))+kcard('Spot / ATM',fmt(d.spot,1),'ATM '+d.atm)+
  kcard('PCR (OI)',d.pcr.toFixed(2),`<span class="${cls(dp)}">${dp>=0?'+':''}${dp.toFixed(2)}</span> since start`)+kcard('PCR (Volume)',d.pcr_vol.toFixed(2),'')+
  kcard('Max pain',d.max_pain,`${mp>=0?'+':''}${fmt(mp,0)} pts from spot`)+kcard('ATM IV',d.atm_iv.toFixed(2)+'%',`<span class="${cls(di)}">${di>=0?'+':''}${di.toFixed(2)}</span> since start`)+
  kcard('ATM straddle',fmt(d.straddle),`range ${fmt(d.range_straddle[0],0)} - ${fmt(d.range_straddle[1],0)}`)+kcard('Exp. move (IV, 1SD)',d.exp_move_iv==null?'-':'&plusmn;'+fmt(d.exp_move_iv,0),'from ATM IV &amp; days left')+
  kcard('IV skew (put-call, 2 strikes OTM)',d.iv_skew==null?'-':(d.iv_skew>0?'+':'')+d.iv_skew.toFixed(2),d.iv_skew>1?'puts richer (fear)':d.iv_skew<-1?'calls richer':'balanced')+
  kcard('Total OI CE / PE',L5(t.ce_oi)+' / '+L5(t.pe_oi),`&Delta; <span class="${cls(t.ce_doi)}">${sgn(t.ce_doi)}</span> / <span class="${cls(t.pe_doi)}">${sgn(t.pe_doi)}</span>`);
 const g=d.atm_greeks,gr=k=>`&Delta; ${g[k].delta.toFixed(2)} &middot; &Theta; ${g[k].theta.toFixed(1)} &middot; &Gamma; ${g[k].gamma.toFixed(4)} &middot; V ${g[k].vega.toFixed(1)}`;
 let ctx='';(S&&S.accounts||[]).forEach(a=>{const ps=a.position;if(!ps)return;const r=d.rows.find(r=>r.strike==ps.strike);if(!r)return;const sd=ps.option_type=='PE'?r.pe:r.ce;
  ctx+=`<li><b>${a.name}</b>: short ${ps.option_type} ${ps.strike} &middot; OI ${L5(sd.oi)} <span class="${cls(sd.doi)}">(${sgn(sd.doi)})</span> &middot; IV ${sd.iv.toFixed(1)}%${sd.doi<0?' <span class="bad">&#9888; OI unwinding at your strike</span>':''}</li>`});
 $('ocBoxes').innerHTML=`<div class="box"><h4>Bias drivers</h4><ul>${d.reasons.map(r=>'<li>'+r+'</li>').join('')}</ul></div>
 <div class="box"><h4>Resistance (top CE OI above ATM)</h4><ul>${wallList(d.resistance)}</ul><h4 style="margin-top:8px">Fresh CE writing</h4><ul>${wallList(d.res_added)}</ul></div>
 <div class="box"><h4>Support (top PE OI below ATM)</h4><ul>${wallList(d.support)}</ul><h4 style="margin-top:8px">Fresh PE writing</h4><ul>${wallList(d.sup_added)}</ul></div>
 <div class="box"><h4>Near-ATM buildup (ATM &plusmn;3)</h4><ul><li>CE: <b>${BU[d.buildup.ce.reading]}</b> <span class="mut">(&Delta;OI ${sgn(d.buildup.ce.doi)})</span></li><li>PE: <b>${BU[d.buildup.pe.reading]}</b> <span class="mut">(&Delta;OI ${sgn(d.buildup.pe.doi)})</span></li></ul>
  <h4 style="margin-top:8px">ATM Greeks</h4><div>CE ${gr('ce')}</div><div>PE ${gr('pe')}</div></div>
 <div class="box"><h4>Your positions vs chain</h4><ul>${ctx||'<li class="mut">No open position</li>'}</ul></div>`;
 drawOiCharts();oiLogTable(p);drawCharts();
 const mine=new Set((S&&S.accounts||[]).filter(a=>a.position).map(a=>a.position.strike)),mxoi=Math.max(...d.rows.flatMap(r=>[r.ce.oi,r.pe.oi]))||1;
 const bar=(v,col,side)=>`background-image:linear-gradient(to ${side},${col} ${Math.round(v/mxoi*100)}%,transparent 0)`;
 const M={};['ce','pe'].forEach(sd=>['oi','doi','vol'].forEach(k=>M[sd+k]=Math.max(...d.rows.map(r=>r[sd][k]))));const hl=(sd,k,r)=>r[sd][k]>0&&r[sd][k]==M[sd+k]?' hl':'';
 const th=['CE OI','CE &Delta;OI','CE Vol','CE IV','CE LTP','STRIKE','PE LTP','PE IV','PE Vol','PE &Delta;OI','PE OI'];
 $('ocT').innerHTML='<tr>'+th.map(x=>'<th style="text-align:center">'+x+'</th>').join('')+'</tr>'+d.rows.map(r=>{const itmC=r.strike<d.spot,itmP=r.strike>d.spot;
  return `<tr class="${r.strike==d.atm?'atm':''} ${mine.has(r.strike)?'mine':''}"><td class="oib ${itmC?'itm':''}${hl('ce','oi',r)}" style="${bar(r.ce.oi,'#f8514955','left')}">${L5(r.ce.oi)}</td><td class="${cls(r.ce.doi)}${hl('ce','doi',r)}">${sgn(r.ce.doi)}</td><td class="${hl('ce','vol',r)}">${L5(r.ce.vol)}</td><td>${r.ce.iv.toFixed(1)}</td><td class="${cls(r.ce.chg)}">${fmt(r.ce.ltp)}</td>
  <td class="strike k0">${r.strike}</td><td class="${cls(r.pe.chg)}">${fmt(r.pe.ltp)}</td><td>${r.pe.iv.toFixed(1)}</td><td class="${hl('pe','vol',r)}">${L5(r.pe.vol)}</td><td class="${cls(r.pe.doi)}${hl('pe','doi',r)}">${sgn(r.pe.doi)}</td><td class="oib ${itmP?'itm':''}${hl('pe','oi',r)}" style="${bar(r.pe.oi,'#3fb95055','right')}">${L5(r.pe.oi)}</td></tr>`}).join('')}
function drawCharts(){if(!S)return;const tr=S.accounts.flatMap(a=>a.trades).sort((a,b)=>a.exit_time<b.exit_time?-1:1);let cum=0;drawEq($('ce'),tr.map(t=>cum+=t.pnl));
 const src=mainChartSrc(),full=src.candles||[],sr=sliceView('main',full,'cinfo'),view=sr.view,hs=chartHeights(),hov=VIEW_ST.main.hov;
 const toMin=s=>{const p=String(s||'').split(':');return p.length>=2?(+p[0])*60+(+p[1]):-1};
 let today0=0;for(let i=1;i<full.length;i++){if(toMin(full[i].t)<toMin(full[i-1].t))today0=i}
 const ex=computeExtraInds(full);
 drawPrice($('cv'),view,hs.cv,false,src.bb,sr.start,IND,'main',sr.slots,ex);
 [['w-cvol','cvol','vol',drawVol,hs.vol],['w-cm','cm','macd',drawMacd,hs.macd],['w-crsi','crsi','rsi',drawRsi,hs.rsi],['w-cdmi','cdmi','dmi',drawDmi,hs.dmi],['w-csmi','csmi','smi',drawSmi,hs.smi],['w-coi','coi','oi',drawDhanOi,hs.oi]].forEach(([wid,cid,k,fn,hh])=>{
  const wr=$(wid),el=$(cid);if(wr)wr.style.display=IND[k]?'':'none';else if(el)el.style.display=IND[k]?'':'none';
  if(el&&IND[k])fn(el,view,hh,sr.slots,sr.start,hov,k=='oi'?today0:ex)});}
function drawOiCharts(){if(!C)return;const h=C.history||[],d=C.data;if(d){barChart($('c1'),d.rows,'oi','Open interest by strike',d.spot);barChart($('c2'),d.rows,'doi','OI change by strike',d.spot);ivChart($('c3'),d.rows);trendChart($('c4'),h);oiCrossChart($('c5'),h)}coiLogChart($('c6'),C.oi_log||[])}
{const c6=$('c6');if(c6){c6.addEventListener('mousemove',e=>{const rows=(C&&C.oi_log)||[],n=rows.length;if(!n)return;const rc=c6.getBoundingClientRect(),w=c6.clientWidth,Lm=52,Rm=12,pw=Math.max(40,w-Lm-Rm),xp=Math.min(18,pw/Math.max(2,n*2)),span=Math.max(1,pw-2*xp),mx=e.clientX-rc.left;C6_HOV=n===1?0:Math.max(0,Math.min(n-1,Math.round((mx-Lm-xp)/span*(n-1))));coiLogChart(c6,rows)});c6.addEventListener('mouseleave',()=>{C6_HOV=null;coiLogChart(c6,(C&&C.oi_log)||[])})}}
function canvasPt(ctx,el,ev){const sc=LAST_SCALE[ctx];if(!sc||!sc.slots)return null;const rc=el.getBoundingClientRect(),mx=Math.max(0,Math.min(sc.w-1,ev.clientX-rc.left)),my=Math.max(0,Math.min(sc.h-1,ev.clientY-rc.top));
 const i=sc.start+Math.max(0,Math.floor(mx/sc.bw));
 const p=sc.L+(sc.h-18-my)/(sc.h-28)*(sc.H-sc.L);return{i,p:Math.round(p*100)/100}}
function bindChart(ctx,ids,getArr,zoomFn,redraw,resetFn){
 const st=VIEW_ST[ctx];
 ids.forEach(id=>{const el=$(id),isPrice=(id=='cv'||id=='skCv');if(!el)return;el.style.cursor='crosshair';
  el.addEventListener('wheel',e=>{const arr=getArr();if(!arr||!arr.length)return;e.preventDefault();
   const rc=el.getBoundingClientRect(),pw=Math.max(1,el.clientWidth-TV_PR),frac=Math.max(0,Math.min(1,(e.clientX-rc.left)/pw));
   zoomFn(e.deltaY<0?1:-1,frac)},{passive:false});
  if(isPrice){
   el.addEventListener('contextmenu',e=>{if(PEND_DRAW||TOOL!='pan'){e.preventDefault();PEND_DRAW=null;setTool('pan')}});
   el.addEventListener('dblclick',e=>{const rc=el.getBoundingClientRect(),mx=e.clientX-rc.left;
    if(mx>=el.clientWidth-TV_PR){st.yScale=1;st.yShift=0;redraw()}else resetFn()});
  }
  let mode=null,sx=0,sy=0,doff=0,dyScale=1,dyShift=0,dzWin=0,dStart=null;
  el.addEventListener('mousedown',e=>{
   const rc=el.getBoundingClientRect(),mx=e.clientX-rc.left,my=e.clientY-rc.top,w=el.clientWidth,h=el.clientHeight;
   if(isPrice&&mx>=w-TV_PR&&e.button==0){mode='yscale';sy=e.clientY;dyScale=st.yScale;el.style.cursor='ns-resize';return}
   if(isPrice&&my>=h-18&&mx<w-TV_PR&&e.button==0){mode='xscale';sx=e.clientX;dzWin=st.zwin||(getArr()||[]).length+st.rPad;el.style.cursor='ew-resize';return}
   if(isPrice&&TOOL!='pan'&&e.button==0){const pt=canvasPt(ctx,el,e);if(!pt)return;
    if(TOOL=='hline'){const k=drawKey(ctx);(DRAWS[k]=DRAWS[k]||[]).push({ctx,tool:'hline',i0:pt.i,p0:pt.p,i1:pt.i,p1:pt.p});saveDraws();setTool('pan');return}
    if(!PEND_DRAW){PEND_DRAW={ctx,tool:TOOL,i0:pt.i,p0:pt.p,i1:pt.i,p1:pt.p};dStart=[e.clientX,e.clientY];redraw()}
    else if(PEND_DRAW.ctx==ctx){PEND_DRAW.i1=pt.i;PEND_DRAW.p1=pt.p;const k=drawKey(ctx);(DRAWS[k]=DRAWS[k]||[]).push(Object.assign({},PEND_DRAW));saveDraws();PEND_DRAW=null;dStart=null;setTool('pan')}
    return}
   mode='pan';sx=e.clientX;sy=e.clientY;doff=st.zoff;dyShift=st.yShift;
   if(st.zwin===0){const tot=(getArr()||[]).length;if(tot){st.zwin=tot+st.rPad;st.zoff=0;doff=0}}
   el.style.cursor='grabbing'});
  el.addEventListener('mousemove',e=>{
   const arr=getArr()||[],rc=el.getBoundingClientRect(),mx=e.clientX-rc.left,my=e.clientY-rc.top,w=el.clientWidth,h=el.clientHeight;
   if(!mode&&isPrice){el.style.cursor=mx>=w-TV_PR?'ns-resize':(my>=h-18?'ew-resize':'crosshair')}
   if(!mode&&arr.length&&st.slots){const bw=(w-TV_PR)/st.slots;if(bw>0){const gi=st.start+Math.max(0,Math.floor(mx/bw)),b=arr[gi];st.hov={mx,my,gi,t:b?b.t:'',pane:id};redraw()}}
  });
  el.addEventListener('mouseleave',()=>{if(st.hov&&st.hov.pane==id){st.hov=null;redraw()}});
  addEventListener('mousemove',e=>{
   if(isPrice&&PEND_DRAW&&PEND_DRAW.ctx==ctx){const pt=canvasPt(ctx,el,e);if(pt){PEND_DRAW.i1=pt.i;PEND_DRAW.p1=pt.p;redraw()}}
   if(!mode)return;const arr=getArr()||[];if(!arr.length)return;
   if(mode=='yscale'){st.yScale=Math.max(0.25,Math.min(6,dyScale*Math.exp(-(e.clientY-sy)*0.008)));redraw();return}
   if(mode=='xscale'){const tot=arr.length,f=Math.exp((sx-e.clientX)*0.006),ns=Math.max(8,Math.min(tot+30,Math.round(dzWin*f)));
    const curStart=st.start,curSlots=st.slots||dzWin,mid=curStart+0.5*curSlots;st.zwin=ns;st.zoff=Math.round(tot+st.rPad-(mid-0.5*ns)-ns);redraw();return}
   if(mode=='pan'){const slots=st.slots||arr.length,bw=(el.clientWidth-TV_PR)/slots||1,tot=arr.length;
    const minOff=-(slots-3),maxOff=Math.max(0,tot+st.rPad-3);
    st.zoff=Math.max(minOff,Math.min(maxOff,doff+Math.round((e.clientX-sx)/bw)));
    const sc=LAST_SCALE[ctx];if(isPrice&&sc&&st.yScale!==1){st.yShift=dyShift+(e.clientY-sy)*(sc.H-sc.L)/(sc.h-28)}
    redraw()}
  });
  addEventListener('mouseup',e=>{
   if(isPrice&&PEND_DRAW&&PEND_DRAW.ctx==ctx&&dStart&&Math.hypot(e.clientX-dStart[0],e.clientY-dStart[1])>12){
    const pt=canvasPt(ctx,el,e);if(pt){PEND_DRAW.i1=pt.i;PEND_DRAW.p1=pt.p}
    const k=drawKey(ctx);(DRAWS[k]=DRAWS[k]||[]).push(Object.assign({},PEND_DRAW));saveDraws();PEND_DRAW=null;dStart=null;setTool('pan');return}
   dStart=null;if(mode){mode=null;el.style.cursor='crosshair'}})});
}
bindChart('main',['cv','cvol','cm','crsi','cdmi','csmi','coi'],()=>mainChartSrc().candles,zoomChart,drawCharts,resetZoom);
bindChart('sk',['skCv','skVol','skCm','skRsi','skDmi','skSmi'],()=>SK_DATA&&SK_DATA.candles,zoomSk,drawStockCharts,resetSkZoom);
if(!STOCK_PAGE){load();loadLog();loadChain();setInterval(loadChain,5000);setInterval(load,2000);setInterval(loadLog,4000)}
addEventListener('resize',()=>{drawCharts();drawOiCharts();drawStockCharts();if(BT)drawEq($('btEq'),BT.equity)});

// ===== tabs, symbol bar, profile, history =====
let ST=null,TAB='chart',VIEW=null,BT=null;const TABS=['watch','chart','oc','coa','oi','trades','profile','bt','scan'];
function showTab(t){TAB=t;try{localStorage.setItem('tab',t)}catch(e){}
 TABS.forEach(x=>{const el=$('t-'+x);if(el)el.style.display=(t=='all'?((x=='profile'||x=='bt'||x=='watch'||x=='scan')?'none':''):(x==t?'':'none'))});
 document.querySelectorAll('.tb').forEach(b=>b.classList.toggle('on',b.dataset.t==t));{const pb=document.getElementById('profBtn');if(pb)pb.classList.toggle('on',t=='profile')}
 if(t=='profile'||t=='bt')loadSettings();if(t=='scan')loadScan();if(t=='watch'){loadOverview();renderWatch()}if(t=='bt'&&BT)setTimeout(()=>drawEq($('btEq'),BT.equity),30);
 setTimeout(()=>{drawCharts();drawOiCharts()},30)}
document.querySelectorAll('.tb').forEach(b=>b.onclick=()=>showTab(b.dataset.t));
async function loadSettings(first){let r;try{r=await(await fetch('/api/settings')).json()}catch(e){return}
 ST=r;const u=r.ui;
 if($('riskRuleNote'))$('riskRuleNote').textContent=u.indicator==='day_low_breaker'
  ?'Day Low/High Breaker uses spot OB/swing SL, 1.5R TP1, and its runner rules; the % SL/Target and SL→Cost controls below do not apply.'
  :'The % SL/Target and SL→Cost controls below apply to option-premium-based strategies.';
 $('ind_sel').innerHTML=r.indicators.map(i=>`<option value="${i.id}" ${i.id==u.indicator?'selected':''} ${i.ready?'':'disabled'}>${i.label}${i.ready?'':' (not in this build)'}</option>`).join('');
 if(r.rules_engine){const ae=document.activeElement;if($('rulesEntryTf')&&ae!=$('rulesEntryTf'))$('rulesEntryTf').value=String(r.rules_engine.entry_tf||15);if($('rulesTrendTf')&&ae!=$('rulesTrendTf'))$('rulesTrendTf').value=String(r.rules_engine.trend_tf||60);if(first&&$('btEntryTf'))$('btEntryTf').value=String(r.rules_engine.entry_tf||15);if(first&&$('btTrendTf'))$('btTrendTf').value=String(r.rules_engine.trend_tf||60)}
 syncRulesTfControls();
 if(r.risk){const ae=document.activeElement;if($('rkSl')&&ae!=$('rkSl')&&ae!=$('rkTgt')&&ae!=$('rkCost')&&ae!=$('rkRe')){$('rkSl').value=r.risk.stop_loss_pct;$('rkTgt').value=r.risk.target_pct;$('rkCost').value=r.risk.sl_to_cost_pnl??1500;$('rkRe').checked=!!r.risk.reenter_on_reversal}}
 if($('btSym')){const curBt=$('btSym').value||SYM||r.active_symbol;$('btSym').innerHTML=r.supported.map(s=>`<option value="${s}">${s}</option>`).join('');if(r.supported.includes(curBt))$('btSym').value=curBt}
 if($('btStrat')&&r.backtest_strategies){const curSt=$('btStrat').value||'supertrend_macd';$('btStrat').innerHTML=r.backtest_strategies.map(x=>`<option value="${x.id}">${x.label}</option>`).join('');if(r.backtest_strategies.some(x=>x.id==curSt))$('btStrat').value=curSt;btStratChg()}
 $('oif').checked=u.oi_filter;$('coam').checked=!!u.require_coa_match;syncOiControls();$('clickmode').value=CM;renderSyms();
 if(S)document.title=u.title+' · '+S.config.symbol;
 if(!first||!$('pa').options.length){const cur=$('pa').value;$('pa').innerHTML=r.accounts.map(a=>`<option value="${a.name}">${a.name}</option>`).join('');if(cur)$('pa').value=cur;fillProf()}
 const t=r.telegram;$('tge').checked=t.enabled;$('tgh').textContent=t.token_hint?`(saved: ${t.token_hint})`:'';if(!$('tgc').value)$('tgc').value=t.chat_id}
function fillProf(){if(!ST)return;const a=ST.accounts.find(x=>x.name==$('pa').value);if(!a)return;
 $('pa').options[$('pa').selectedIndex].text=`${a.name} (${a.connected?'OK':'NOT CONNECTED'})`;$('pcid').value=a.client_id;$('pip').value=a.static_ip;
 $('ptok').textContent=a.token_hint?`(saved: ${a.token_hint}${a.token_exp?', exp: '+a.token_exp:''})`:'(not set)'}
async function togSym(x,on){const cur=ST.ui.symbols.filter(y=>y!=x);if(on)cur.push(x);await post('/api/selection',{symbols:cur});loadSettings()}
function syncOiControls(){$('coam').disabled=!$('oif').checked}
function syncRulesTfControls(){const isR=['rules_engine','rules_engine_buy','rules_opt_sell'].includes($('ind_sel').value);if($('rulesTfWrap'))$('rulesTfWrap').style.display=isR?'inline-flex':'none'}
async function saveSel(withTf){const payload={indicator:$('ind_sel').value,oi_filter:$('oif').checked,require_coa_match:$('coam').checked,symbols:ST.ui.symbols};if(withTf&&$('rulesEntryTf')&&$('rulesTrendTf')){let e=+($('rulesEntryTf').value||15),t=+($('rulesTrendTf').value||60);if(t<e){t=e;if([...$('rulesTrendTf').options].some(o=>+o.value==t))$('rulesTrendTf').value=String(t)}payload.rules_entry_tf=e;payload.rules_trend_tf=t}await post('/api/selection',payload);load();loadSettings()}
async function addSym(){const v=$('symq').value.trim();if(!v)return;await post('/api/selection',{add:v,symbols:ST.ui.symbols});$('symq').value='';loadSettings()}
async function saveCred(){$('pmsg').className='note';$('pmsg').textContent='Validating with Dhan...';
 const r=await post('/api/credentials',{account:$('pa').value,client_id:$('pcid').value,access_token:$('ptk').value,static_ip:$('pip').value});
 $('pmsg').className='note '+(r.ok?'ok':'bad');$('pmsg').textContent=r.ok?r.message:(r.error||'Failed');if(r.ok){$('ptk').value='';loadSettings();load()}}
async function saveTg(test){$('tmsg').className='note';$('tmsg').textContent='Saving...';
 const r=await post('/api/telegram',{enabled:$('tge').checked,bot_token:$('tgt').value,chat_id:$('tgc').value,test:test});
 $('tmsg').className='note '+(r.ok?'ok':'bad');$('tmsg').textContent=r.ok?r.message:(r.error||'Failed');if(r.ok)$('tgt').value='';loadSettings()}
function thScopeUrl(u){const f=$('thf')?$('thf').value:'ALL';return f=='ALL'?u+(u.includes('?')?'&':'?')+'symbol=ALL':q(u)}
function renderLiveTrades(){if(HISTV)return;const f=$('thf')?$('thf').value:'ALL';
 const rows=(f=='ALL'&&OV&&OV.symbols)?OV.symbols.flatMap(x=>(x.trade_list||[]).map(t=>Object.assign({sym:x.symbol,acct:t.account},t))):(S?S.accounts.flatMap(a=>a.trades.map(t=>Object.assign({sym:S.symbol,acct:a.name},t))):[]);
 rows.sort((a,b)=>a.exit_time<b.exit_time?1:-1);
 const w=rows.filter(x=>x.pnl>0).length,n=rows.reduce((a,x)=>a+x.pnl,0);
 if($('hsum'))$('hsum').innerHTML=rows.length?`${rows.length} trades &middot; ${w} wins &middot; ${money(n)}`:'';
 table($('tt'),['Symbol','Account','Contract','Qty','Entry','Exit','P&L','Reason','Remark (Strategy)','Exit time'],
  rows.map(t=>[t.sym||t.symbol_key||String(t.symbol||'').split('-')[0],t.acct,t.symbol,t.qty,fmt(t.entry),fmt(t.exit),money(t.pnl),t.reason,rk(t.remark),(t.exit_time||'').slice(11)]))}
function onThFilter(){histDates();if(HISTV)loadHist();else renderLiveTrades()}
async function loadHist(){const v=$('hd').value;if(v=='live'){HISTV=false;$('hsum').textContent='';return renderLiveTrades()}
 HISTV=true;let r;try{r=await(await fetch(thScopeUrl('/api/trades?date='+v))).json()}catch(e){return}
 const t=r.trades.slice().sort((a,b)=>a.exit_time<b.exit_time?1:-1),w=t.filter(x=>x.pnl>0).length,n=t.reduce((a,x)=>a+x.pnl,0);
 $('hsum').innerHTML=`${t.length} trades &middot; ${w} wins &middot; ${money(n)}`;
 table($('tt'),['Symbol','Account','Contract','Qty','Entry','Exit','P&L','Reason','Remark (Strategy)','Exit time'],
  t.map(x=>[String(x.symbol||'').split('-')[0],x.acct,x.symbol,x.qty,fmt(x.entry),fmt(x.exit),money(x.pnl),x.reason,rk(x.remark),(x.exit_time||'').slice(11)]))}
async function histDates(){try{const r=await(await fetch(thScopeUrl('/api/trades'))).json(),cur=$('hd').value;
 $('hd').innerHTML='<option value="live">Today (live)</option>'+r.dates.map(d=>`<option value="${d}">${d}</option>`).join('');$('hd').value=cur&&[...$('hd').options].some(o=>o.value==cur)?cur:'live'}catch(e){}}
// ===== multi-symbol bar: tick = paper-trade, click name = view (same tab or new tab), arrow = own tab =====
let OV=null,CM='same';try{CM=localStorage.getItem('clickmode')||'same'}catch(e){}
function setClickMode(v){CM=v;try{localStorage.setItem('clickmode',v)}catch(e){}renderSyms()}
function symUrl(x){return location.pathname+'?symbol='+encodeURIComponent(x)}
function clickSym(ev,x){if(ev.ctrlKey||ev.metaKey||ev.shiftKey||ev.button==1)return true;   // browser opens its own new tab
 ev.preventDefault();if(CM=='new')window.open(symUrl(x),'sym_'+x);else gotoSym(x);return false}
function gotoSym(x){x=x.toUpperCase();if(x==SYM)return;SYM=x;history.pushState({},'',symUrl(x));resetView()}
function resetView(){S=null;C=null;MAIN_CH=null;MAIN_TF_AT=0;Object.assign(VIEW_ST.main,{zwin:0,zoff:0,yScale:1,yShift:0,hov:null});HISTV=false;$('status').textContent='loading '+(SYM||'')+'...';$('status').className='badge mut';
 load();loadChain();loadLog();histDates();loadOverview();renderSyms()}
addEventListener('popstate',()=>{SYM=(new URLSearchParams(location.search).get('symbol')||'').toUpperCase()||null;resetView()});
function viewSym(){const v=($('symq').value||'').trim().toUpperCase();if(!v)return;$('symq').value='';if(CM=='new')window.open(symUrl(v),'sym_'+v);else gotoSym(v)}
function renderSyms(){if(!ST)return;setTimeout(renderWatch,0);const r=ST,u=r.ui,cur=SYM||r.active_symbol,list=[...new Set(r.syms.concat(u.custom,u.symbols))];
 $('symlb').textContent=r.paper_mode?'Paper-trade symbols (tick = trade)':'Auto-trade symbols (tick = trade)';
 $('symc').innerHTML=list.map(x=>{const o=(OV&&OV.symbols.find(z=>z.symbol==x))||{},on=u.symbols.includes(x),sup=r.supported.includes(x);
  const sg=o.signal?`<span class="sg ${o.signal}">${o.signal}</span>`:'';
  const pl=o.running&&o.net!=null?`<span class="pl ${cls(o.net)}">${o.net>0?'+':''}${fmt(o.net,0)}</span>`:'';
  const md=!sup?'<span class="md mut">n/a</span>':o.running?(o.trade_enabled?`<span class="md ok">${r.paper_mode?'PAPER':'LIVE'}</span>`:`<span class="md mut" title="${o.watch_reason||''}">watch</span>`):'';
  return `<span class="sc ${on?'on':''} ${x==cur?'act':''}"><input type="checkbox" ${on?'checked':''} ${sup?'':'disabled'} title="${sup?'tick = paper-trade this symbol':'options only'}" onchange="togSym('${x}',this.checked)">`
   +`<a class="sn" href="${symUrl(x)}" onclick="return clickSym(event,'${x}')" title="${CM=='new'?'open in its own tab':'show here'} (Ctrl+click = new tab)">${x}</a>${sg}${pl}${md}`
   +`<a class="nt" href="${symUrl(x)}" target="sym_${x}" title="open ${x} in its own browser tab">&#8599;</a></span>`}).join('');
 const act=u.symbols.filter(x=>r.supported.includes(x));$('trading').textContent=`Trading (${act.length}): ${act.join(', ')||'none'}`;
 const n=[];if(!r.paper_mode&&!r.multi.live_trading&&u.symbols.some(x=>x!=r.active_symbol))n.push(`LIVE mode: only ${r.active_symbol} places orders; other ticked symbols stay watch-only (config multi.live_trading).`);
 const bad=u.symbols.filter(x=>!r.supported.includes(x));if(bad.length)n.push(`${bad.join(', ')}: not supported (supported: ${r.supported.join(', ')}).`);
 $('symnote').textContent=n.join(' ')}
let SEL_POS=new Set();
function posKey(p){return p.symbol_key+'|'+p.account+'|'+p.symbol}
function syncSelBtn(){const b=$('clsSelBtn');if(!b)return;b.style.display=SEL_POS.size?'':'none';b.textContent='Close Selected ('+SEL_POS.size+')'}
function togPosSel(k,on){if(on)SEL_POS.add(k);else SEL_POS.delete(k);syncSelBtn();
 const allP=(OV&&OV.symbols||[]).flatMap(x=>x.positions||[]),sa=$('tpSelAll');if(sa)sa.checked=allP.length>0&&allP.every(p=>SEL_POS.has(posKey(p)))}
function togAllPos(on){const allP=(OV&&OV.symbols||[]).flatMap(x=>x.positions||[]);
 allP.forEach(p=>{if(on)SEL_POS.add(posKey(p));else SEL_POS.delete(posKey(p))});renderOpenPositions()}
function renderOpenPositions(){if(!OV)return;const t=OV.totals,allP=(OV.symbols||[]).flatMap(x=>(x.positions||[]));
 const live=new Set(allP.map(posKey));[...SEL_POS].forEach(k=>{if(!live.has(k))SEL_POS.delete(k)});
 syncSelBtn();
 if($('tpAllSum'))$('tpAllSum').innerHTML=allP.length?`&middot; ${allP.length} open &middot; Unrealized ${money(t.unrealized)}`:'';
 const allSel=allP.length>0&&allP.every(p=>SEL_POS.has(posKey(p)));
 const selHdr=allP.length?`<input type="checkbox" id="tpSelAll" ${allSel?'checked':''} title="Select all" onchange="togAllPos(this.checked)">`:'';
 if($('tpAll'))table($('tpAll'),[selHdr,'Symbol','Account','Contract','Side','Qty','Entry','LTP','SL','Target / TP1','Unrealized','Since','Remark (Strategy)','Action'],
  allP.map(p=>{const k=posKey(p),spotRisk=p.risk_basis==='SPOT',unit=spotRisk?' (spot)':'',side=spotRisk?(p.signal==='BULL'?'LONG spot / BUY CE':'SHORT spot / BUY PE'):p.direction;return[`<input type="checkbox" ${SEL_POS.has(k)?'checked':''} onchange='togPosSel(${JSON.stringify(k)},this.checked)'>`,p.symbol_key,p.account,p.symbol,side,p.qty+' ('+p.lots+'L)',fmt(p.entry_price),p.ltp==null?'-':fmt(p.ltp),fmt(p.sl_price)+unit,fmt(p.target_price)+unit,money(p.unrealized),(p.entry_time||'').slice(11),rk(p.remark),`<div style="display:flex;gap:6px;justify-content:flex-end"><button onclick='openTpSl(${JSON.stringify(p.symbol_key)},${JSON.stringify(p.account)},${JSON.stringify(p.symbol)},${p.sl_price==null?'null':p.sl_price},${p.target_price==null?'null':p.target_price},${spotRisk})'>Modify SL/TP</button><button class="danger" onclick='closePos(${JSON.stringify(p.symbol_key)},${JSON.stringify(p.account)},${JSON.stringify(p.symbol)})'>Close</button></div>`]}))}
async function loadOverview(){try{OV=await(await fetch('/api/overview')).json()}catch(e){return}
 const t=OV.totals;$('ovtxt').innerHTML=`Net ${money(t.net)} &middot; realized ${money(t.realized)} &middot; unrealized ${money(t.unrealized)} &middot; open positions ${t.open_positions} &middot; trades ${t.trades}`;
 renderTopPnl();
 renderOpenPositions();
 renderLiveTrades();
 renderSyms();renderWatch()}
function renderWatch(){const el=$('wlT');if(!el||!ST)return;const r=ST,u=r.ui,cur=SYM||r.active_symbol,list=[...new Set(r.syms.concat(u.custom,u.symbols))];
 const head=['Symbol','Spot','Signal','Mode','Net P&L','Open','Trades','Trade','Actions'];
 const rows=list.map(x=>{const o=(OV&&OV.symbols.find(z=>z.symbol==x))||{},on=u.symbols.includes(x),sup=r.supported.includes(x),cu=u.custom.includes(x);
  const md=!sup?'<span class="mut">options only</span>':o.running?(o.trade_enabled?(r.paper_mode?'PAPER':'LIVE'):'<span class="mut">watch</span>'):'<span class="mut">-</span>';
  return [`<b>${x}</b>${x==cur?' <span class="tag">viewing</span>':''}`,o.spot!=null?fmt(o.spot):'-',o.signal?`<span class="sig ${o.signal}">${o.signal}</span>`:'-',md,
   o.running&&o.net!=null?money(o.net):'-',o.open_positions!=null?o.open_positions:'-',o.trades!=null?o.trades:'-',
   `<input type="checkbox" ${on?'checked':''} ${sup?'':'disabled'} onchange="togSym('${x}',this.checked)">`,
   `<div style="display:flex;gap:6px;justify-content:flex-end"><button onclick="gotoSym('${x}');showTab('chart')">Open</button><a class="nt" href="${symUrl(x)}" target="sym_${x}" title="own browser tab">&#8599;</a>${cu?`<button class="danger" onclick="rmWatch('${x}')">Remove</button>`:''}</div>`]});
 table(el,head,rows)}
async function addWatch(){const v=($('wq').value||'').trim().toUpperCase();if(!v||!ST)return;$('wq').value='';
 const r=await post('/api/selection',{add:v,watch_only:true,symbols:ST.ui.symbols});$('wlMsg').textContent=r&&r.ok?v+' added':'Could not add '+v+' (letters/digits only)';loadSettings();loadOverview()}
async function rmWatch(x){if(!confirm('Remove '+x+' from the watchlist?'))return;await post('/api/selection',{remove:x,symbols:ST.ui.symbols.filter(y=>y!=x)});loadSettings();loadOverview()}
async function pauseAll(v){await post('/api/pause',{paused:v,symbol:'ALL'});load();loadOverview()}
async function squareAll(){if(confirm('Square off ALL open positions in ALL symbols now and pause new entries?')){await post('/api/squareoff',{symbol:'ALL'});load();loadOverview()}}
function setOpMsg(r){const el=$('opMsg');if(!el)return;el.className='note '+(r.ok?'ok':'bad');el.textContent=r.ok?(r.message||'Done'):(r.error||'Failed')}
async function closePos(sym,acct,contract){if(!confirm(`Close open position ${contract} [${acct}] now?`))return;
 if($('opMsg')){$('opMsg').className='note';$('opMsg').textContent='Closing '+contract+'...'}
 const r=await post('/api/close_position',{symbol:sym,account:acct});setOpMsg(r);load();loadOverview()}
async function closeSelPos(){const allP=(OV&&OV.symbols||[]).flatMap(x=>x.positions||[]).filter(p=>SEL_POS.has(posKey(p)));
 if(!allP.length)return;
 if(!confirm(`Close ${allP.length} selected position(s)?\n`+allP.map(p=>`${p.symbol_key}: ${p.symbol} [${p.account}]`).join('\n')))return;
 if($('opMsg')){$('opMsg').className='note';$('opMsg').textContent=`Closing ${allP.length} selected position(s)...`}
 let ok=0,errs=[];
 for(const p of allP){
  const r=await post('/api/close_position',{symbol:p.symbol_key,account:p.account});
  if(r&&r.ok){ok++;SEL_POS.delete(posKey(p))}else errs.push(`${p.symbol}: ${(r&&r.error)||'Failed'}`);
 }
 syncSelBtn();
 setOpMsg(errs.length?{ok:false,error:`Closed ${ok}/${allP.length}. Failed: ${errs.join('; ')}`}:{ok:true,message:`Closed ${ok} selected position(s)`});
 load();loadOverview()}
async function closeSymAll(){const sym=SYM||(S&&S.symbol)||'';if(!sym||!confirm(`Close ALL open ${sym} positions now?`))return;
 if($('opMsg')){$('opMsg').className='note';$('opMsg').textContent='Closing '+sym+' positions...'}
 const r=await post('/api/close_all',{symbol:sym});setOpMsg(r);load();loadOverview()}
async function closeAllPos(){if(!confirm('Close ALL open positions across ALL symbols now?'))return;
 if($('opMsg')){$('opMsg').className='note';$('opMsg').textContent='Closing all open positions...'}
 const r=await post('/api/close_all',{symbol:'ALL'});setOpMsg(r);load();loadOverview()}
async function saveFullBackup(){if($('opMsg')){$('opMsg').className='note';$('opMsg').textContent='Saving backup...'}
 const r=await post('/api/backup',{symbol:'ALL'});setOpMsg(r)}
let TP_SYM=null,TP_ACCT=null;
function openTpSl(symKey,acct,contract,sl,tgt,spotRisk){TP_SYM=symKey;TP_ACCT=acct;$('tpLbl').textContent=symKey+' · '+acct+' · '+contract;$('tpSl').value=sl==null?'':sl;$('tpTgt').value=tgt==null?'':tgt;$('tpSlLabel').textContent=spotRisk?'Spot SL (required)':'SL Price (0=clear)';$('tpTgtLabel').textContent=spotRisk?'Spot TP1 (required)':'Target Price (0=clear)';$('tpMsg').textContent='';$('tpslBox').style.display='flex'}
async function saveTpSl(){if(!TP_ACCT)return;$('tpMsg').className='note';$('tpMsg').textContent='Saving...';
 const r=await post('/api/position_tpsl',{symbol:TP_SYM||SYM,account:TP_ACCT,sl_price:$('tpSl').value,target_price:$('tpTgt').value});
 $('tpMsg').className='note '+(r.ok?'ok':'bad');$('tpMsg').textContent=r.ok?r.message:(r.error||'Failed');if(r.ok){setTimeout(()=>{$('tpslBox').style.display='none'},800);load();loadOverview()}}
async function saveRisk(){$('rkMsg').className='note';$('rkMsg').textContent='Saving...';
 const r=await post('/api/risk',{stop_loss_pct:+$('rkSl').value,target_pct:+$('rkTgt').value,sl_to_cost_pnl:+$('rkCost').value,reenter_on_reversal:$('rkRe').checked});
 $('rkMsg').className='note '+(r.ok?'ok':'bad');$('rkMsg').textContent=r.ok?r.message:(r.error||'Failed');if(r.ok){load();loadSettings()}}
async function toggleMode(){const cur=($('mode')&&$('mode').textContent||'').trim();if(cur!='PAPER'&&cur!='LIVE')return;
 const toLive=cur=='PAPER';
 const msg=toLive?'Switch to LIVE mode?\n\nReal money orders will be placed on Dhan! Only the primary symbol trades unless multi.live_trading is enabled.\n\nMake sure all open paper positions are closed.':'Switch back to PAPER mode?\n\nNew orders will be simulated (no real money orders).';
 if(!confirm(msg))return;
 const r=await post('/api/mode',{paper_mode:!toLive});
 if(!r||!r.ok){alert((r&&r.error)||'Could not switch mode');return}
 load();loadSettings();loadOverview();histDates()}
function btStratChg(){if(!$('btStrat'))return;const v=$('btStrat').value,useSt=['supertrend_macd','supertrend_macd_mt5','supertrend','both'].includes(v),useR=['rules_engine','rules_engine_buy','rules_opt_sell'].includes(v);if($('btStL'))$('btStL').disabled=!useSt;if($('btStM'))$('btStM').disabled=!useSt;if($('btRulesTf'))$('btRulesTf').style.display=useR?'':'none'}
async function runBacktest(){const sym=$('btSym').value||SYM,strat=$('btStrat')?$('btStrat').value:'supertrend_macd';$('btRun').disabled=true;$('btMsg').className='note';$('btMsg').textContent='Fetching candles & running backtest...';
 const btBody={symbol:sym,strategy:strat,days:+$('btDays').value,tf:+$('btTf').value,lots:+$('btLots').value,st_len:+$('btStL').value,st_mult:+$('btStM').value,sl_pct:+$('btSl').value,tgt_pct:+$('btTgt').value,atm_premium:+$('btPrem').value,reenter:$('btRe').checked};
 if($('btEntryTf')&&$('btTrendTf')){btBody.rules_entry_tf=+$('btEntryTf').value;btBody.rules_trend_tf=Math.max(btBody.rules_entry_tf,+$('btTrendTf').value)}
 const r=await post('/api/backtest',btBody);
 $('btRun').disabled=false;if(!r.ok){$('btMsg').className='note bad';$('btMsg').textContent=r.error||'Backtest failed';return}
 BT=r;const s=r.summary;$('btDl').style.display='';
 $('btMsg').className='note ok';$('btMsg').textContent=`${r.strategy_label||r.strategy} · ${r.symbol} (${r.tf}m) · ${r.from_date} to ${r.to_date} · ${r.candles} candles · qty ${r.qty} (x${r.pnl_multiplier})`;
 $('btK').innerHTML=[['Net P&L',money(s.net_pnl)],['Gross / Charges',`${money(s.gross_pnl)} <span class="mut" style="font-size:12px">/ -${fmt(s.charges)}</span>`],['Trades / Win rate',`${s.trades} / ${s.win_rate}%`],['Wins / Losses',`<span class="ok">${s.wins}</span> / <span class="bad">${s.losses}</span>`],['Max Drawdown',`<span class="bad">${fmt(s.max_drawdown)}</span>`],['Profit Factor',s.profit_factor==null?'-':s.profit_factor]].map(([k,v])=>`<div class="card"><div class="k">${k}</div><div class="v" style="font-size:18px">${v}</div></div>`).join('');
 drawEq($('btEq'),r.equity);
 table($('btDay'),['Date','Trades','Wins','Net P&L'],r.daily.slice().reverse().map(d=>[d.date,d.trades,d.wins,money(d.net_pnl)]));
 table($('btTr'),['Side','Entry Time','Exit Time','Spot In','Spot Out','Opt In','Opt Out','Net P&L','Reason'],r.trades.slice().reverse().map(t=>[t.side,t.entry_time,t.exit_time,fmt(t.spot_entry),fmt(t.spot_exit),fmt(t.entry_px),fmt(t.exit_px),money(t.net_pnl),t.reason]))}
function dlBtCsv(){if(!BT||!BT.trades.length)return;const cols=['date','side','entry_time','exit_time','spot_entry','spot_exit','entry_px','exit_px','qty','gross_pnl','charges','net_pnl','reason'];
 const csv=[cols.join(','),...BT.trades.map(t=>cols.map(c=>t[c]).join(','))].join('\n');
 const a=document.createElement('a');a.href='data:text/csv;charset=utf-8,'+encodeURIComponent(csv);a.download=`backtest_${BT.symbol}_${BT.strategy||'supertrend_macd'}_${BT.from_date}_${BT.to_date}.csv`;a.click()}
if(!STOCK_PAGE){loadOverview();setInterval(loadOverview,2000)}
let _t=null;try{_t=localStorage.getItem('tab')}catch(e){}

// ===== minimize / expand any section (card or box) =====
let MN={};try{MN=JSON.parse(localStorage.getItem('mn')||'{}')}catch(e){}
function mnSave(){try{localStorage.setItem('mn',JSON.stringify(MN))}catch(e){}}
function mnKey(box,h){const t=box.closest('.tab'),sib=[...(t||document).querySelectorAll('.card,.box')].filter(x=>x.querySelector('h3,h4')).indexOf(box);return (t?t.id:'x')+'|'+(h.dataset.k||h.textContent.replace(/[^A-Za-z&% ]/g,'').trim().slice(0,40)||sib)}
function mnApply(box,col){box.classList.toggle('mncol',col);if(col)box.style.height='';else if(box.dataset.mk&&MNH[box.dataset.mk])box.style.height=MNH[box.dataset.mk];const b=box.querySelector('.mn');if(b)b.textContent=col?'+':'\u2212'}
function mnToggle(box,key,force){const col=force==null?!box.classList.contains('mncol'):force;MN[key]=col?1:0;mnSave();mnApply(box,col);if(!col)setTimeout(()=>{try{drawCharts();drawOiCharts();if(BT&&$('btEq'))drawEq($('btEq'),BT.equity)}catch(e){}},40)}
let MNO={},MNH={};try{MNO=JSON.parse(localStorage.getItem('mno')||'{}');MNH=JSON.parse(localStorage.getItem('mnh')||'{}')}catch(e){}
function mnPK(par){const t=par.closest('.tab');return (t?t.id:'x')+'/'+(par.id||par.className.split(' ')[0]||par.tagName)}
function mnOrderApply(par){const o=MNO[mnPK(par)];if(!o)return;const kids=[...par.children].filter(x=>x.dataset&&x.dataset.mk);if(kids.length<2)return;
 const want=[...kids].sort((x,y)=>{const i=o.indexOf(x.dataset.mk),j=o.indexOf(y.dataset.mk);return (i<0?999:i)-(j<0?999:j)});
 if(want.every((x,i)=>x===kids[i]))return;const ref=kids[kids.length-1].nextSibling;want.forEach(x=>par.insertBefore(x,ref))}
function mnOrderSave(par){MNO[mnPK(par)]=[...par.children].filter(x=>x.dataset&&x.dataset.mk).map(x=>x.dataset.mk);try{localStorage.setItem('mno',JSON.stringify(MNO))}catch(e){}}
let MDRAG=null;
function mnScan(){const pars=new Set();document.querySelectorAll('.main .card,.main .box').forEach(box=>{
 const h=box.querySelector('h3,h4');if(!h||h.closest('.card,.box')!==box)return;const chain=[];let c=h.parentElement;while(c&&c!==box){chain.push(c);c=c.parentElement}
 if(!c)return;const top=chain.length?chain[chain.length-1]:h;if(box.firstElementChild!==top)return;
 h.classList.add('cap');chain.forEach(x=>x.classList.add('capp'));
 if(!h.querySelector('.mn')){const key=mnKey(box,h),b=document.createElement('span');b.className='mn';b.title='Minimize / expand';
  b.onclick=ev=>{ev.stopPropagation();mnToggle(box,key)};
  const m=document.createElement('span');m.className='mv';m.textContent='\u2807';m.title='Drag to move this section';m.draggable=true;
  m.addEventListener('dragstart',ev=>{MDRAG=box;box.classList.add('mvdrag');try{ev.dataTransfer.effectAllowed='move';ev.dataTransfer.setData('text/plain',key);ev.dataTransfer.setDragImage(box,12,12)}catch(e){}});
  m.addEventListener('dragend',()=>{if(MDRAG)MDRAG.classList.remove('mvdrag');document.querySelectorAll('.mvover').forEach(x=>x.classList.remove('mvover'));MDRAG=null});
  h.insertBefore(m,h.firstChild);h.insertBefore(b,h.firstChild);box.dataset.mk=key;mnApply(box,!!MN[key]);
  box.addEventListener('dragover',ev=>{if(!MDRAG||MDRAG===box||MDRAG.parentElement!==box.parentElement)return;ev.preventDefault();box.classList.add('mvover')});
  box.addEventListener('dragleave',()=>box.classList.remove('mvover'));
  box.addEventListener('drop',ev=>{if(!MDRAG||MDRAG===box||MDRAG.parentElement!==box.parentElement)return;ev.preventDefault();box.classList.remove('mvover');
   const r=box.getBoundingClientRect(),dr=MDRAG.getBoundingClientRect(),side=Math.abs(r.top-dr.top)<24,before=side?(ev.clientX<r.left+r.width/2):(ev.clientY<r.top+r.height/2);
   box.parentElement.insertBefore(MDRAG,before?box:box.nextSibling);mnOrderSave(box.parentElement)})}
 if(box.dataset.mk){if(!box.classList.contains('rs'))box.classList.add('rs');const hh=MNH[box.dataset.mk];if(hh&&!box.style.height&&!box.classList.contains('mncol'))box.style.height=hh;pars.add(box.parentElement)}});
 pars.forEach(mnOrderApply)}
addEventListener('pointerup',()=>setTimeout(()=>{let ch=false;document.querySelectorAll('.main [data-mk].rs').forEach(b=>{if(b.classList.contains('mncol'))return;const hv=b.style.height;if(hv&&MNH[b.dataset.mk]!==hv){MNH[b.dataset.mk]=hv;ch=true}});
 if(ch){try{localStorage.setItem('mnh',JSON.stringify(MNH))}catch(e){}try{drawCharts();drawOiCharts()}catch(e){}}},50));
function mnReset(){if(!confirm('Reset layout (order, size, minimized) to default?'))return;try{['mn','mno','mnh'].forEach(k=>localStorage.removeItem(k))}catch(e){}location.reload()}
function mnAll(col){document.querySelectorAll('.main .tab').forEach(t=>{if(t.style.display=='none')return;t.querySelectorAll('.card,.box').forEach(box=>{if(box.dataset.mk&&box.querySelector('.mn')){MN[box.dataset.mk]=col?1:0;mnApply(box,col)}})});mnSave();if(!col)setTimeout(()=>{try{drawCharts();drawOiCharts()}catch(e){}},40)}
let _mnT=null;new MutationObserver(()=>{clearTimeout(_mnT);_mnT=setTimeout(mnScan,60)}).observe(document.querySelector('.main'),{childList:true,subtree:true});mnScan();
applyTheme(document.documentElement.getAttribute('data-theme'),false);
if(STOCK_PAGE){document.body.classList.add('sk-page');$('skClose').style.display='none';$('skNewTab').style.display='none';document.title=SK_SYM+' · Stock Detail';openStock(SK_SYM);setInterval(loadStockDetail,5000)}
else{showTab(TABS.includes(_t)||_t=='all'?_t:'chart');loadSettings(true);histDates();setInterval(loadSettings,15000);setInterval(loadScan,15000);setInterval(()=>scRules(false),60000);setInterval(histDates,60000)}
</script></body></html>"""
