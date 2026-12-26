# Graphics text survey

Images are GIM (`MIG.00.1PSP`); all 207 unique ones decode and re-encode (`gim.py roundtrip`: 184 byte-identical,
23 pixel-identical). **Verified** by looking at every unique GIM (contact sheets), the four PNGs, and a boot tour.
No movies on the disc. Rebuild the sheets: unpack with `tools/enc.py`, then `gim.py scan` over the extracted
`PSP_GAME` and the unpacked folder.

Paths under `PSP_GAME/USRDIR/CDImage/data/`. "done" = English in `gfx/<name>.png`, checked by `tools/gfx.py check`.

| Image | Japanese | Action |
|---|---|---|
| `common/attention.gim` | full-screen boot notice (memory media, autosave) | done |
| `common/title.enc` #3 | START button prompt; はじめから, つづきから (normal and selected) | done |
| `common/title.enc` #3 | game logo バクマツ☆維新伝レボリューション | keep: no official English logo (D5) |
| `common/charamake.gim` | 主人公作成, 友人帳, プロフィール, 道場, 友好度, stamps ちょっと仲良し, 狩友, 心友, 印 | done |
| `common/info.gim` | 依頼達成, 済 (3 stamps), 時, 階 | done |
| `common/number.gim` | 頁 (page) | done: left blank, "1 / 2" needs no counter word |
| `common/system_window.gim` | button hints: 終了 戻る 頁切替 ウィンドウ非表示 早送り 切替 依頼を開始する 募集を取り消す 整理 参加をやめる メニュー 決定 保護/解除 1つ取り出す 個数選択 詳細切替 編集 合成 次へ 外す ウィンドウ表示/非表示 | done |
| `common/system_window.gim` | headings: 瓦版 通信部屋 寄宿舎 倉庫 職業変更 メニュー 大江戸ノ町 金庫 プロフィール よろず屋, 階; bars 体力 技 | done |
| `common/bg.gim`, `common/title.enc` #2 | shop sign and banners (新作入荷…, だんご, 質) painted into the town background | done (D5: banners) |
| `npc/face/npcname_{1,2,3,4,5,6,7,8,30,31,32,33,34}.gim` | name plates: 西郷隆盛, 桂小五郎, 沖田総司, 坂本龍馬, 近藤勇, 土方歳三, ペリー, 永倉新八, 瓦版屋, ツン, 全員, 小松帯刀, ？？？ | done |
| `quest/quest_N.enc` #4 | dungeon name, small tag and large banner: おぼろ山道, 逢魔ヶ峠, 奥深き山道 | done, in all 27 archives |
| `PSP_GAME/ICON0.PNG`, `PIC1.PNG`, `icon/icon.png`, `icon/back.png` | logo only, CERO mark | keep |

No Japanese: `chr/`, `equip/`, `effect/`, `em/`, `npc/bustup/`, `common/{cmn_bg,cmn_bg_2,face_*,item*,msg,status*,
trap_icon,yajirusi}.gim`. `NOW LOADING` is already English.

Drawn with the font, not images (verified on the hero-creation screen): field labels, values, message box.

## Redrawing

- `tools/gfx.py export` writes the originals to `work/gfx/orig/`; `tools/gfx_draw.py [name]` draws `gfx/*.png` from them
  with the labels in `tools/gfx_labels.py` and leaves old-over-new pairs in `work/gfx/pair_*.png`; `build.py` inserts
  them in the original palettes. Changing a label: edit `gfx_labels.py`, run `gfx_draw.py NAME`, commit the PNG.
- **Cut-outs.** `tools/debug/spritelog.py ISO OUT.tsv [scene..]` logs every rectangle the game takes from each picture.
  Headings and button hints come from two EBOOT tables of (u, v, w, h), 0x15175C and 0x15180C. The hint row is laid
  out from the right edge (x 475) by the table's widths, so `gfx.HEADINGS` and `gfx.HINTS` hold our own, wider cut-outs
  and `gfx.place_cutouts` writes them into the EBOOT. **Verified** in the code (0x36E04, 0x3938C) and on screen.
- ウィンドウ非表示 (64, 32) and 外す (288, 96) are in the picture but in no table and no logged scene: unused. "Fast-Forward"
  took the first one's place; "Remove" is drawn.
- **The floor card** (code at 0x4C2A8) draws the floor number right to left from x 221 (36 px a digit) and 階's
  cut-out (80, 224, 48, 32 of `info.gim`) at x 253. English reads "Floor 1": `gfx.FLOOR_CARD` widens the cut-out to 72,
  puts it first and moves the number to x 258; a stub at the number's draw call moves a two-digit floor 36 px right.
  **Verified** on screen with floors 1 and 28 (forced). The HUD badge's "Floor" sits under the number, inside the badge.
- `gfx.AREAS` lists where each original has Japanese: `gfx.py check` fails on an area left as it was, a pixel changed
  outside them, or a stroke of the original running past one (`tools/rectcover.py`).
- The boot notice's hexagon ground is an exact left-right mirror image and repeats every 240 px: hidden parts were
  copied from their twins.
