# 母词库（master）

把几个来源的词库**合并去重**成一份，以后任何练习直接读这份，不用再翻各个源。

## 两个原始库的格式不一样

| | lilinji/English | designfuchen/word-atlas |
|---|---|---|
| 文件 | 949 个 `.xlsx`（按教材/考试分册） | 1 个 `word-atlas.json` + 1 个 `.csv` |
| 列 | 单词 / 英音 / 美音 / 释义（4 列） | 单词 / 英美音标 / 词性 / 中文义项 / 英文释义 / 例句 / 搭配 / 词族 / 同反义词 / 提示 / CEFR / 主题 |
| 音标 | `[ˈlaɪbrəri]` 方括号 | `/ˈlaɪbreri/` 斜杠 |
| 音频 | 无 | 每词 us/uk/ex 三段 mp3 |
| 词数 | 949 册合计很大 | 7298 词 |
| 授权 | CC BY-NC-SA | **CC BY 4.0**（可商用，署名即可） |

字段对不上、音标写法也不同，所以不能直接拼。母词库把它们**归一化后按小写单词去重**，并且**以 word-atlas 的字段为准**：它的 14 个字段（含 fam 词族 / syn 同义 / ant 反义 / note / id）全部保留，其他来源的词按同一套 schema 补齐，缺的留空。

## 母词库结构

`master.json`（约 7.7MB，9681 词）：

```jsonc
{
  "meta": { "totalWords": 9681, "audioBase": "https://cdn.jsdelivr.net/gh/designfuchen/word-atlas@main/", ... },
  "words": [
    {
      "w": "library",              // 单词
      "uk": "/ˈlaɪbrəri/",         // 英音音标（归一化成斜杠）
      "us": "/ˈlaɪbreri/",         // 美音音标
      "pos": ["n."],               // 词性
      "zh": ["图书馆；藏书室", ...],// 中文义项（多源合并）
      "en": ["A place where ..."], // 英文释义
      "ex": [{ "en": ..., "zh": ... }], // 例句
      "col": ["public library｜公共图书馆"], // 搭配
      "fam": ["librarian (n.)"],   // 词族
      "syn": [], "ant": [],        // 同义词 / 反义词
      "cefr": "A1", "topic": "education", "tip": "...",
      "note": "", "id": "library", // 备注 / word-atlas 原 id
      "audio": {                   // 音频相对路径，拼 meta.audioBase 即完整 URL
        "us": "public/atlas/audio/us/library.mp3",
        "uk": "public/atlas/audio/uk/library.mp3",
        "ex": "public/atlas/audio/ex/library.mp3"
      },
      "img": "public/atlas/img/library.webp",       // 插图，同上拼 audioBase
      "thumb": "public/atlas/thumb/library.webp",   // 缩略图
      "books": [{ "bank": "bsd-7a", "units": [] }], // 出现在哪些册/单元
      "src": ["word-atlas", "lilinji", "builtin"]  // 来自哪些源
    }
  ]
}
```

覆盖情况：9681 词中，7273 词带音频（来自 word-atlas），6229 词带教材归属，8301 词带音标。缺音频的都是 word-atlas 没收的词（主要是教材专有词），以后可用 Edge TTS 补。

**插图是真图，不是占位**：word-atlas 仓库里每词配 1 张 webp 原图（`img/` 7298 张 185MB）+ 1 张缩略图（`thumb/` 7298 张 70MB），AI 生成、CC BY 4.0。母词库**只存路径不下载图片**——jsDelivr 直连实测 200 + CORS `*`，按路径现取即可，避免 254MB 图片撑爆 git。所有路径已校验在源仓库真实存在（0 死链）。

`entries/*.json`（75 个分片）和 `index.json` 是同一份数据的索引/切片，`m=31` 是恒定媒体位掩码（5 位全置位），都是冗余，没纳入母词库。

## 原始文件

`sources/` 下原样保存，方便追溯和重跑：

- `sources/word-atlas/`：`word-atlas.json`（8MB）、`word-atlas.csv`（3MB）、`audio-index.json`（音频路径索引）
- `sources/lilinji/`：18 个教材 xlsx（北师大 5 册 + 人教 12 册 + gb1）

## 升级 / 加新词库

**脚本是增量可复用的**：`python scripts/merge-master.py` 会重新扫描所有来源、合并去重、覆盖 `master.json`。

拿到新词库时：

1. xlsx（表头：单词/英音/美音/释义）→ 丢进 `sources/lilinji/`
2. 富字段 json（同 word-atlas 字段）→ 丢进 `sources/word-atlas/`，若带音频再补 `audio-index.json`
3. 简单的 `单词<TAB>释义` → 丢进 `words/` 根目录（和现有 24 册一样）
4. 重跑脚本

合并规则：按小写单词去重；word-atlas 的富字段优先；其他源补音标、释义、教材归属；`src` 记录来源。同一个词在多册出现会在 `books` 里列出所有册和单元，不丢信息。

## 令牌

读这两个库**不需要任何令牌**——都是公共库，raw 直链带 `Access-Control-Allow-Origin: *`。只有在**往自己的私有仓库推**合并产物时才需要令牌。
