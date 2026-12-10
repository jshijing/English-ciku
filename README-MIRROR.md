# Word Atlas 原样复刻包

完整镜像 `designfuchen/word-atlas`（GitHub，主分支）的**全部文件**，防止源库删库 / 闭源 / 改许可证后无处下载。

- 复刻时间：2026-12-10
- 源仓库：https://github.com/designfuchen/word-atlas
- 复刻方式：`git clone --depth 1`，随后剥离 `.git`（只留文件，不带上游提交历史）
- 文件数：37761
- 实际体积：759 MB（含文件系统簇开销；源文件净字节约 663 MB）

## 内容清单

| 目录 | 文件数 | 体积 | 说明 |
|---|---|---|---|
| `public/atlas/audio/ex/` | 7298 | 193 MB | 例句朗读 mp3 |
| `public/atlas/img/` | 7298 | 203 MB | 单词记忆插图 webp |
| `public/atlas/thumb/` | 7298 | 88 MB | 插图缩略图 webp |
| `public/atlas/audio/us/` | 7298 | 61 MB | 美音 mp3 |
| `public/atlas/audio/uk/` | 7298 | 59 MB | 英音 mp3 |
| `data/` | 3 | 14 MB | word-atlas.json / csv / README |
| `public/atlas/entries/` + `index.json` | 74 | 7 MB | 索引分片（冗余，保留供溯源） |
| 其他（文档 / 配置 / 品牌素材） | ~1200 | 76 MB | README / LICENSE / 字体 / sfx 等 |

## 授权（重要）

内容（词库、释义、例句、插图、录音）为 **CC BY 4.0**，代码为 MIT。详见 `CONTENT_LICENSE.md`。

复刻到自有仓库时**必须保留署名**：

> Word Atlas contributors — CC BY 4.0
> https://github.com/designfuchen/word-atlas
> 说明：本仓库为原样复刻，未做修改。

推到 Gitee 时，许可证选 **CC BY 4.0**（不要选"无"），或在 README 里写明上述署名。

## 用途

- 发音：`audio/us/{word}.mp3`、`audio/uk/{word}.mp3`
- 插图：`img/{word}.webp`、`thumb/{word}.webp`
- 词库数据：`data/word-atlas.json`（7298 词，14 字段）

母词库 `words/master/master.json` 里的 `audio` / `img` / `thumb` 路径指向的正是这些文件；客户端既可走原库 jsDelivr CDN，也可改指向自己的复刻库。
