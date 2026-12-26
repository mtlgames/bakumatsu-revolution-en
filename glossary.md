# Glossary - Bakumatsu Revolution (バクマツ☆維新伝)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.
`/` separates accepted forms. `tools/batches.py check` enforces the tables.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Ryoma-san). Name order: Western (given name first).
- Romanisation: no official English or earlier patch exists for the names (searched 2026-12-27), so Hepburn without
  macrons (Soji, Kondo).
- Credits: English.
- Register / flavour: a light comedy with modern jokes in Edo dress. Jokes, parodies and puns land in English; Japanese
  food, yokai and historical swords keep their Japanese names.
- Abbreviations: none, except HP and SP. When a full word doesn't fit, a shorter word or a wider box.

## Style rules
- Punctuation: 「」 -> "...", 『』 -> "..." (titles) or '...' inside quotes, ・・・ -> ..., ！？ -> !?, ！！！ -> !!!,
  ～ at a line's end -> stretched vowel or "~" dropped, ♪ stays ♪ (the game's font draws it), （） -> (...).
- Dialogue box: 3 lines, 252 px each, the last one 236. Break lines with `[n]` at a phrase end.
- Colour codes `@3r...@1r` mark a key term: keep them around the same term.
- Dungeon messages: a name comes first, then the fragment, which starts with a space (" attacks!").
- Weapon and charm names are puns in Japanese (a common saying spelled in weapon kanji). The English name is a pun on
  the same saying where one exists; the description's kana reading line is dropped and its room used.
