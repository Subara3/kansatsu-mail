#!/usr/local/bin/python3
# -*- coding: utf-8 -*-
"""デモ投稿を1通（または --count 通）、本物のメールとして送る。

サーバーでは /usr/sbin/sendmail に渡すので、普通のメールと同じ道を通って受信箱に届く。
送った位置は state ファイルに残し、同じ投稿は二度送らない。

    python3 send_demo.py demo.json [--count N] [--maildir DIR(手元の試験用)]
"""
import json, os, subprocess, sys, time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from email.header import Header
from email.utils import formatdate, make_msgid


def main():
    cfg = json.load(open(sys.argv[1], encoding="utf-8"))
    here = os.path.dirname(os.path.abspath(sys.argv[1]))
    count = int(sys.argv[sys.argv.index("--count") + 1]) if "--count" in sys.argv else 1
    maildir = sys.argv[sys.argv.index("--maildir") + 1] if "--maildir" in sys.argv else None
    queue = json.load(open(os.path.join(here, cfg["queue"]), encoding="utf-8"))
    state_path = os.path.expanduser(cfg["state"])
    pos = int(open(state_path).read()) if os.path.exists(state_path) else 0
    for _ in range(count):
        if pos >= len(queue):
            print("デモ投稿はすべて送った"); break
        p = queue[pos]
        m = MIMEMultipart()
        m["Subject"] = Header("{} {}".format(p["subject"], cfg["secret_tag"]), "utf-8")
        m["From"] = cfg["from"]; m["To"] = cfg["to"]
        m["Date"] = formatdate(localtime=True); m["Message-ID"] = make_msgid(domain=cfg["from"].split("@")[1])
        mark = "\n\n（デモ投稿）" if p.get("demo", True) else ""   # 本物の写真の投稿には付けない
        m.attach(MIMEText("{}\n{}{}\n-- \n{}".format(p["place"], p["memo"], mark, cfg["signature"]), "plain", "utf-8"))
        img = open(os.path.join(here, p.get("dir", "img"), p["image"]), "rb").read()
        part = MIMEImage(img, "jpeg"); part.add_header("Content-Disposition", "attachment", filename=p["image"])
        m.attach(part)
        raw = m.as_bytes()
        if maildir:
            open(os.path.join(maildir, "new", "%d.demo%d" % (time.time() * 1e6, pos)), "wb").write(raw)
        else:
            subprocess.run(["/usr/sbin/sendmail", "-t", "-i"], input=raw, check=True)
        print("送った:", p["subject"])
        pos += 1
        with open(state_path, "w") as f:
            f.write(str(pos))


if __name__ == "__main__":
    main()
