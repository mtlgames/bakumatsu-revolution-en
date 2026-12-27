# Bakumatsu Revolution - English translation v{VERSION}

Unofficial English fan translation of バクマツ☆維新伝 (Bakumatsu Revolution, PSP, ACQUIRE, 2010, NPJH-00053). No
pre-patched ISOs: you patch your own dump.

## You need

- Your own ISO of the Japanese game:
  {BASE}
- An xdelta3 patcher: `xdelta3`, Delta Patcher, or xdelta UI.

## Patch

    xdelta3 -d -s "Bakumatsu Revolution.iso" Bakumatsu_Revolution_EN_v{VERSION}.xdelta "Bakumatsu Revolution (EN).iso"

The patched ISO is:
{PATCHED}

## Play

- Tested in PPSSPP. Not tested on real PSP hardware.
- Start the game from a cold boot, not from a savestate made with the Japanese version. A savestate keeps the old text
  in memory. In-game saves carry over.
- The buttons are as in the Japanese game: circle confirms, cross cancels.
- To name your hero in English, press L on the name keyboard until it shows the English letters. Names are up to 6
  characters.

## What is translated

All dialogue, quests, dojo lessons, menus, items, skills, system messages and the text drawn in pictures. The title logo
and XMB icon stay in Japanese.

Known issue: the loot exchange shows "1/715827883" when first opened, as the Japanese game does. The downloadable
quests are no longer obtainable and were not tested; nor were the screens only a second player sees.

## Credits

Translation and tools: Minh-Nhat Ton-That, made with extensive AI assistance (Claude by Anthropic). Fonts: Noto Sans
and Kaushan Script (SIL OFL 1.1). Bakumatsu Revolution is (c) ACQUIRE; this project is not affiliated with them.
