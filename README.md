# kansatsu-mail

メールを1通送ると、公開ページとAtomフィードに載る「季節の行事ノート」。
さくらのレンタルサーバ（スタンダード）だけで動きます。

- デモ：https://subara3.sakura.ne.jp/kansatsu/ （DEMO の札の投稿は架空でイラスト。札のない写真は作者が撮ったもの）

## しくみ

1. レンタルサーバで投稿用のメールアドレスを作る
2. 届いたメールは `~/MailBox/<ユーザー名>/maildir/new` に置かれる
3. コントロールパネルのCRON（1時間ごと）で `mailfeed.py` を動かす
4. 受信箱を読んで SQLite にため、`index.html`・`atom.xml`・`img/` を書き出す

Python 3.8 の標準ライブラリだけで動きます（pip もコンパイルも不要）。

## メールの書き方

- 件名：行事の名前（例「町内会の餅つき」）＋ 設定した合言葉
- 本文の1行目：場所
- 本文の2行目から：メモ
- 添付：JPEG か PNG（位置情報などのメタデータは消して公開。向きの情報だけ残す）

## 置き方

```
~/kansatsu/
  mailfeed.py
  template.html
  config.json        ← config.example.json をもとに作る（公開フォルダの外に置く）
  data/              ← SQLite とログ
~/www/kansatsu/      ← 書き出し先（公開）
```

コントロールパネル「スクリプト設定 > CRON設定」に登録するコマンド：

```
cd /home/<ユーザー名>/kansatsu && /usr/local/bin/python3 mailfeed.py config.json >> data/cron.log 2>&1
```

実行間隔は1時間以上にしてください（コントロールパネルの注意書きによる）。

## 安全のために

- 差出人の許可リストと、件名の合言葉の両方がそろったメールだけ載せる（From は偽れるため）
- 署名と引用は落とす
- 画像は JPEG/PNG だけ、Exif・XMP・IPTC・コメントを除去（向きだけ残す）
- 設定とデータベースは公開フォルダの外

## ライセンス

MIT
