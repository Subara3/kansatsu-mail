```html-embed
<div class="fig">
  <div class="row">
    <div class="box"><b>スマホ</b><small>件名＝見たもの＋合言葉<br>本文＝場所とメモ、写真を添付</small></div>
    <div class="arr"><span>メール1通</span></div>
    <div class="box sk"><b>投稿用のメールアドレス</b><small>レンタルサーバのメール</small></div>
    <div class="arr"><span></span></div>
    <div class="box sk"><b>受信箱</b><small>~/MailBox/…/maildir/new<br>1通＝1ファイル</small></div>
  </div>
  <div class="down"><span>コントロールパネルのCRON（毎時7分）</span></div>
  <div class="row">
    <div class="box sk wide"><b>mailfeed.py</b><small>Python 3.8・標準ライブラリだけ</small>
      <ul><li>差出人と合言葉を確かめる</li><li>署名・引用を落とす</li><li>写真の位置情報を消す（向きだけ残す）</li></ul></div>
    <div class="arr"><span></span></div>
    <div class="box sk"><b>SQLite</b><small>投稿と、読んだメール</small></div>
  </div>
  <div class="down"><span>書き出し（一時ファイル→入れ替え）</span></div>
  <div class="row">
    <div class="box sk"><b>~/www/kansatsu/</b><small>index.html・atom.xml・img/</small></div>
    <div class="arr"><span>https</span></div>
    <div class="box"><b>読む人</b><small>ブラウザ・RSSリーダー</small></div>
  </div>
</div>
<style>
:root{--bg:#fff;--fg:#222;--sub:#666;--line:#bbb;--box:#f5f5f5;--acc:#2f6f8f;--sk:#fff3f6}
[data-theme="dark"]{--bg:#1e1e1e;--fg:#eee;--sub:#aaa;--line:#666;--box:#2a2a2a;--acc:#7fb7d2;--sk:#3a2a30}
body{margin:0;background:var(--bg);color:var(--fg);font-family:-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif}
.fig{padding:14px 16px}
.row{display:flex;align-items:center}
.box{background:var(--box);border:1px solid var(--line);border-radius:6px;padding:8px 10px;text-align:center;min-width:96px}
.sk{background:var(--sk)}
.box b{display:block;font-size:14px}
.box small{display:block;font-size:12px;color:var(--sub);margin-top:2px;line-height:1.4}
.box ul{margin:6px 0 0;padding-left:1.1em;text-align:left;font-size:12px;line-height:1.5}
.wide{flex:1.4}
.arr{flex:1;min-width:50px;position:relative;height:46px}
.arr::before{content:"";position:absolute;left:4px;right:10px;top:50%;border-top:2px solid var(--acc)}
.arr::after{content:"";position:absolute;right:4px;top:calc(50% - 5px);border:5px solid transparent;border-left:7px solid var(--acc)}
.arr span{position:absolute;left:0;right:0;bottom:calc(50% + 4px);font-size:10.5px;color:var(--sub);text-align:center}
.down{height:34px;position:relative}
.down::before{content:"";position:absolute;left:50%;top:2px;bottom:8px;border-left:2px solid var(--acc)}
.down::after{content:"";position:absolute;left:calc(50% - 4px);bottom:0;border:5px solid transparent;border-top:7px solid var(--acc)}
.down span{position:absolute;left:calc(50% + 10px);top:8px;font-size:11px;color:var(--sub)}
@media (max-width:640px){
  .fig{padding:10px 12px}
  .box{padding:5px 8px;min-width:0}
  .row{flex-direction:column;align-items:stretch}
  .row .arr{flex:none;height:28px;min-width:0}
  .row .arr::before{left:50%;right:auto;top:2px;bottom:9px;border-top:none;border-left:2px solid var(--acc)}
  .row .arr::after{left:calc(50% - 4px);right:auto;top:auto;bottom:2px;border:5px solid transparent;border-top:7px solid var(--acc)}
  .row .arr span{left:calc(50% + 10px);right:auto;bottom:auto;top:1px;text-align:left}
}
</style>
```
