# -*- coding: utf-8 -*-
"""把 dir-1 改造成方向2：原研哉极简数字风。"""
import re

p = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/design-demos/dir-2.html"
s = open(p, encoding="utf-8").read()

# 标题
s = s.replace("方向一 · 金币主角 · 今日薪资 Android UI", "方向二 · 极简数字 · 今日薪资 Android UI")
s = s.replace("方向一 · 金币主角 — 把 logo 里的金币做成主屏，币面就是进度环",
              "方向二 · 极简数字 — 一个数字占据全部注意力，其余退让")

# 背景改为更沉的墨蓝，几乎黑
s = s.replace("background:radial-gradient(ellipse at 30% 0%,#12213a 0%,#0a1120 70%)",
              "background:#080d18")
s = s.replace("background:#0d1830", "background:#000000")
s = s.replace("radial-gradient(ellipse at 50% 22%,#1a2c4e 0%,#0d1830 60%)", "#000000")
s = s.replace("radial-gradient(ellipse at 50% 30%,#1a2c4e 0%,#0d1830 65%)", "#000000")

# 设计说明
old_note = '<div className="board-note"><b>设计逻辑：</b>借 Pentagram 的「一个核心符号贯穿全产品」机制——金币是产品天生的主角。币面刻度环 = 当日进度，金额刻在币面上，点金币即可暂停。设置收进二级页，主屏只留最少信息。<b>form 来自内容：</b>产品叫「今日薪资」、logo 就是金币，主屏理应是一枚会涨钱的金币。</div>'
new_note = '<div className="board-note"><b>设计逻辑：</b>借原研哉的「减到不可再减」——主屏只留一个巨大金额，状态收成一行小字，进度是一条极细的线。没有卡片、没有图标、没有装饰，让数字本身成为主视觉。<b>form 来自内容：</b>看钱涨这件事，只需要一个数字，其他都是干扰。</div>'
s = s.replace(old_note, new_note)

# 替换 Coin 组件为极简数字（保留函数签名，Home 调用不变）
start = s.index("function Coin(")
end = s.index("function StatusPill(")
coin_new = '''function Coin({progress=0.88,amount=180.70,onClick}){
  return <div onClick={onClick} style={{cursor:'pointer',textAlign:'center',paddingTop:38}}>
    <div style={{fontSize:11,color:'#5c6b82',letterSpacing:'6px',marginBottom:18}}>今日已到账</div>
    <div style={{fontSize:66,fontWeight:200,color:GOLD,letterSpacing:'-2px',fontVariantNumeric:'tabular-nums',lineHeight:1}}>¥{amount.toFixed(2)}</div>
    <div style={{marginTop:28,marginBottom:10,height:1,background:'rgba(255,255,255,.1)',position:'relative'}}>
      <div style={{position:'absolute',left:0,top:0,height:1,width:(progress*100)+'%',background:GOLD}}/>
      <div style={{position:'absolute',left:(progress*100)+'%',top:-3,width:7,height:7,borderRadius:'50%',background:GOLD,boxShadow:'0 0 12px '+GOLD}}/>
    </div>
    <div style={{display:'flex',justifyContent:'space-between',fontSize:10,color:'#5c6b82',letterSpacing:'1px'}}>
      <span>08:00</span><span>已过 88%</span><span>17:30</span>
    </div>
  </div>;
}

'''
s = s[:start] + coin_new + s[end:]

# StatusPill 改为极简（无背景无边框）
start = s.index("function StatusPill(")
end = s.index("function Home(")
status_new = '''function StatusPill({paused,onToggle}){
  return <div onClick={onToggle} style={{cursor:'pointer',fontSize:11,color:paused?'#5dcaa5':GOLD,letterSpacing:'2px'}}>
    {paused?'— 已暂停 —':'· 跟随时钟 · 计时中 ·'}
  </div>;
}

'''
s = s[:start] + status_new + s[end:]

# Home 极简：去卡片，去logo行改为极简，底部速率用细线排列
start = s.index("function Home(")
end = s.index("function Settings(")
home_new = '''function Home({paused,setPaused}){
  const M=({label,value})=> <div style={{flex:1,borderTop:'1px solid rgba(255,255,255,.12)',paddingTop:12}}>
    <div style={{fontSize:10,color:'#5c6b82',letterSpacing:'2px',marginBottom:6}}>{label}</div>
    <div style={{fontSize:19,color:'#e8eef7',fontWeight:300}}>{value}</div>
  </div>;
  return <div style={{padding:'40px 34px',height:'100%',display:'flex',flexDirection:'column',background:'#000'}}>
    <div style={{display:'flex',justifyContent:'space-between',alignItems:'center'}}>
      <span style={{fontSize:12,color:'#8fa6c4',letterSpacing:'3px'}}>今日薪资</span>
      <span style={{fontSize:11,color:'#5c6b82'}}>周三</span>
    </div>
    <div style={{marginTop:96}}><Coin progress={0.88} amount={180.70} onClick={()=>setPaused(!paused)}/></div>
    <div style={{textAlign:'center',marginTop:38}}><StatusPill paused={paused} onToggle={()=>setPaused(!paused)}/></div>
    <div style={{marginTop:'auto',display:'flex',gap:18,paddingBottom:36}}>
      <M label="每秒" value="¥0.0058"/><M label="已工作" value="8h35m"/><M label="剩余" value="55m"/>
    </div>
    <div style={{display:'flex',gap:24,justifyContent:'center',paddingBottom:8}}>
      <span onClick={()=>setPaused(!paused)} style={{fontSize:13,color:GOLD,cursor:'pointer',letterSpacing:'2px'}}>{paused?'继续':'暂停'}</span>
      <span style={{fontSize:13,color:'#5c6b82',letterSpacing:'2px'}}>重置</span>
    </div>
  </div>;
}

'''
s = s[:start] + home_new + s[end:]

# 底部圆点导航保留但改细
s = s.replace("background:screen===s?GOLD:'rgba(255,255,255,.25)'", "background:screen===s?GOLD:'rgba(255,255,255,.15)'")

# board 标签
s = s.replace('<div className="phone-label">主屏 · 工作中</div><AppPhone initial="home"/><div className="phone-hint">点金币暂停 · 底部圆点切页</div>',
              '<div className="phone-label">主屏 · 工作中</div><AppPhone initial="home"/><div className="phone-hint">点金额暂停 · 极简到只有数字</div>')
s = s.replace('<div className="phone-label">音效页</div><AppPhone initial="sound"/><div className="phone-hint">金币落地 / 拼多多叮咚可切换</div>',
              '<div className="phone-label">音效页</div><AppPhone initial="sound"/><div className="phone-hint">音效切换同样克制</div>')

open(p, "w", encoding="utf-8").write(s)
print("dir-2 built", len(s), "chars")
