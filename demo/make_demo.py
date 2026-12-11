"""デモ投稿の画像（イラスト）と投稿の一覧を作る。

画像には、わざと位置情報(GPS)・機種名・撮影日時を Exif で入れておく。
公開ページの画像からそれが消えていることを確かめるため。
"""
import json, os, random
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "C:/Windows/Fonts/YuGothB.ttc"

POSTS = [
  ("初氷", "札幌市中央区・近所の公園", "朝、水たまりに薄い氷。靴の先でつつくとパリッと割れた。", "ice"),
  ("霜柱", "札幌市豊平区・空き地", "土が持ち上がって、1cmくらいの霜柱が並んでいた。", "frost"),
  ("つらら", "札幌市北区・アパートの軒先", "軒先に30cmくらいのつららが3本。昼に少し溶けて、夕方また伸びた。", "icicle"),
  ("シマエナガ", "札幌市南区・川沿いの林", "白い小鳥が5、6羽、枝から枝へ。鳴き声は「ジュリリ」。", "bird"),
  ("窓の霜の花", "札幌市西区・自宅の北側の窓", "外は-9℃。窓ガラスの下のほうに、羽のような模様の霜。", "window"),
  ("除雪車", "札幌市東区・市道", "夜中に除雪車の音。朝には道の両側に雪の山ができていた。", "plow"),
  ("ナナカマドの実と雪", "札幌市中央区・大通公園の近く", "赤い実の上に雪がのっていた。ヒヨドリがついばみに来る。", "berry"),
  ("けあらし", "小樽市・港", "海面から湯気のような霧が立っていた。気温は-11℃。", "steam"),
  ("つるつる路面", "札幌市中央区・横断歩道", "昼に溶けた雪が夜に凍って、横断歩道がつるつる。砂がまかれていた。", "road"),
  ("ダイヤモンドダスト", "旭川市・郊外", "朝日に空気がきらきら光った。-20℃を下回った朝。", "dust"),
  ("雪だるま", "札幌市白石区・公園", "誰かが作った雪だるま。目はナナカマドの実。", "snowman"),
  ("結氷", "札幌市中央区・池", "池の全面が凍った。カモは端の凍っていないところに集まっていた。", "pond"),
  ("雪の結晶", "札幌市北区・ベランダ", "黒い手袋に落ちた雪が、ちゃんと六角形の形をしていた。", "flake"),
  ("ハクチョウの声", "千歳市・川の上空", "朝、頭の上を「コォー、コォー」と鳴きながら南へ。", "swan"),
  ("ツララが落ちた", "札幌市中央区・ビルの角", "昼の暖かさで、軒のつららが歩道に落ちていた。注意の札が立っていた。", "icefall"),
  ("キタキツネの足跡", "札幌市南区・公園の雪原", "一直線に並んだ小さな足跡。林のほうへ続いていた。", "fox"),
  ("雪庇", "札幌市豊平区・物置の屋根", "屋根の端から雪がひさしのように張り出していた。", "cornice"),
  ("凍った洗濯物", "札幌市西区・ベランダ", "外に干したタオルが板のように固まった。", "laundry"),
  ("ロードヒーティングの湯気", "札幌市中央区・坂道", "坂道の路面だけ雪がなく、うっすら湯気が出ていた。", "heating"),
  ("ヒヨドリ", "札幌市中央区・街路樹", "ナナカマドの木に4羽。実を丸飲みしていた。", "bulbul"),
  ("初スケート", "札幌市中央区・公園の特設リンク", "リンクに水をまいて凍らせる作業をしていた。", "rink"),
  ("雪あかり", "札幌市東区・住宅街", "夜、街灯の光が雪に反射して空がほんのり明るい。", "glow"),
  ("吹きだまり", "石狩市・海沿いの道", "風で雪が道の片側に高く積もっていた。", "drift"),
  ("つぼ足", "札幌市北区・歩道", "除雪されていない歩道。靴が雪に沈んで歩きにくい。", "steps"),
  ("エゾリス", "札幌市中央区・円山公園", "冬毛でふさふさ。雪の上を跳ねるように走っていった。", "squirrel"),
  ("氷柱の中の葉", "札幌市南区・沢沿い", "沢のしぶきが凍って、葉っぱを閉じ込めていた。", "leaf"),
  ("霧氷", "札幌市南区・定山渓の近く", "木の枝が白く縁取られていた。気温は-14℃。", "rime"),
  ("雪かき初日", "札幌市白石区・家の前", "朝から30分の雪かき。重い雪だった。", "shovel"),
  ("融雪剤", "札幌市中央区・歩道橋", "歩道橋の階段に茶色い砂がまかれていた。", "sand"),
  ("カラスの水浴び", "札幌市北区・川", "凍っていない流れの端で、カラスが水浴びしていた。", "crow"),
  ("屋根の雪おろし", "岩見沢市・住宅", "屋根の上で雪おろしをする人。1m近く積もっていた。", "roof"),
  ("初日の出の下見", "小樽市・展望台", "雲が多かったが、海の向こうがうっすら赤くなった。", "sunrise"),
  ("雪の音", "札幌市西区・林の中", "しんしんと降る日は、車の音が吸い込まれて静か。", "quiet"),
  ("氷の花", "札幌市南区・凍った池の上", "氷の表面に、白い花のような霜が点々と育っていた。", "flower"),
  ("サケの遡上の跡", "札幌市南区・豊平川", "浅瀬に役目を終えたサケ。カモメが集まっていた。", "salmon"),
  ("凍結した噴水", "札幌市中央区・公園", "噴水が止められ、水たまりがそのまま凍っていた。", "fountain"),
  ("ミヤマカケス", "札幌市南区・林", "青い羽が見えた。ドングリを運んでいた。", "jay"),
  ("雪まつりの準備", "札幌市中央区・大通公園", "トラックが雪を運び込み始めていた。", "festival"),
  ("鼻毛が凍る朝", "旭川市・駅前", "-18℃。息を吸うと鼻の中がぱりぱりした。", "cold"),
  ("冬至", "札幌市中央区", "日の入りは16時過ぎ。ゆず湯にした。", "solstice"),
  ("ツグミ", "札幌市豊平区・畑", "雪の上をちょんちょん跳ねて、胸を張って止まる。", "thrush"),
  ("氷点下の虹（幻日）", "旭川市・郊外", "太陽の左右に、小さな虹のような光が出ていた。", "parhelion"),
  ("スノーダンプ", "札幌市東区・駐車場", "車の周りの雪をスノーダンプで運び出した。", "dump"),
  ("吹雪", "札幌市北区", "横から雪が吹きつけて、向かいの家が見えない時間があった。", "blizzard"),
  ("凍った川", "旭川市・忠別川", "川の両岸から氷が張り出して、真ん中だけ流れていた。", "river"),
  ("ナナカマドの実がなくなった", "札幌市中央区・街路樹", "先週まで赤かった木が、すっかり食べつくされていた。", "empty"),
  ("雪の上の影", "札幌市南区・公園", "晴れた昼、雪の上の木の影が青っぽく見えた。", "shadow"),
  ("寒の戻り", "札幌市中央区", "昨日は0℃近かったのに、今朝は-12℃。道がまたつるつる。", "back"),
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
NIGHT = {"plow", "glow", "solstice", "blizzard", "quiet"}
DAWN = {"sunrise", "steam", "dust", "cold", "parhelion", "ice", "frost"}
DUSK = {"swan", "back", "shadow", "festival", "river"}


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
    draw(kind, phen, os.path.join(HERE, "img", name), rotate_tag=(kind == "icicle"))
    queue.append({"subject": phen, "place": place, "memo": memo, "image": name})
json.dump(queue, open(os.path.join(HERE, "queue.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(queue), "posts")
