# -*- coding: utf-8 -*-
"""精修三个方向：提字号、提对比度、修方向3遮挡。"""
import os

D = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/design-demos"

# 手机内小标签 10/11px -> 12px（用 font-size:12px 替换，仅限手机内的）
replacements = [
    ("fontSize:10,color:'#5c6b82'", "fontSize:12,color:'#8fa6c4'"),
    ("fontSize:11,color:'#5c6b82'", "fontSize:12,color:'#8fa6c4'"),
    ("fontSize:11,color:DIM", "fontSize:12,color:'#9db0cc'"),
    ("fontSize:13,color:DIM", "fontSize:14,color:'#9db0cc'"),
    ("fontSize:11,color:'#6b7f9e'", "fontSize:12,color:'#9db0cc'"),
    ("fontSize:10,color:'#6b7f9e'", "fontSize:12,color:'#9db0cc'"),
    ("fontSize:13,color:'#8fa6c4'", "fontSize:14,color:'#9db0cc'"),
]

for name in ["dir-1.html", "dir-2.html", "dir-3.html"]:
    p = os.path.join(D, name)
    s = open(p, encoding="utf-8").read()
    for old, new in replacements:
        s = s.replace(old, new)
    # 说明板正文 13px -> 14px
    s = s.replace("font-size:13px;line-height:1.75;color:#9db0cc", "font-size:14px;line-height:1.75;color:#b8c7de")
    s = s.replace("font-size:13px;color:#9db0cc", "font-size:14px;color:#b8c7de")
    s = s.replace("font-size:12px;color:#6b7f9e", "font-size:13px;color:#8fa6c4")
    open(p, "w", encoding="utf-8").write(s)
    print("polished", name, len(s))

# 方向3：仪表盘下方文字被遮挡 —— 把那行移到圆环外更下方，并加大与胶囊间距
p3 = os.path.join(D, "dir-3.html")
s = open(p3, encoding="utf-8").read()
s = s.replace(
    '<div style={{textAlign:\'center\',fontSize:12,color:\'#9db0cc\',letterSpacing:\'2px\',marginTop:-6}}>88% · 08:00 → 17:30</div>',
    '<div style={{textAlign:\'center\',fontSize:12,color:\'#9db0cc\',letterSpacing:\'2px\',marginTop:2}}>88% · 08:00 → 17:30</div>'
)
open(p3, "w", encoding="utf-8").write(s)
print("dir-3 overlap fixed")
