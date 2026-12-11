# Riichi Voice Lexicon

A Japanese pronunciation database for in-game speech in riichi mahjong. It covers player voices and announcements the game can play during a match or at its results screen. Each entry has one provisional preferred reading and can include abbreviations, formal readings, or alternative pronunciations and pitch patterns. [日本語版](README.md)

The companion browser game is [Tsukikage Mahjong](https://github.com/hiroshi-manabe/tsukikage-mahjong).

## Coverage

The lexicon covers player calls, standard yaku and yakuman, selected optional yaku, abortive and exhaustive draws, score tiers such as mangan, round announcements from East 1 through North 4, honba, dora counts, tile names, gameplay warnings and common announcements. Commentary-only and glossary terms are outside scope. A player claiming a discard for a kan says カン, so 大明槓 is excluded as a separate clip, as are 暗槓 and 加槓. The dataset also omits point-total calls and slang such as *sen, nisen* and *zanku*, as well as player names, arbitrary conversation and game-specific character dialogue. Honba has individually edited readings for 1 through 8. Other counters have finite generated ranges.

| Entry | Preferred | Kana reading | Pronunciation with downstep |
| --- | --- | --- | --- |
| 三色同順 | Yes | さんしょく | サꜜンショク |
| 三色同順 | | さんしょくどうじゅん | サꜜンショク ドージュン |
| 混全帯么九 | Yes | ちゃんた | チャꜜンタ |
| 混全帯么九 | | ちゃんたいやお | チャンタꜜイヤオ |

## Notation

- `reading` is hiragana. Japanese terms use conventional kana spelling (どうじゅん, りゅうきょく). Mahjong terms conventionally written with a long mark, such as りーち and ちー, keep ー. `pronunciation` is phonetic katakana.
- In each modeled Tokyo Japanese accent phrase, `accent` counts morae from 1 and marks the mora **after which** pitch falls. A 0 means no lexical downstep. The display places **ꜜ** at the fall. Small kana such as ョ join the preceding kana. ン, ッ and ー each count as a mora. A space denotes a proposed phrase boundary and need not be a pause. The optional phrase-level H/L strings use a simplified citation model. [Japan Foundation on downstep notation](https://www.jpf.go.jp/j/project/japanese/teach/tsushin/research/202503.html) · [Special morae](https://www.jpf.go.jp/j/project/japanese/teach/tsushin/research/031.html)
- `ipa` is broad, machine-generated IPA with /ː/ for long vowels, /ɴ/ for the moraic nasal, and consonant doubling for the moraic obstruent. It omits devoicing, nasal assimilation and speaker-specific intonation. This project ships transcription data.
- `pitch_status` is `provisional` unless a pronunciation uses the pitch example supplied with the request (`prompt_example`). Reading references establish terminology or readings, and do not verify the database's accent assignments. The preferred form is an editorial choice for game speech, without a measured frequency ranking.
- Headwords use 么 consistently. Use a lookup alias if your input uses the other glyph.

## Data and maintenance

Use [JSON](data/lexicon.json) for stable entry IDs and structured pronunciation variants, or [TSV](data/lexicon.tsv) for spreadsheets, recording lists and corpus work. The first variant is preferred. [Source entries](data/entries.txt) hold individual terms, [the generator](tools/build.py) expands finite families, and [the source index](data/sources.json) maps reading references to published rules, glossaries and guides.

Run `python3 tools/build.py` to rebuild both exports and `python3 tools/build.py --check` to check they match the source.

Data are [CC0 1.0](DATA-LICENSE.md). Code and documentation are [MIT](LICENSE).
