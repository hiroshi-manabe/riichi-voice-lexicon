"""Build UTF-8 JSON and TSV from the curated entries and finite announcement patterns."""
import argparse
import csv
import io
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / "data"
VOWELS = "aieou"
IPA_VOWELS = dict(zip(VOWELS, "aieoɯ"))
ROWS = (
    ("アイエオウ", ("",) * 5),
    ("カキケコク", ("k",) * 5),
    ("ガギゲゴグ", ("ɡ",) * 5),
    ("サシセソス", ("s", "ɕ", "s", "s", "s")),
    ("ザジゼゾズ", ("z", "dʑ", "z", "z", "z")),
    ("タチテトツ", ("t", "tɕ", "t", "t", "ts")),
    ("ダヂデドヅ", ("d", "dʑ", "d", "d", "z")),
    ("ナニネノヌ", ("n", "ɲ", "n", "n", "n")),
    ("ハヒヘホフ", ("h", "ç", "h", "h", "ɸ")),
    ("バビベボブ", ("b",) * 5),
    ("パピペポプ", ("p",) * 5),
    ("マミメモム", ("m",) * 5),
    ("ラリレロル", ("ɾ",) * 5),
)
SOUNDS = {k: c + IPA_VOWELS[v] for kana, consonants in ROWS
          for k, c, v in zip(kana, consonants, VOWELS)}
SOUNDS.update({"ヤ": "ja", "ユ": "jɯ", "ヨ": "jo", "ワ": "wa", "ヲ": "o",
               "ヴ": "vɯ", "ン": "ɴ", "ッ": "", "ー": "ː"})
for base, consonant in zip("キギシジチヂニヒビピミリ", ("kj","ɡj","ɕ","dʑ","tɕ","dʑ","ɲ","ç","bj","pj","mj","ɾj")):
    for small, vowel in zip("ャュョェ", "aɯoe"):
        SOUNDS[base + small] = consonant + vowel
SOUNDS.update({"ファ": "ɸa", "フィ": "ɸi", "フェ": "ɸe", "フォ": "ɸo",
               "ティ": "ti", "ディ": "di", "チェ": "tɕe", "トゥ": "tɯ"})
SMALL = "ァィゥェォャュョ"
NUMBER = ["ゼロ", "イチ", "ニ", "サン", "ヨン", "ゴ", "ロク", "ナナ", "ハチ", "キュー"]
WINDS = [("east", "東", "トン"), ("south", "南", "ナン"), ("west", "西", "シャー"), ("north", "北", "ペー")]
BRACKET = re.compile(r"([ァ-ヶー]+)@(\d+)")
KANJI_NUM = "〇一二三四五六七八九"

ALIASES = {
    "riichi": ["リーチ"],
    "menzen-tsumo": ["門前自摸", "門前清自摸", "門前ツモ"],
    "double-riichi": ["ダブルリーチ", "ダブリー", "両立直"],
    "sanshoku-doujun": ["三色", "サンショク"],
    "chanta": ["全帯", "全帯么九", "チャンタ"],
    "junchan": ["純チャン", "ジュンチャン"],
    "tanyao": ["タンヤオ", "断么"],
    "chiitoitsu": ["七対", "チートイ"],
    "toitoi": ["対々", "トイトイ"],
    "chinitsu": ["清一", "チンイツ"],
    "honitsu": ["混一", "ホンイツ"],
    "haitei": ["海底", "海底撈月"],
    "houtei": ["河底"],
    "chuuren": ["九蓮宝灯", "九連宝燈"],
    "chuuren-pure": ["純正九蓮宝灯"],
    "suukaikan": ["四槓流れ"],
    "sanchahou": ["三家和了"],
    "noten": ["不聴", "ノー聴"],
    "tenpai": ["テンパイ"],
    "han": ["飜"],
    "green": ["発"],
    "furiten": ["フリテン"],
    "turn-discard": ["手出"],
}


def morae(kana):
    parts = []
    for char in kana:
        if char in SMALL:
            parts[-1] += char
        else:
            parts.append(char)
    if not parts or any(m not in SOUNDS for m in parts):
        raise ValueError(f"Unknown mora in {kana}: {parts}")
    return parts


