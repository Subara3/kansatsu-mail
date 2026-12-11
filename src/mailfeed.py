#!/usr/local/bin/python3
# -*- coding: utf-8 -*-
"""メールで送った観測メモを、公開ページとAtomフィードにする。

さくらのレンタルサーバ（スタンダード）のコントロールパネルのCRONから動かす前提。
Python 3.8 の標準ライブラリだけで動く（pip もコンパイルも使わない）。

    python3 mailfeed.py config.json

メールの書き方
    件名: 現象（例「初氷」）。設定の合言葉（例「#k7」）を件名のどこかに入れる
    本文: 1行目に場所、2行目から自由なメモ
    添付: JPEG か PNG の写真（位置情報などのメタデータは消してから公開する）
"""
import datetime as dt
import email
import email.policy
import email.utils
import hashlib
import html
import json
import os
import re
import sqlite3
import struct
import sys
from email.header import decode_header, make_header

try:
    import fcntl
except ImportError:  # 手元のWindowsで試すとき
    fcntl = None

JST = dt.timezone(dt.timedelta(hours=9))

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id TEXT PRIMARY KEY,          -- Message-ID のハッシュ
  received TEXT NOT NULL,       -- ISO8601（JST）
  phenomenon TEXT NOT NULL,     -- 件名（合言葉を除いたもの）
  place TEXT NOT NULL,          -- 本文の1行目
  memo TEXT NOT NULL,           -- 本文の2行目から
  images TEXT NOT NULL          -- 公開した画像の [{"file":..}] のJSON
);
CREATE INDEX IF NOT EXISTS items_received ON items(received);
CREATE TABLE IF NOT EXISTS seen (filename TEXT PRIMARY KEY, result TEXT NOT NULL);
"""


def log(msg):
    now = dt.datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S")
    print("[{}] {}".format(now, msg), flush=True)


# ---- メールを読む --------------------------------------------------------

def header_text(value):
    if value is None:
        return ""
    try:
        return str(make_header(decode_header(str(value))))
    except Exception:
        return str(value)


def body_text(msg):
    """text/plain を優先して本文を取り出す。無ければ text/html からタグを除く。"""
    plain, htmlpart = None, None
    for part in msg.walk():
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        ctype = part.get_content_type()
        if not ctype.startswith("text/"):
            continue
        try:
            text = part.get_content()
        except Exception:
            raw = part.get_payload(decode=True) or b""
            text = raw.decode(part.get_content_charset() or "iso-2022-jp", "replace")
        if ctype == "text/plain" and plain is None:
            plain = text
        elif ctype == "text/html" and htmlpart is None:
            htmlpart = text
    if plain is not None:
        return plain
    if htmlpart is not None:
        t = re.sub(r"(?is)<(script|style).*?</\1>", "", htmlpart)
        t = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", t)
        return html.unescape(re.sub(r"<[^>]+>", "", t))
    return ""


def received_at(msg, path):
    d = msg.get("Date")
    if d:
        try:
            t = email.utils.parsedate_to_datetime(str(d))
            if t.tzinfo is None:
                t = t.replace(tzinfo=JST)
            return t.astimezone(JST)
        except Exception:
            pass
    return dt.datetime.fromtimestamp(os.path.getmtime(path), JST)


def clean_body(text):
    """携帯の署名や引用を落として、1行目（場所）と残り（メモ）に分ける。"""
    lines = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.strip() in ("--", "-- ") or line.startswith(">"):
            break
        if re.match(r"^(iPhoneから送信|Sent from my|Android.*から送信)", line.strip()):
            break
        lines.append(line.rstrip())
    while lines and not lines[0].strip():
        lines.pop(0)
    place = lines[0].strip() if lines else ""
    memo = "\n".join(lines[1:]).strip()
    memo = re.sub(r"\n{3,}", "\n\n", memo)
    return place[:80], memo[:2000]


# ---- 写真のメタデータを消す（標準ライブラリだけで） -------------------------

def jpeg_orientation(app1):
    """APP1(Exif)から Orientation(0x0112) を読む。無ければ 1。"""
    if not app1.startswith(b"Exif\0\0"):
        return 1
    t = app1[6:]
    if len(t) < 8:
        return 1
    end = "<" if t[:2] == b"II" else ">"
    try:
        off = struct.unpack(end + "I", t[4:8])[0]
        n = struct.unpack(end + "H", t[off:off + 2])[0]
        for i in range(n):
            e = off + 2 + i * 12
            tag, typ, cnt = struct.unpack(end + "HHI", t[e:e + 8])
            if tag == 0x0112:
                return struct.unpack(end + "H", t[e + 8:e + 10])[0]
    except struct.error:
        pass
    return 1


def strip_jpeg(data):
    """JPEG から APP1(Exif/XMP)・APP13(IPTC)・コメントを抜く。画素は触らない。

    Exif を消すと向きの情報も消えるので、向きは先に読んで返す。
    """
    if data[:2] != b"\xff\xd8":
        raise ValueError("JPEGではない")
    out, i, orient = [data[:2]], 2, 1
    while i < len(data):
        if data[i] != 0xFF:
            raise ValueError("JPEGのマーカーが読めない")
        marker = data[i + 1]
        if marker == 0xDA:                      # SOS から後ろは画像の本体
            out.append(data[i:])
            break
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            out.append(data[i:i + 2])
            i += 2
            continue
        seglen = struct.unpack(">H", data[i + 2:i + 4])[0]
        seg = data[i:i + 2 + seglen]
        if marker == 0xE1 and seg[4:10] == b"Exif\x00\x00":
            orient = jpeg_orientation(seg[4:])
        drop = marker == 0xFE or (0xE1 <= marker <= 0xEF and marker not in (0xE2, 0xEE))
        if not drop:                             # APP0(JFIF)・APP2(色の情報)・APP14(Adobe)・量子化表などは残す
            out.append(seg)                      # APP1(Exif/XMP)・APP13(IPTC)・コメントなどは捨てる
        i += 2 + seglen
    if orient != 1:
        # 位置情報などは捨てても、向きだけは残す（ブラウザが正しい向きで表示できるように）。
        # 中身が「向き」1項目だけの、いちばん小さい Exif を作って SOI の直後に入れる。
        tiff = b"MM\x00\x2a\x00\x00\x00\x08" + struct.pack(">H", 1) + \
            struct.pack(">HHIHH", 0x0112, 3, 1, orient, 0) + b"\x00\x00\x00\x00"
        app1 = b"Exif\x00\x00" + tiff
        pos = 2 if len(out) > 1 and out[1][:2] == b"\xff\xe0" else 1   # JFIF(APP0) があればその後ろ
        out.insert(pos, b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1)
    return b"".join(out), orient


def strip_png(data):
    """PNG から eXIf と文字のチャンク（tEXt/iTXt/zTXt）、時刻（tIME）を抜く。"""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("PNGではない")
    out, i = [data[:8]], 8
    while i < len(data):
        n = struct.unpack(">I", data[i:i + 4])[0]
        kind = data[i + 4:i + 8]
        chunk = data[i:i + 12 + n]
        if kind not in (b"eXIf", b"tEXt", b"iTXt", b"zTXt", b"tIME"):
            out.append(chunk)
        i += 12 + n
        if kind == b"IEND":
            break
    return b"".join(out), 1


def save_images(msg, iid, img_dir, max_bytes):
    saved = []
    for part in msg.walk():
        if part.is_multipart():
            continue
        data = part.get_payload(decode=True)
        if not data:
            continue
        if data[:2] == b"\xff\xd8":
            strip, ext = strip_jpeg, ".jpg"
        elif data[:8] == b"\x89PNG\r\n\x1a\n":
            strip, ext = strip_png, ".png"
        else:
            if part.get_content_maintype() == "image":
                log("{}: 画像 {} は JPEG/PNG ではないので載せない".format(iid, part.get_content_type()))
            continue
        if len(data) > max_bytes:
            log("{}: 画像が大きすぎるので載せない（{} バイト）".format(iid, len(data)))
            continue
        try:
            clean, orient = strip(data)
        except (ValueError, struct.error) as e:
            log("{}: 画像を読めない（{}）".format(iid, e))
            continue
        name = "{}-{}{}".format(iid, len(saved) + 1, ext)
        write_atomic(os.path.join(img_dir, name), clean, binary=True)
        saved.append({"file": name})
    return saved


# ---- 受信箱を見る --------------------------------------------------------

def check_sender(msg, cfg):
    sender = email.utils.parseaddr(header_text(msg.get("From")))[1].lower()
    if sender not in [a.lower() for a in cfg["allow_from"]]:
        return "差出人 {} は許可リストに無い".format(sender)
    # From は偽れるので、件名の合言葉も確かめる
    if cfg.get("secret_tag") and cfg["secret_tag"] not in header_text(msg.get("Subject")):
        return "合言葉が無い"
    return None


def read_new_mail(con, cfg, out):
    maildir = os.path.expanduser(cfg["maildir"])
    img_dir = os.path.join(out, "img")
    os.makedirs(img_dir, exist_ok=True)
    added = 0
    for sub in ("new", "cur"):
        d = os.path.join(maildir, sub)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            key = name.split(":")[0]           # cur に移るとフラグが付くので、その前の部分で見る
            if con.execute("SELECT 1 FROM seen WHERE filename=?", (key,)).fetchone():
                continue
            path = os.path.join(d, name)
            with open(path, "rb") as f:
                msg = email.message_from_binary_file(f, policy=email.policy.default)
            why = check_sender(msg, cfg)
            if why:
                con.execute("INSERT OR IGNORE INTO seen VALUES (?,?)", (key, "skip: " + why))
                log("skip {}: {}".format(key[:20], why))
                continue
            subject = header_text(msg.get("Subject"))
            if cfg.get("secret_tag"):
                subject = subject.replace(cfg["secret_tag"], "")
            subject = re.sub(r"\s+", " ", subject).strip()[:60] or "（件名なし）"
            place, memo = clean_body(body_text(msg))
            mid = header_text(msg.get("Message-ID")).strip() or key
            iid = hashlib.sha1(mid.encode("utf-8")).hexdigest()[:12]
            images = save_images(msg, iid, img_dir, cfg.get("max_image_bytes", 8 * 1024 * 1024))
            con.execute("INSERT OR IGNORE INTO items VALUES (?,?,?,?,?,?)",
                        (iid, received_at(msg, path).isoformat(), subject, place, memo,
                         json.dumps(images)))
            con.execute("INSERT OR IGNORE INTO seen VALUES (?,?)", (key, "ok " + iid))
            added += 1
    con.commit()
    return added


# ---- 書き出す --------------------------------------------------------------

def write_atomic(path, data, binary=False):
    tmp = path + ".tmp"
    with open(tmp, "wb" if binary else "w", **({} if binary else {"encoding": "utf-8"})) as f:
        f.write(data)
    os.replace(tmp, path)


def all_items(con, limit):
    return con.execute("SELECT id, received, phenomenon, place, memo, images FROM items "
                       "ORDER BY received DESC LIMIT ?", (limit,)).fetchall()


def atom(cfg, items):
    e = html.escape
    base = cfg["site_url"].rstrip("/") + "/"
    updated = items[0][1] if items else dt.datetime.now(JST).isoformat()
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<feed xmlns="http://www.w3.org/2005/Atom">',
           "<title>{}</title>".format(e(cfg["title"])),
           '<link rel="self" href="{}atom.xml"/>'.format(e(base)),
           '<link href="{}"/>'.format(e(base)),
           "<id>{}atom.xml</id>".format(e(base)),
           "<updated>{}</updated>".format(updated),
           "<author><name>{}</name></author>".format(e(cfg["author"]))]
    for iid, received, phen, place, memo, images in items[:50]:
        text = "{}\n{}".format(place, memo).strip()
        out += ["<entry>",
                "<title>{}（{}）</title>".format(e(phen), e(place)),
                '<link href="{}#i{}"/>'.format(e(base), iid),
                "<id>tag:{},{}:{}</id>".format(e(cfg["tag_domain"]), received[:10], iid),
                "<updated>{}</updated>".format(received),
                '<summary type="text">{}</summary>'.format(e(text)),
                "</entry>"]
    out.append("</feed>")
    return "\n".join(out) + "\n"


WEEK = "月火水木金土日"


def page(cfg, items, now):
    e = html.escape
    marker = cfg.get("badge_marker", "")          # 本文にこの文字があれば、消して札（バッジ）にする
    label = cfg.get("badge_label", "")
    counts = {}
    for it in items:
        counts[it[2]] = counts.get(it[2], 0) + 1
    chips = "".join('<li><button type="button" data-p="{0}" aria-pressed="false">{0}<b>{1}</b></button></li>'.format(e(k), v)
                    for k, v in sorted(counts.items(), key=lambda x: (-x[1], x[0])))
    parts, day = [], None
    for n, (iid, received, phen, place, memo, images) in enumerate(items):
        no = len(items) - n                       # 古いほうから数えた通し番号
        d = received[:10]
        if d != day:
            if day is not None:
                parts.append("</div></section>")
            dd = dt.datetime.strptime(d, "%Y-%m-%d")
            parts.append('<section class="day"><h2><b>{md}</b><span>{y} · {w}</span></h2><div class="cards">'.format(
                md=dd.strftime("%m.%d"), y=dd.year, w=WEEK[dd.weekday()]))
            day = d
        badge = ""
        if marker and marker in memo:
            memo = memo.replace(marker, "").strip()
            badge = '<span class="badge">{}</span>'.format(e(label or marker))
        ims = json.loads(images)
        fig = ""
        if ims:
            fig = '<figure class="ph"><img src="img/{f}" alt="{a}" loading="lazy">{b}</figure>'.format(
                f=e(ims[0]["file"]), a=e("{}の写真".format(phen)), b=badge)
            badge = ""
        parts.append(
            '<article class="card" id="i{id}" data-p="{p}">{fig}<div class="txt">{b}'
            '<p class="when"><time datetime="{iso}">{t}</time><span>No.{no:03d}</span></p>'
            '<h3>{p}</h3><p class="place">{pl}</p>{m}</div></article>'.format(
                id=iid, no=no, p=e(phen), fig=fig, b=badge, iso=e(received), t=received[11:16], pl=e(place),
                m='<p class="memo">{}</p>'.format(e(memo).replace("\n", "<br>")) if memo else ""))
    if day is not None:
        parts.append("</div></section>")
    if not parts:
        parts.append('<p class="empty">まだ投稿がありません。</p>')
    tpl_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html")
    with open(tpl_path, encoding="utf-8") as f:
        tpl = f.read()
    return (tpl.replace("{{title}}", e(cfg["title"]))
               .replace("{{lead_text}}", e(re.sub(r"<[^>]+>", "", cfg["lead"])))
               .replace("{{lead}}", cfg["lead"])
               .replace("{{notice}}", cfg.get("notice", ""))
               .replace("{{howto}}", cfg.get("howto", ""))
               .replace("{{now}}", now)
               .replace("{{count}}", str(len(items)))
               .replace("{{chips}}", chips)
               .replace("{{body}}", "\n".join(parts))
               .replace("{{footer}}", cfg["footer"]))


def build(con, cfg, out):
    now = dt.datetime.now(JST).strftime("%Y-%m-%d %H:%M")
    items = all_items(con, cfg.get("page_limit", 500))
    write_atomic(os.path.join(out, "index.html"), page(cfg, items, now))
    write_atomic(os.path.join(out, "atom.xml"), atom(cfg, items))
    status = {"updated": now, "posts": len(items),
              "skipped": con.execute("SELECT COUNT(*) FROM seen WHERE result LIKE 'skip%'").fetchone()[0]}
    write_atomic(os.path.join(out, "status.json"), json.dumps(status, ensure_ascii=False))


def main():
    cfg_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "config.json")
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    out = os.path.expanduser(cfg["out_dir"])
    os.makedirs(out, exist_ok=True)
    db = os.path.expanduser(cfg["db"])
    os.makedirs(os.path.dirname(db) or ".", exist_ok=True)
    lock = open(db + ".lock", "w")              # CRON が重なって2つ同時に動かないように
    try:
        if fcntl:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log("前の回がまだ動いているので終了")
        return
    con = sqlite3.connect(db)
    con.executescript(SCHEMA)
    added = read_new_mail(con, cfg, out)
    if added or not os.path.exists(os.path.join(out, "index.html")) or "--build" in sys.argv:
        build(con, cfg, out)
    log("新しい投稿 {} 件".format(added))


if __name__ == "__main__":
    main()
