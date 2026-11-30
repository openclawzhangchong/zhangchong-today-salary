# -*- coding: utf-8 -*-
"""把 dir-1 改造成方向3：硬件仪表盘风。"""
p = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/design-demos/dir-3.html"
s = open(p, encoding="utf-8").read()

s = s.replace("方向一 · 金币主角 · 今日薪资 Android UI", "方向三 · 仪表盘 · 今日薪资 Android UI")
s = s.replace("方向一 · 金币主角 — 把 logo 里的金币做成主屏，币面就是进度环",
              "方向三 · 仪表盘 — 时间是一段可量化的行程，进度是精细刻度环")

s = s.replace("background:radial-gradient(ellipse at 30% 0%,#12213a 0%,#0a1120 70%)",
              "background:radial-gradient(ellipse at 30% 0%,#101820 0%,#080b0f 70%)")
s = s.replace("background:#0d1830", "background:#0a0f14")

old_note = '<div className="board-note"><b>设计逻辑：</b>借 Pentagram 的「一个核心符号贯穿全产品」机制——金币是产品天生的主角。币面刻度环 = 当日进度，金额刻在币面上，点金币即可暂停。设置收进二级页，主屏只留最少信息。<b>form 来自内容：</b>产品叫「今日薪资」、logo 就是金币，主屏理应是一枚会涨钱的金币。</div>'
new_note = '<div className="board-note"><b>设计逻辑：</b>借硬件面板的「仪表盘刻度」机制——上班到下班是一段可量化的行程，画成精细刻度环，金额嵌在环中央。冷色底 + 金色高亮只用在读数上，专业工具感。<b>form 来自内容：</b>时间就是仪表——每一格刻度都是一分钟的工资。</div>'
s = s.replace(old_note, new_note)

# Coin → 仪表盘（保留签名）
start = s.index("function Coin(")
end = s.index("function StatusPill(")
dial = '''function Coin({progress=0.88,amount=180.70,onClick}){
  const ticks=[];
  for(let i=0;i<60;i++){
    const a=(i/60)*2*Math.PI-Math.PI/2;
    const major=i%5===0;
    const r1=major?100:106, r2=114;
    ticks.push(<line key={i}
      x1={140+r1*Math.cos(a)} y1={140+r1*Math.sin(a)}
      x2={140+r2*Math.cos(a)} y2={140+r2*Math.sin(a)}
      stroke={i/60<=progress?GOLD:'rgba(255,255,255,.16)'}
      strokeWidth={major?2.5:1.2}/>);
  }
  const pa=progress*2*Math.PI-Math.PI/2;
  return <div onClick={onClick} style={{cursor:'pointer',position:'relative',width:280,height:280,margin:'0 auto'}}>
    <svg width="280" height="280" viewBox="0 0 280 280">
      <circle cx="140" cy="140" r="122" fill="rgba(255,255,255,.02)" stroke="rgba(255,255,255,.06)" strokeWidth="1"/>
      <circle cx="140" cy="140" r="92" fill="none" stroke="rgba(255,255,255,.05)" strokeWidth="14"/>
      <circle cx="140" cy="140" r="92" fill="none" stroke={GOLD} strokeWidth="14" strokeLinecap="round"
        strokeDasharray={`${2*Math.PI*92*progress} ${2*Math.PI*92}`} transform="rotate(-90 140 140)" opacity=".85"/>
      {ticks}
      <circle cx="140" cy="140" r="72" fill="#0a0f14"/>
      <line x1="140" y1="140" x2={140+64*Math.cos(pa)} y2={140+64*Math.sin(pa)} stroke="#fff" strokeWidth="2" strokeLinecap="round"/>
      <circle cx="140" cy="140" r="5" fill={GOLD}/>
      <text x="140" y="96" textAnchor="middle" fill="#6b7f9e" fontSize="11" letterSpacing="2">今日已到账</text>
      <text x="140" y="180" textAnchor="middle" fill={GOLD} fontSize="34" fontWeight="700">¥{amount.toFixed(2)}</text>
    </svg>
    <div style={{textAlign:'center',fontSize:10,color:'#6b7f9e',letterSpacing:'2px',marginTop:-6}}>88% · 08:00 → 17:30</div>
  </div>;
}

'''
s = s[:start] + dial + s[end:]

# StatusPill 加等宽字体感
s = s.replace("fontSize:13,color:paused?'#5dcaa5':GOLD}}> {paused?'已暂停':'跟随时钟 · 计时中'}</span>",
              "fontSize:13,color:paused?'#5dcaa5':GOLD}}> {paused?'已暂停':'跟随时钟 · 计时中'}</span>")

# Home 背景微调为冷灰
s = s.replace("background:'radial-gradient(ellipse at 50% 22%,#1a2c4e 0%,#0d1830 60%)'",
              "background:'radial-gradient(ellipse at 50% 20%,#141c26 0%,#0a0f14 65%)'")

s = s.replace('<div className="phone-label">主屏 · 工作中</div><AppPhone initial="home"/><div className="phone-hint">点金币暂停 · 底部圆点切页</div>',
              '<div className="phone-label">主屏 · 工作中</div><AppPhone initial="home"/><div className="phone-hint">仪表盘刻度环 = 当日进度</div>')

open(p, "w", encoding="utf-8").write(s)
print("dir-3 built", len(s), "chars")
