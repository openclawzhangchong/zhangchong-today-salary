# -*- coding: utf-8 -*-
"""把三个方向的外壳 + 共用组件组装成完整 HTML 原型。"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = open(os.path.join(HERE, "logo96.b64")).read().strip()
FRAME = open("C:/Users/Administrator/.workbuddy/skills/huashu-design/assets/android_frame.jsx", encoding="utf-8").read()

CDN = """<script src="https://unpkg.com/react@18.3.1/umd/react.development.js" integrity="sha384-hD6/rw4ppMLGNu3tX5cjIb+uRZ7UkRJ6BPkLpg4hAu/6onKUg4lLsHAs9EBPT82L" crossorigin="anonymous"></script>
<script src="https://unpkg.com/react-dom@18.3.1/umd/react-dom.development.js" integrity="sha384-u6aeetuaXnQ38mYT8rp6sbXaQe3NL9t+IBXmnYxwkUI2Hw4bsp2Wvmx4yRQF1uAm" crossorigin="anonymous"></script>
<script src="https://unpkg.com/@babel/standalone@7.29.0/babel.min.js" integrity="sha384-m08KidiNqLdpJqLq95G/LEi8Qvjl/xUYll3QILypMoQ65QorJ9Lvtp2RXYGBFj1y" crossorigin="anonymous"></script>"""

HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>%s · 今日薪资 Android UI 改版方向</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:%s;color:%s;min-height:100vh}
  .board{padding:48px;min-height:100vh}
  .board-head{display:flex;align-items:center;gap:16px;margin-bottom:8px}
  .board-logo{width:52px;height:52px}
  .board-title{font-size:26px;font-weight:700;color:%s}
  .board-sub{font-size:14px;color:%s;margin-top:2px}
  .board-note{font-size:13px;color:%s;max-width:700px;line-height:1.7;margin-top:18px;padding:14px 18px;border-left:3px solid %s;background:%s;border-radius:0 8px 8px 0}
  .phones{display:flex;gap:36px;align-items:flex-start;margin-top:40px;flex-wrap:wrap}
  .phone-item{display:flex;flex-direction:column;align-items:center;gap:12px}
  .phone-label{font-size:13px;color:%s;letter-spacing:1px}
  .hint{font-size:12px;color:%s;margin-top:6px;text-align:center}
</style>
%s
</head>
<body>
<div class="board" id="root"></div>
"""


def head(title, bg, text, accent, sub, note, note_bg, label, hint, extra_css=""):
    return HEAD % (title, bg, text, accent, sub, note, accent, note_bg, label, hint, extra_css)


def wrap(script, out):
    html = script
    with open(os.path.join(HERE, out), "w", encoding="utf-8") as f:
        f.write(html)
    print("built", out, len(html), "chars")