- Okita's sex is never said (he/she avoided); Hijikata and Saigo are women; Katsura is "Mama".
- Voices per character: docs/style-reference.md.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 沖田 | Okita | | Soji Okita on the name plate; a sweets-mad child | Ōkita |
| 土方 | Hijikata | | Toshizo Hijikata | Hijitaka |
| 近藤 | Kondo | | Isami Kondo | Kondou |
| 西郷 | Saigo | | Takamori Saigo | Saigou |
| 桂 | Katsura | | Kogoro Katsura; 桂ママ is Mama Katsura | |
| 桂ママ | Mama Katsura | | | |
| ママ | Mama | | Ryoma's word for Katsura, as in a hostess bar | |
| 龍馬 / りょうま | Ryoma | | Ryoma Sakamoto | Ryouma |
| ペリー | Perry | | the commodore as a heart-throb | |
| ツン | Tsun | | Saigo's dog | |
| ツンちゃん | Tsun-chan | | | |
| ひーちゃん | Hii-chan | | Okita's name for Hijikata | |
| タケチ | Takechi | | Zuizan Takechi | |
| イゾー | Izo | | Izo Okada | |
| 瓦版屋 | Newsman | | name plate; runs the newsstand | |
| 新鮮組 | Freshengumi | | 新撰組 (Shinsengumi) spelled "fresh": Shinsen + fresh; the item 新鮮グミ is Freshen Gummies | Shinsengumi |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 逢魔ヶ峠 | Witching Pass | | 逢魔が時, the witching hour, as a mountain pass | |
| おぼろ山道 | Misty Mountain Path | | | |
| 奥深き山道 / 奥深き | Deep Mountain Path | | | |
| 大江戸ノ町 | Great Edo Town | | graphic | |
| 寄宿舎 | Lodgings | | | |
| 瓦版 | Newsstand | | where quests are taken | |
| よろず屋 | General Store | | | |
| 道場 | Dojo | | | |
| 倉庫 | Storage | | | |
| 金庫 | Vault | | | |
| 宅配箱 | Parcel Box | | downloaded items arrive here | |
| 千葉道場 | Chiba Dojo | | | |
| 生麦ブリッジ | Namamugi Bridge | | Bayside Shakedown parody (Rainbow Bridge) | |
| 薩摩 | Satsuma | | Pub Satsuma | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 依頼 | quest / request / job / task / downloads | | menus: Quest | |
| 協力依頼 | Co-op Quest | | | |
| DL依頼 | Downloads | | the tab of downloaded quests | |
| 協力プレイ | Co-op Play / co-op | | | |
| 協力プレイヤー | co-op player / co-op partner | | | |
| 剣客 | Blade | | the job; its icon letter B | |
| 法僧 | Monk | | M | |
| 銃士 | Gunner | | G | |
| 体力 | HP | | | |
| 技ポイント | SP | | | |
| 力（能力値） | Power | | the stat 力; "strength" or "a hand" in prose | |
| 知恵 | Wits | | | |
| 素早さ | Speed | | | |
| 運 | Luck | | | |
| 攻撃力 | Attack | | | |
| 防御力 | Guard | | | |
| 毒 | Poison / Poisoned | | | |
| 睡眠 | Sleep / asleep | | | |
| 混乱 | Confusion | | | |
| 技封じ | Skill Seal / seal | | | |
| 雷属性 | Bolt | | elements: Fire, Ice, Bolt, Earth, Wind; "lightning" in skill prose | |
| 属性 | Element / Type | | Type is the label in the item windows | |
| 属性付与 | Imbue Element / Imbue / elemental | | the menu entry and its window title | |
| 属性玉 | Element Orb | | "Fire Element Orb" | |
| 強化玉 | Upgrade Orb | | "Sword Upgrade Orb"; 上強化玉 has a + | |
| 道具袋で合成 | From Item Bag | | under the menu entry Synthesis | |
| 倉庫で合成 | From Storage | | under the menu entry Synthesis | |
| 合成 | Synthesis / From Item Bag / From Storage / Synthesize / Synthesizing / Synthesized | | | |
| 合成素材 | synthesis material | | | |
| 強化 | Upgrade / Upgraded / Upgrades / Upgrading / improved / strengthened / enhanced / stronger | | | |
| 錆びた短剣 | Rusty Dagger | | | |
| 鉄くず | Iron Scrap / Iron Scraps | | | |
| 短剣 | Dagger | | | |
| 帰還呪符 | Return Talisman | | "Charm" is kept for the stat charms (守り) | |
| 合格お守り | Success Charm | | Saigo's, for the BKM48 audition: no school exam | Exam Charm |
| 巻物 | Scroll | | recipe scrolls | |
| 弩級 | Dreadnought | | short for 超弩級妖怪 | |
| 超弩級妖怪 | Super-Dreadnought / Super Dreadnought | | 弩級 is literally "Dreadnought class" | |
| 冒険記録 | Adventure Log | | | |
| 道具袋 | item bag / Bag | | | |
| 一言 | Note | | the profile's comment | |
| 両 | ryo | | | |
| 万石 | ×10,000 koku | | the number may be 0, so no zeros glued to it | |
| かすてぃら | Castella | | | Kasutera |
| 低糖かすてぃら | Low-Sugar Castella | | | |
| ジャーキー | Jerky | | | |
| お水のバラ道 | Primrose Path | | a hostess's handbook (お水, night-life work) | |
| 活貝臭 | Eau de Kaishu | | pun on 勝海舟, Katsu Kaishu, Ryoma's mentor, as a shellfish perfume | |
| 恋のあらい | Lovestruck Koi | | koi: love / carp | |
| スキヤキ鍋 | Sukiyaki Pot | | | |
| 金平糖 | Konpeito | | | |
| 皆伝書 | Certificate / Mastery Certificate | | Ryoma's from the Chiba Dojo | |
| 鴨南蛮 | Duck Soba | | | |
| 花魁道中着 | Oiran Kimono | | | |
| ＢＫＭ４８ | BKM48 | | AKB48 parody | |
| 百目 | Hyakume | | "hundred eyes" | |
| 百目鬼 | Domeki | | | |
| 清姫 | Kiyohime | | | |
| 滝夜叉姫 | Takiyasha-hime / Takiyasha | | | |
| 樹木子 | Jubokko | | | |
| 樹林子 | Jurinko | | | |
| 樹森子 | Jushinko | | | |
| 木魚達磨 | Mokugyo Daruma / Mokugyo | | | |
| 鬼火 | Onibi | | | |
| 狐火 | Kitsunebi | | | |
| プレイステーション ストア | PlayStation Store | | | |

## Decisions from earlier batches
- Jobs are gender-neutral (the hero can be a woman): 剣客 -> Blade, not Swordsman.
- 力 知恵 攻撃力 防御力 -> Power, Wits, Attack, Guard: whole words that fit the 36-50 px stat labels everywhere.
- 雷 -> Bolt as the element's name: the element cells hold 28-30 px (Lightning is 52).
