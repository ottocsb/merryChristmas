"""按已保存的抽取结果制作竖屏视频，渲染本身不会重新抽取。"""
import json
import math
import random
import re
import subprocess
import sys
from functools import cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from draw import MODES, roster

W, H, FPS = 1080, 1920, 30
GOLD, PAPER, RED, INK = "#ffce73", "#fff1cf", "#ac2425", "#123e32"
SONG, BOLD, ROMAN = "STZHONGS.TTF", "msyhbd.ttc", "georgiab.ttf"


@cache
def font(name, size):
    return ImageFont.truetype("C:/Windows/Fonts/" + name, size)


def label(d, x, y, text, size, color=PAPER, face=BOLD, anchor="mm", width=1000, stroke=0):
    while font(face, size).getlength(text) > width:
        size -= 1
    d.text((x, y), text, color, font(face, size), anchor=anchor, stroke_width=stroke)


def message(d, x, y, text, size, width, centered=False):
    # 分开排印彩色表情与中文。Windows 的基础排版不组合肤色或 ZWJ 字符。
    text = text.replace("🧑‍🎄", "🎅").replace("💆🏻‍♀️", "💆").replace("🏻", "")
    runs = [(part, "seguiemj.ttf" if ord(part[0]) > 0xffff else "msyhbd.ttc")
            for part in re.findall(r"[\U00010000-\U0010ffff]+|[\u0000-\uffff]+", text)]
    while True:
        pieces = [(part, font(face, size)) for part, face in runs]
        length = sum(f.getlength(part) for part, f in pieces)
        if length <= width or size <= 12:
            break
        size -= 1
    if centered:
        x -= length / 2
    for part, f in pieces:
        d.text((x, y), part, INK, f, anchor="lm", embedded_color=True)
        x += f.getlength(part)


def star(d, x, y, r, color=GOLD, n=4, angle=0):
    pts = []
    for i in range(2*n):
        a = angle + math.pi * i/n
        length = r if i%2 == 0 else r * (.26 if n==4 else .48)
        pts.append((x+math.sin(a)*length, y-math.cos(a)*length))
    d.polygon(pts, color)


def header(scene, result):
    d = ImageDraw.Draw(scene)
    label(d, 540, 106, "Merry Christmas", 66, GOLD, "FRSCRIPT.TTF", stroke=1)
    for x in (260, 820):
        star(d, x, 221, 32)
        star(d, x+30, 187, 10)
    label(d, 540, 226, "幸 运 诞", 120, PAPER, SONG, stroke=3)
    d.polygon([(150,320),(930,320),(905,354),(930,389),(150,389),(175,354)], "#b42124")
    title = "ChatGPT Plus  ·  圣诞抽奖" + ("演示" if result["mode"]=="demo" else "")
    label(d, 540, 352, title, 39)
    label(d, 540, 443, f'{result["participants"]} 位参与者    /    {result["replies"]} 条留言    /    东八区 {MODES[result["mode"]][0]} 前', 30)