def hira(kana):
    return "".join(chr(ord(c) - 96) if "ァ" <= c <= "ヶ" else c for c in kana)


# Spell established Japanese word elements conventionally. A long mark in
# a loanword or a mahjong-specific reading (リーチ, チー, チートイ) stays intact.
READING_SPELLINGS = {
    "ドージュン": "ドウジュン", "ドーコー": "ドウコウ",
    "ショー": "ショウ", "キュー": "キュウ", "ジュー": "ジュウ",
    "トーハイ": "トウハイ", "リューキョク": "リュウキョク", "トチュー": "トチュウ",
    "シューキョク": "シュウキョク", "シューリョー": "シュウリョウ", "サンリョー": "サンリョウ",
    "コーハイ": "コウハイ", "エンチョー": "エンチョウ",
    "トーホク": "トウホク", "ホーテイ": "ホウテイ", "ホーキ": "ホウキ", "ホーラ": "ホウラ",
    "カイホー": "カイホウ", "テンホー": "テンホウ", "チーホー": "チーホウ", "レンホー": "レンホウ",
    "ツモホー": "ツモホウ", "トイトイホー": "トイトイホウ", "チャホー": "チャホウ",
    "イッキツーカン": "イッキツウカン", "ショクツーカン": "ショクツウカン",
    "アンコー": "アンコウ", "レンコー": "レンコウ", "ロートー": "ロウトウ",
    "ムソー": "ムソウ", "リューイッショク": "リュウイッショク", "リューイーソー": "リュウイーソー",
    "テンボー": "テンボウ", "ツミボー": "ツミボウ", "リーチボー": "リーチボウ",
    "キョータクボー": "キョウタクボウ", "キョータク": "キョウタク", "ヒョージ": "ヒョウジ",
    "ドラヒョー": "ドラヒョウ", "ジャントー": "ジャントウ",
    "ユーコー": "ユウコウ", "ユーショー": "ユウショウ", "コーツ": "コウツ",
    "フーロ": "フウロ", "セーサン": "セイサン", "テンスー": "テンスウ",
    "イドー": "イドウ", "コーカイ": "コウカイ", "セーリツ": "セイリツ",
    "カチョーフーゲツ": "カチョウフウゲツ", "フーカセツゲツ": "フウカセツゲツ",
    "アリガトー": "アリガトウ", "ダイスーリン": "ダイスウリン",
}
READING_PATTERN = re.compile("|".join(sorted(READING_SPELLINGS, key=len, reverse=True)))


def dictionary_reading(segments):
    joined = "".join(segment["kana"] for segment in segments)
    spelling = READING_PATTERN.sub(lambda match: READING_SPELLINGS[match[0]], joined)
    return hira(spelling)


def broad_ipa(parts):
    phonemes = [SOUNDS[m] for m in parts]
    result = []
    for index, (mora, sound) in enumerate(zip(parts, phonemes)):
        following = phonemes[index + 1] if index + 1 < len(parts) else ""
        if mora == "ッ":
            sound = following[:1]
            if not sound or sound in "aieoɯː":
                raise ValueError(f"Unsupported geminate in {parts}")
        result.append(sound)
    return "".join(result)


def pronunciation(spec, rank, origin):
    code, _, override = spec.partition(">")
    segments = []
    for token in code.split():
        match = BRACKET.fullmatch(token)
        if not match:
            raise ValueError(f"Bad pronunciation {spec}")
        kana, accent = match[1], int(match[2])
        parts = morae(kana)
        if not 0 <= accent <= len(parts):
            raise ValueError(f"Invalid accent {accent} for {kana} ({len(parts)} morae)")
        drop = "".join(parts[:accent]) + "ꜜ" + "".join(parts[accent:]) if accent else kana
        heights = ("L" + "H" * (len(parts) - 1)) if accent == 0 else (
            "".join("H" if i < accent and (i > 0 or accent == 1) else "L" for i in range(len(parts)))
        )
        segments.append({"kana": kana, "morae": parts, "accent": accent,
                         "downstep_kana": drop, "pitch": heights, "ipa": broad_ipa(parts)})
    return {
        "preferred": rank == 0,
        "reading": override or dictionary_reading(segments),
        "pronunciation": " ".join(x["kana"] for x in segments),
        "accented_kana": " ".join(x["downstep_kana"] for x in segments),
        "ipa": "/" + " ".join(x["ipa"] for x in segments) + "/",
        "pitch_status": "prompt_example" if origin == "prompt" else "provisional",
        "phrases": segments,
    }


