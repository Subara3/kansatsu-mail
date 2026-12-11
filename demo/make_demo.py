"""デモ投稿の画像（イラスト）と投稿の一覧を作る。

画像には、わざと位置情報(GPS)・機種名・撮影日時を Exif で入れておく。
公開ページの画像からそれが消えていることを確かめるため。
"""
import json, os, random
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "C:/Windows/Fonts/YuGothB.ttc"

POSTS = [  # 実在の催しの名前は使わない、ありふれた冬の行事（すべて架空）
  ("冬至のゆず湯", "札幌市内の銭湯", "湯船にゆずがぷかぷか浮いていた。入口に「本日ゆず湯」の札。", "yuzu"),
  ("門松づくり", "札幌市内の神社", "氏子さんたちが竹を斜めに切りそろえていた。", "kadomatsu"),
  ("町内会の餅つき", "札幌市内の町内会館", "臼と杵で3臼。つきたてにきなこと大根おろし。", "mochi"),
  ("年越しの鐘", "札幌市内のお寺", "並んだ人が順番に1回ずつついていた。", "bell"),
  ("初詣", "札幌市内の神社", "参道に屋台が並んで、甘酒の湯気が立っていた。", "hatsumode"),
  ("七草がゆ", "札幌市内の食堂", "店先に「七草がゆあります」の貼り紙。", "nanakusa"),
  ("鏡開き", "札幌市内の町内会館", "割った鏡餅で、おしるこがふるまわれた。", "kagami"),
  ("どんど焼き", "札幌市内の神社", "しめ飾りを燃やす火。お団子を焼く人もいた。", "dondo"),
  ("子ども会の雪像づくり", "札幌市内の公園", "雪を固めて、すべり台を作っていた。", "snowslide"),
  ("氷のキャンドル", "札幌市内の商店街", "バケツで凍らせた氷の器に、ろうそくが並んでいた。", "candle"),
  ("歩くスキーの会", "札幌市内の河川敷", "圧雪したコースを10人ほどが歩いていた。", "xc"),
  ("冬の朝市", "札幌市内の市場", "湯気の立つ汁物の屋台に行列。", "market"),
  ("スケートリンク開き", "札幌市内の公園", "水をまいて凍らせたリンクが、今日から使えるようになった。", "rink"),
  ("雪合戦大会", "札幌市内の公園", "雪のとりでを挟んで、5人ずつのチーム戦。", "yukigassen"),
  ("かまくら", "札幌市内の公園", "子ども会が作ったかまくら。中に小さなろうそく。", "kamakura"),
  ("節分の豆まき", "札幌市内の神社", "北海道らしく、まくのは殻つきの落花生。", "setsubun"),
  ("雪中運動会", "札幌市内の小学校", "雪の上で綱引きとそりリレー。", "undokai"),
  ("ワカサギ釣り", "道内の湖", "氷に穴をあけて、テントの中で糸を垂らしていた。", "wakasagi"),
  ("そり遊びの日", "札幌市内の公園", "坂の下に、そりの順番待ちの列。", "sori"),
  ("冬の花火", "札幌市内の公園", "雪の上で見る花火。音が雪に吸われて少し小さい。", "hanabi"),
  ("雪灯籠", "札幌市内の住宅街", "家の前に、雪を固めた灯籠がいくつも並んでいた。", "toro"),
  ("寒稽古", "札幌市内の体育館", "朝6時から、子どもたちの元気な声。", "kangeiko"),
  ("ひな人形の展示", "札幌市内の図書館", "入口に段飾り。少し早めの展示。", "hina"),
  ("雪まつりの準備", "札幌市内の公園", "トラックが雪を運び込み始めていた。", "festival"),
]

def gps(deg):
    from fractions import Fraction
    d = int(deg); m = int((deg - d) * 60); s = ((deg - d) * 60 - m) * 60
    return (Fraction(d), Fraction(m), Fraction(round(s * 100), 100))

PALETTES = {  # 空の上→下、山の色、地面の影
    "day":   ("#9ec3da", "#e9f1f4", ["#7f9fb3", "#a9c0cd", "#cbd9e0"], "#dfe8ee"),
    "dawn":  ("#e7a98c", "#f6e3c8", ["#8a8fa8", "#adaabb", "#cfc6c9"], "#ecdfd8"),
    "dusk":  ("#4d5b86", "#e2a48f", ["#3d4766", "#5d6688", "#8a8aa6"], "#cfd3e0"),
    "night": ("#0e1a2c", "#34507a", ["#1a2a43", "#263a59", "#34507a"], "#9fb1c9"),
}
NIGHT = {"bell", "candle", "hanabi", "toro", "yuzu"}
DAWN = {"hatsumode", "market", "kangeiko", "wakasagi"}
DUSK = {"dondo", "kamakura", "festival"}