def sheet(group, page, total):
    layer = Image.new("RGBA", (W, 900))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((50, 12, 1030, 808), 24, "#001a13")
    d.rounded_rectangle((50, 0, 1030, 796), 24, PAPER, GOLD, 3)
    d.rounded_rectangle((61, 11, 1019, 785), 16, outline="#ce9c5c", width=2)
    d.line((540, 29, 540, 769), "#d3ae73", 2)
    for i, (user, _, _, text) in enumerate(group):
        x, y = 87 + (i%2)*472, 24 + (i//2)*94
        if i >= 2:
            d.line((x, y, x+433, y), "#dac397", 2)
        label(d, x, y+24, "@"+user, 27, RED, BOLD, "lm", 428)
        message(d, x, y+63, text, 32, 430)
    for i in range(total):
        x = 540+(i-(total-1)/2)*min(30,830/total)
        if i == page:
            star(d, x, 850, 15)
        else:
            d.ellipse((x-4,846,x+4,854), "#f7e3ae" if i < page else "#6a8775")
    return layer


def ticket(result):
    layer = Image.new("RGBA", (W, 870))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((57,105,1023,763), 40, "#001b14")
    d.rounded_rectangle((57,90,1023,748), 40, PAPER, GOLD, 6)
    d.rounded_rectangle((75,108,1005,730), 27, outline="#cb9544", width=3)
    for x in (57,1023):
        d.ellipse((x-37,520,x+37,594), (0,0,0,0))
    for x in range(112,974,23):
        d.line((x,557,x+11,557), "#c89c55", 3)
    for r, color in [(87, RED), (76, GOLD), (72, RED)]:
        d.ellipse((540-r,98-r,540+r,98+r), color)
    star(d, 540, 96, 55, PAPER, 5)
    for x in (167,913):
        star(d,x,231,22,"#d1983f")
        star(d,x-25,257,9,"#d1983f")
    demo = result["mode"]=="demo"
    label(d, 540, 234, "本 次 试 抽" if demo else "恭 喜 这 位 蜜", 41, RED, SONG, stroke=1)
    label(d, 540, 352, "@"+result["user"], 81, RED, BOLD, width=855)
    message(d, 540, 469, result["text"], 56, 840, True)
    label(d, 540, 636, f'No. {result["ticket"]:03d}   /   {result["participants"]}', 53, INK, ROMAN)
    label(d, 540, 815, "仅供演示  ·  21:00 截止后正式开奖" if demo else "圣诞快乐，愿你的心愿都实现！", 37, GOLD)
    return layer


def render(folder):
    users, replies = roster(folder)
    result = json.loads((folder/"result.json").read_text("utf8"))
    assert users[result["ticket"]-1] == result["user"] and len(replies)==result["replies"]
    scene = Image.open("assets/scene.png").convert("RGBA").resize((W,H), Image.Resampling.LANCZOS)
    header(scene, result)
    pages = math.ceil(len(replies)/16)
    if pages > 141:
        raise ValueError("回复数量超过可用帧数")
    sheets = [sheet(replies[i*len(replies)//pages:(i+1)*len(replies)//pages], i, pages)
              for i in range(pages)]
    winner = ticket(result)
    rng = random.Random(25)  # 仅用于雪花和礼花
    flakes = [(rng.randrange(W), rng.randrange(H), rng.uniform(1,5), rng.random()*6)
              for _ in range(240)]
    sparks = [(rng.random()*math.tau, rng.uniform(300,1450), rng.uniform(4,19),
               rng.choice([GOLD, PAPER, "#e63b29"])) for _ in range(170)]
    lights = [(20,150),(74,94),(166,82),(231,67),(289,59),(337,19),
              (766,16),(810,52),(862,83),(918,89),(973,75),(1050,229)]
    glow = Image.new("RGBA", (140,140))
    ImageDraw.Draw(glow).ellipse((45,45,95,95), "#ffb32e")
    glow = glow.filter(ImageFilter.GaussianBlur(16))
    cmd = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgba",
           "-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i","assets/christmas.wav",
           "-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p",
           "-filter_complex", "[1:a]asplit[a][b];[a]atrim=end=1.95[intro];"
           "[intro][b]acrossfade=d=0.03,atrim=end=8,afade=t=out:st=7.58:d=0.42[music]",
           "-map","0:v","-map","[music]","-c:a","aac","-b:a","192k",
           "-movflags","+faststart",str(folder/"christmas.mp4")]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for frame in range(8*FPS):
        t = frame/FPS
        canvas = scene.copy()
        d = ImageDraw.Draw(canvas)
        for i,(x,y) in enumerate(lights):
            pulse = (1+math.sin(t*5-i*1.8))/2
            if pulse > .45:
                canvas.alpha_composite(glow,(x-70,y-70))
            star(d,x,y,5+12*pulse,PAPER)
        for x,y,r,phase in flakes:
            u = (x+28*math.sin(t*1.8+phase)+16*t)%W
            v = (y+t*(50+r*26))%H
            if 55<u<1025 and 60<v<1350:
                continue
            if r>4.6:
                star(d,u,v,2*r,PAPER,4,t+phase)
            else:
                d.ellipse((u-r,v-r,u+r,v+r),PAPER)
        if frame < 148:
            page = min(frame*pages//141, pages-1)
            y = 492 + round(560*(max(0,frame-140)/8)**2)
            canvas.alpha_composite(sheets[page],(0,y))
        if frame >= 141:
            age = (frame-141)/FPS
            for a,speed,r,color in sparks:
                distance = speed * (1-math.exp(-age*1.25))
                x = 540+math.cos(a)*distance
                y = 875+math.sin(a)*distance+195*age**2
                if 0<x<W and 0<y<H:
                    star(d,x,y,r,color,4,age*5+a)
            if frame < 155:
                strength = max(0,1-abs(frame-148)/7)
                canvas = Image.blend(canvas,Image.new("RGBA",(W,H),PAPER),strength**2)
        if frame >= 148:
            age = (frame-148)/FPS
            scale = 1-.57*math.exp(-age*9)*math.cos(age*13)
            w,h = round(W*scale),round(winner.height*scale)
            layer = winner.resize((w,h),Image.Resampling.LANCZOS) if w!=W else winner
            canvas.alpha_composite(layer,((W-w)//2,920-h//2))
        proc.stdin.write(canvas.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("视频编码失败")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