def number(n):
    if n >= 100:
        return "ヒャク" + (number(n - 100) if n > 100 else "")

    if n < 10:
        return NUMBER[n]
    tens, ones = divmod(n, 10)
    return (NUMBER[tens] if tens > 1 else "") + "ジュー" + (NUMBER[ones] if ones else "")


def pattern_entries():
    ordinal = ["イッ", "ニ", "サン", "ヨン"]
    for key, name, read in WINDS:
        wind = read
        yield (key, name, "tile", read + "@1", ["jpml"])
        yield (key + "-seat", name + "家", "round", f"{read}チャ@2;{read}ケ@2;{read}@1", ["npm", "jpml"])
        for role, label, stem in [("round", "場風", "バカゼ"), ("seat", "自風", "ジカゼ")]:
            yield (f"yakuhai-{role}-{key}", f"{label} {name}", "yaku", f"{read}@1;{stem}@0 {read}@1", ["npm","tenhou"])
        for idx, order in enumerate(ordinal, 1):
            label = f"{name}{KANJI_NUM[idx]}局"
            readouts = [f"{wind}{order}キョク@{len(morae(wind + order)) + 1}",
                        f"{wind}@1 {order}キョク@{len(morae(order)) + 1}"]
            if idx == 1:
                readouts.append(f"{wind}イチキョク@5")
            if idx == 4:
                readouts.extend([f"{wind}スーキョク@5", f"{wind}ヨキョク@4"])
            yield (f"{key}-{idx}", label, "round", ";".join(readouts), ["tenhou"])
    rows = (("m", "萬", "マン"), ("p", "筒", "ピン"), ("s", "索", "ソー"))
    readings = ("イー", "リャン", "サン", "スー", "ウー", "ロー", "チー", "パー", "キュー")
    for key, suit, ending in rows:
        for rank, read in enumerate(readings, 1):
            variants = [read + ending + "@1"]
            if NUMBER[rank] != read:
                variants.append(NUMBER[rank] + ending + "@1")
            if rank == 9:
                variants.append("チュー" + ending + "@1")
            yield (f"{key}{rank}", KANJI_NUM[rank] + suit, "tile", ";".join(variants), ["jpml"])
        yield (f"{key}0", "赤五" + suit, "tile", f"アカ{readings[4]}{ending}@3;アカゴ{ending}@3", ["jpml"])
    for key, name, read in [("white","白","ハク"), ("green","發","ハツ"), ("red","中","チュン")]:
        alias = {"white": ";シロ@1", "green": ";リューハ@1", "red": ";アカ@1"}[key]
        yield (key, name, "tile", read + "@1" + alias, ["jpml"])
    for n in range(0, 21):
        counter = {0:"ゼロホンバ", 1:"イッポンバ", 2:"ニホンバ", 3:"サンボンバ",
                   6:"ロッポンバ", 8:"ハッポンバ", 10:"ジッポンバ", 20:"ニジッポンバ"}
        read = counter.get(n, number(n) + "ホンバ")
        variants = [read + "@0"]
        if n == 10:
            variants.append("ジュッポンバ@0")
        if n == 20:
            variants.append("ニジュッポンバ@0")
        yield (f"honba-{n}", f"{n}本場", "round", ";".join(variants), ["npm","tenhou"])
    for n in sorted({20, 25, *range(30, 131, 10)}):
        read = number(n)
        yield (f"fu-{n}", f"{n}符", "score", f"{read}フ@0;{read}@0 フ@1", ["npm","tenhou"])
    for n in range(1, 33):
        spoken = "イーハン" if n == 1 else "リャンハン" if n == 2 else number(n) + "ハン"
        variants = [spoken + "@0"]
        if n in (1, 2):
            variants.append(number(n) + "ハン@0")
        yield (f"han-{n}", f"{n}翻", "score", ";".join(variants), ["npm","tenhou"])
    for key, label, prefix, limit in [
        ("dora","ドラ","ドラ",28), ("omote-dora","表ドラ","オモテドラ",20),
        ("ura-dora","裏ドラ","ウラドラ",20), ("kan-dora","槓ドラ","カンドラ",16),
        ("kan-ura","槓裏ドラ","カンウラドラ",16), ("aka-dora","赤ドラ","アカドラ",4),
        ("nuki-dora","抜きドラ","ヌキドラ",4), ("kyoutaku","供託","キョータク",20),
    ]:
        for n in range(1, limit + 1):
            count = number(n)
            accent = 1 if key == "dora" else 0
            flat = f"{prefix}@{accent} {count}@1"
            counter = "ホン" if key == "kyoutaku" else "マイ"
            quantity = f"{count}{counter}"
            if counter == "ホン":
                quantity = {1:"イッポン",3:"サンボン",6:"ロッポン",8:"ハッポン",10:"ジッポン",20:"ニジッポン"}.get(n, quantity)
            yield (f"{key}-{n}", f"{label} {n}", "counter", f"{flat};{prefix}@{accent} {quantity}@0", ["npm","tenhou"])