def lerp(a, b, t):
    a = tuple(int(a[i:i + 2], 16) for i in (1, 3, 5)); b = tuple(int(b[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw(kind, title, path, rotate_tag):
    S = 2; W, H = 960 * S, 720 * S
    random.seed(kind)
    mood = "night" if kind in NIGHT else "dawn" if kind in DAWN else "dusk" if kind in DUSK else random.choice(["day", "day", "dawn"])
    top, bottom, hills, shade = PALETTES[mood]
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):                                   # 空のグラデーション
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, min(1, y / (H * 0.7))))
    cx, cy = random.randint(int(W * .15), int(W * .85)), random.randint(int(H * .12), int(H * .3))
    r = int(H * .07)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#f7f2e4" if mood == "night" else "#fff6e6")
    base = H * 0.62
    for k, col in enumerate(hills):                      # 奥から手前へ、雪をかぶった山
        pts = [(0, H)]; x = -W * .1
        while x < W * 1.1:
            pts.append((x, base - random.uniform(.05, .28 - k * .06) * H + k * H * .05))
            x += random.uniform(W * .12, W * .3)
        pts.append((W, H))
        d.polygon(pts, fill=col)
        for (x1, y1), (x2, y2) in zip(pts[1:-2], pts[2:-1]):
            if y1 < y2 and y2 - y1 > H * .05:          # 尾根の左上に雪
                d.polygon([(x1, y1), (x1 + (x2 - x1) * .35, y1 + (y2 - y1) * .35), (x1 - (x2 - x1) * .15, y1 + (y2 - y1) * .3)], fill="#f4f7f8")
    gy = H * 0.74                                        # 雪の地面
    d.rectangle((0, gy, W, H), fill="#f6f8f9")
    d.polygon([(0, gy), (W * .4, gy + H * .05), (W, gy - H * .01), (W, gy + H * .08), (0, gy + H * .1)], fill=shade)
    trees = sorted((random.uniform(0, W), random.uniform(gy - H * .02, gy + H * .14)) for _ in range(random.randint(4, 9)))
    for tx, ty in sorted(trees, key=lambda t: t[1]):     # 針葉樹
        h = random.uniform(.16, .3) * H * (0.7 + (ty - gy) / H * 2)
        w = h * .42; col = "#1f3a3d" if mood != "night" else "#0b1522"
        for j in range(3):
            y0 = ty - h + j * h * .26
            d.polygon([(tx, y0), (tx - w * (.45 + j * .2), y0 + h * .42), (tx + w * (.45 + j * .2), y0 + h * .42)], fill=col)
            d.polygon([(tx, y0), (tx - w * (.2 + j * .1), y0 + h * .16), (tx + w * (.2 + j * .1), y0 + h * .16)], fill="#eef3f4")
        d.rectangle((tx - w * .05, ty - h * .1, tx + w * .05, ty), fill="#3b2f2a")
    for k in range(random.randint(1, 3)):                # 行事ののぼり
        px = random.uniform(W * .08, W * .9); py = gy + random.uniform(0, H * .08)
        ph = H * random.uniform(.3, .42); pw = ph * .22
        col = random.choice(["#c2412d", "#2f6f8f", "#e0a43a", "#4f7a4a", "#8e3b6a"])
        d.line([(px, py), (px, py - ph)], fill="#6b5b4b", width=4 * S)
        d.line([(px, py - ph), (px + pw * 1.1, py - ph)], fill="#6b5b4b", width=3 * S)
        d.rectangle((px + 3 * S, py - ph + 4 * S, px + pw, py - ph * .25), fill=col)
        for j in range(4):
            yy = py - ph + ph * .12 + j * ph * .14
            d.rectangle((px + pw * .3, yy, px + pw * .7, yy + ph * .08), fill="#f6f1e6")
    snow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(snow)
    for _ in range(260 if mood == "night" or kind == "blizzard" else 140):
        x, y, rr = random.uniform(0, W), random.uniform(0, H), random.uniform(2, 7) * S
        sd.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, random.randint(110, 230)))
    im = Image.alpha_composite(im.convert("RGBA"), snow)
    lab = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lab)
    f = ImageFont.truetype(FONT, 24 * S)
    text = "ILLUSTRATION｜デモ用のイラスト（写真ではありません）"
    tw = ld.textlength(text, font=f)
    ld.rounded_rectangle((28 * S, H - 74 * S, 28 * S + tw + 36 * S, H - 26 * S), radius=24 * S, fill=(20, 30, 40, 170))
    ld.text((46 * S, H - 66 * S), text, font=f, fill=(255, 255, 255, 240))
    im = Image.alpha_composite(im, lab).convert("RGB").resize((W // S, H // S), Image.LANCZOS)
    if rotate_tag:
        im = im.rotate(90, expand=True)  # 左に90度寝かせて保存し、Exif の向き=6（右に90度回して表示）で元に戻させる
    ex = Image.Exif()
    ex[0x010F] = "DemoCamera"; ex[0x0110] = "DemoPhone 15"; ex[0x0132] = "2026:12:11 07:30:00"
    ex[0x0112] = 6 if rotate_tag else 1
    lat, lon = 43.0621 + random.random() * 0.05, 141.3544 + random.random() * 0.05
    ex[0x8825] = {1: "N", 2: gps(lat), 3: "E", 4: gps(lon)}
    im.save(path, "JPEG", quality=85, exif=ex.tobytes())

queue = []
for i, (phen, place, memo, kind) in enumerate(POSTS):
    name = "demo-{:02d}-{}.jpg".format(i + 1, kind)
    draw(kind, phen, os.path.join(HERE, "img", name), rotate_tag=(kind == "kadomatsu"))
    queue.append({"subject": phen, "place": place, "memo": memo, "image": name})
json.dump(queue, open(os.path.join(HERE, "queue.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(queue), "posts")
