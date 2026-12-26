# Graphics text survey

Images are GIM (`MIG.00.1PSP`); all 207 unique ones decode and re-encode (`gim.py roundtrip`: 184 byte-identical,
23 pixel-identical). **Verified** by looking at every unique GIM (contact sheets), the four PNGs, and a boot tour.
No movies on the disc. Rebuild the sheets: unpack with `tools/enc.py`, then `gim.py scan` over the extracted
`PSP_GAME` and the unpacked folder.

Paths under `PSP_GAME/USRDIR/CDImage/data/`.

| Image | Japanese | Action |
|---|---|---|
| `common/attention.gim` | full-screen boot notice (memory media, autosave) | redraw |
| `common/title.enc` #3 | START button prompt; はじめから, つづきから (normal and selected) | redraw |
| `common/title.enc` #3 | game logo バクマツ☆維新伝レボリューション | keep: no official English logo (D5) |
| `common/charamake.gim` | 主人公作成, 友人帳, プロフィール, 道場, 友好度, stamps ちょっと仲良し, 狩友, 心友, 印 | redraw |
| `common/info.gim` | 依頼達成, 済 (3 stamps), 時, 階 | redraw |
| `common/number.gim` | 頁 (page) | redraw |
| `common/system_window.gim` | button hints: 終了 戻る 頁切替 ウィンドウ非表示 早送り 切替 依頼を開始する 募集を取り消す 整理 参加をやめる メニュー 決定 保護/解除 1つ取り出す 個数選択 詳細切替 編集 合成 次へ 外す ウィンドウ表示/非表示 | redraw |
| `common/system_window.gim` | headings: 瓦版 通信部屋 寄宿舎 倉庫 職業変更 メニュー 大江戸ノ町 金庫 プロフィール よろず屋, 階; bars 体力 技 | redraw |
| `common/bg.gim`, `common/title.enc` #2 | shop sign and banner (新作入荷…) painted into the town background | redraw (D5: banners) |
| `npc/face/npcname_{1,2,3,4,5,6,7,8,30,31,32,33,34}.gim` | name plates: 西郷隆盛, 桂小五郎, 沖田総司, 坂本龍馬, 近藤勇, 土方歳三, ペリー, 永倉新八, 瓦版屋, ツン, 全員, 小松帯刀, ？？？ | redraw |
| `quest/quest_N.enc` #4 | dungeon name, small tag and large banner: おぼろ山道, 逢魔ヶ峠, 奥深き山道 | redraw; write all 27 archives |
| `PSP_GAME/ICON0.PNG`, `PIC1.PNG`, `icon/icon.png`, `icon/back.png` | logo only, CERO mark | keep |

No Japanese: `chr/`, `equip/`, `effect/`, `em/`, `npc/bustup/`, `common/{cmn_bg,cmn_bg_2,face_*,item*,msg,status*,
trap_icon,yajirusi}.gim`. `NOW LOADING` is already English.

Drawn with the font, not images (verified on the hero-creation screen): field labels, values, message box.

Still to see in the emulator once the debug tool can reach it (phase 2): the town, dungeon, shop, result and
multiplayer screens, in case something there is composed at run time.