def curated_entries():
    for line in (DATA / "entries.txt").read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("@"):
            category, refs = line[1:].split("|")
            refs = [r for r in refs.split(",") if r]
            continue
        key, label, variants = line.split("|")
        yield key, label, category, variants, refs


def load_entries():
    sources = json.loads((DATA / "sources.json").read_text())
    entries = []
    ids = set()
    for key, label, category, specs, refs in [*curated_entries(), *pattern_entries()]:
        if key in ids or "幺" in label or not set(refs).issubset(sources):
            raise ValueError(f"Invalid entry: {key}")
        ids.add(key)
        variants = []
        for index, spec in enumerate(specs.split(";")):
            spelling, _, origin = spec.partition("~")
            try:
                variants.append(pronunciation(spelling, index, origin))
            except ValueError as error:
                raise ValueError(f"{key}: {error}") from error
        signatures = [(v["pronunciation"], v["accented_kana"]) for v in variants]
        if len(signatures) != len(set(signatures)):
            raise ValueError(f"Duplicate pronunciation and accent in {key}")
        if any(not re.fullmatch(r"[ぁ-ゖー]+", v["reading"]) for v in variants):
            raise ValueError(f"Missing or invalid dictionary kana reading in {key}")
        entries.append({"id": key, "label": label, "category": category,
                        "aliases": ALIASES.get(key, []), "reading_references": refs, "variants": variants})
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if either generated file differs")
    args = parser.parse_args()
    entries = load_entries()
    variants = [(entry, variant) for entry in entries for variant in entry["variants"]]
    tabular = io.StringIO()
    writer = csv.writer(tabular, delimiter="\t", lineterminator="\n")
    writer.writerow(["id", "label", "category", "aliases", "preferred", "reading", "pronunciation",
                     "accented_kana", "ipa", "accent_nuclei", "reading_references", "pitch_status"])
    for entry, variant in variants:
        writer.writerow([entry["id"], entry["label"], entry["category"], ",".join(entry["aliases"]), int(variant["preferred"]),
                         *[variant[k] for k in ("reading", "pronunciation", "accented_kana", "ipa")],
                         " ".join(str(p["accent"]) for p in variant["phrases"]),
                         ",".join(entry["reading_references"]), variant["pitch_status"]])
    for filename, content in [
        ("lexicon.json", json.dumps({"schema_version": 1, "entries": entries}, ensure_ascii=False, indent=2) + "\n"),
        ("lexicon.tsv", tabular.getvalue()),
    ]:
        file = DATA / filename
        if args.check:
            if file.read_text() != content:
                raise SystemExit(f"Out of date: {file}")
        else:
            file.write_text(content)
    print(f"{len(entries)} entries, {len(variants)} variants")


if __name__ == "__main__":
    main()
