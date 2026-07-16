<p align="center">
  <img src="assets/readme/hero.webp" alt="Human Tone: Remove the AI varnish. Keep the author." width="100%">
</p>

<h1 align="center">Human Tone zh-TW</h1>

<p align="center">
  一個先保護作者、再清除 AI 味的繁體中文（臺灣）Agent Skill。<br>
  不替你發明個性，不把所有文章洗成同一種「自然」。
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-f3c94b" alt="MIT License"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/version-0.15.0-7bd3cf" alt="Version 0.15.0"></a>
  <a href="#evo-benchmark"><img src="https://img.shields.io/badge/EVO-87.46-ff505d" alt="EVO score 87.46"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/bad_cases-welcome-758bc4" alt="Bad cases welcome"></a>
</p>

<p align="center">
  <a href="#30-秒上手">30 秒上手</a> ·
  <a href="#它怎麼保住你的聲音">運作方式</a> ·
  <a href="#evo-benchmark">EVO Benchmark</a> ·
  <a href="#一起把它養大">加入社群</a> ·
  <a href="#更多-tenten-skills">更多 Skills</a>
</p>

> **人味不是多放幾個「其實」或「老實說」。** 人味是作者的立場、猶豫、怪細節、責任與沒被磨平的節奏。

## 這個 skill 在解什麼

AI 很會把字寫對，也很會把每個人寫成同一個人：開頭先暖身，中間硬拔高，結尾再來一句完整但沒人會記得的總結。

Human Tone 的順序不同：

1. 先鎖住事實、數字、引文、術語、決策、責任與作者原本的口語。
2. 再刪除模型旁白、價值拔高、空泛收尾與簡轉繁痕跡。
3. 原文已經自然時，原文放行；自然核心已存在時，只拆人工頭尾。

它適合電子報、社群貼文、觀點文、創辦人信、客服信、公告、README、release note、status update 與保守的出版潤飾。不適合拿來逐字翻譯、事實查核、模仿特定作者，或在原文沒有素材時代寫「真人故事」。

## 30 秒上手

### Codex

```bash
git clone https://github.com/tentenco/human-tone-zh.git \
  ~/.codex/skills/tenten-human-tone-tw
```

### Claude Code

```bash
git clone https://github.com/tentenco/human-tone-zh.git \
  ~/.claude/skills/tenten-human-tone-tw
```

安裝後直接說：

```text
用 tenten-human-tone-tw 幫我把這封電子報去 AI 味。
數字、決策和我的立場不要漂；原文已自然的句子不要硬改。
```

```text
這段 release note 改自然一點，但版本、端點、錯誤碼、root cause
和已知限制一字不要漂。直接交付可發布版本。
```

也可以建立單檔安裝包：

```bash
make package
# dist/tenten-human-tone-tw-0.15.0.skill
```

## 它怎麼保住你的聲音

| 常見失敗 | Human Tone 的做法 |
| --- | --- |
| 把自然口語當瑕疵 | 「不是不想」「沒有比較喜歡」「講不死」這類否定範圍與臺灣口語先保護 |
| 每句都換同義詞 | 自然核心存在時走 `subtractive`，只刪人工開場、收尾與旁白 |
| 改得很順，責任卻不見了 | 決策、條件、下一步、限制與責任主體先鎖成不可漂移的原子子句 |
| 技術稿被洗成行銷稿 | 先複製包含指標、識別碼、`root cause` 與已知限制的自然句，再刪周邊宣言 |
| 為了人味編故事 | 不新增原文沒有的經歷、情緒、數字、來源或立場 |
| 所有文章都變短句 | 按立場／事件／現在，或決策／影響／責任／補救來分段，不靠亂切句製造節奏 |

<p align="center">
  <img src="assets/readme/community-meme.webp" alt="Polish is not voice. Remove the varnish. Keep the author." width="100%">
</p>

## EVO Benchmark

我們沒有用「感覺比較自然」當結論，而是把四個同類 skill 放進同一套測試：同一組未見題、同一生成模型、每題兩次隔離生成、Claude Opus 不知道 A／B 身分的雙向換序盲評。

**EVO Score** 是這個專案的公開綜合指標：

```text
EVO = 80% 盲評真人感與場景品質 + 20% 確定性保真檢查
```

<p align="center">
  <img src="assets/readme/evo-scoreboard.webp" alt="Who sounds human? EVO benchmark across four Traditional Chinese humanizer skills." width="100%">
</p>

### 同尺度比較

| Skill／固定版本 | Opus 盲評 | 靜態保真 | **EVO** | Critical violations | 對同一 baseline 的 pairwise 變化 |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Human Tone v0.15.0** | **84.33** | **100.00** | **87.46** | **0** | **+12.69%** |
| [Speak Human TW v1.4.0](https://github.com/Raymondhou0917/speak-human-tw) | 73.56 | 93.82 | 77.61 | 1 | baseline |
| [Shuorenhua zh-TW v1.9.1](https://github.com/tentenco/shuorenhua-zh-tw) | 71.20 | 92.83 | 75.53 | 0 | -5.12% |
| [Better Humanizer zh-TW](https://github.com/tentenco/Better-Humanizer-zh-TW) | 70.09 | 90.82 | 74.24 | 0 | -11.08% |

測試規格：8 題 × 每題 2 次，生成端為 Codex `gpt-5.6-sol`／medium，評審端為 Claude Opus／high；每一組 A／B 再交換位置評一次。完整來源 revision、pairwise baseline、限制與原始數據摘要見 [開源同類比較報告](reports/oss-comparison-v1.md)。

> [!IMPORTANT]
> 這是一組偏重「作者聲音、少改、保留怪細節與責任」的專項 holdout，不是所有文體的萬用排行榜。Better Humanizer 的強項是出版與正式語體；Shuorenhua 的強項是場景邊界、臺灣化與出版流程。各專案適用場景不同，分數只回答這組題目的問題。

### 與原始 baseline 的安全回歸

| Configuration | 該改的 SF | 不可誤殺的 SNF |
| --- | ---: | ---: |
| Speak Human TW v1.4.0 | 26/26 | 0/14 誤殺 |
| Human Tone v0.15.0 | 26/26 | 0/14 誤殺 |

完整 v0.15.0 迭代紀錄、廣域結果與限制見 [benchmark report](reports/benchmark-v0.15.0.md)，評分定義見 [evals/rubric.md](evals/rubric.md)。我們保留所有沒過 10% 的嘗試，不只留下最好看的那一次。

## 為什麼不直接宣稱「我們最好」

因為 humanizer 沒有單一正解。

- 寫出版專著或白皮書，你可能更需要 Better Humanizer 的七種出版語體。
- 要處理中港用語、簡轉繁與長文 scope，Shuorenhua 的工程邊界很完整。
- 想保住創辦人信、散文、觀點文原本那個有點怪但很真的聲音，Human Tone 才是這版特別強化的方向。

這個 repo 繼承並尊重前作：以 Speak Human TW 為 baseline，吸收 Shuorenhua 的場景／scope 紀律與 Better Humanizer 的出版語體觀念，再用新的 benchmark 驗證哪些改動真的有效。來源固定與授權見 [SOURCES.md](SOURCES.md)、[NOTICE.md](NOTICE.md) 與 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。

## 一起把它養大

我們想把 Human Tone 做成臺灣繁體中文寫作者、編輯與 Agent builder 一起維護的公共工具。

最有價值的貢獻不是再加一百個禁詞，而是帶一個真實的 bad case 回來：

- 原文已經自然，skill 卻硬改了什麼？
- 哪個臺灣口語、否定範圍或作者怪細節被磨平？
- 哪種技術、客服、出版或社群場景判錯了？
- 哪個數字、引文、責任或限制發生漂移？

歡迎提交去識別化案例、測試題、誤殺回報、臺灣用語與新的場景邊界。請先看 [CONTRIBUTING.md](CONTRIBUTING.md)；不要貼未授權私訊、內部連結、金鑰或個資。

如果它真的幫你少改了一輪稿，歡迎 Star、Fork，或把你遇到的壞案例開成 Issue。**Bad case 比一句「很好用」更能讓 skill 進步。**

## 更多 Tenten Skills

> ### [Tenten Skills — 我們每天真的在用的 Agent Skills](https://github.com/tentenco/skills)
>
> Human Tone 只是其中一條工作流。我們把工程、內容、行銷與生產力中能公開的 Agent Skills 持續整理到 `tentenco/skills`；每個 skill 都是自包含資料夾，能 fork、改造，也歡迎把壞掉的地方告訴我們。

```bash
npx skills@latest add tentenco/skills
```

## 開發與重跑

```bash
make validate
make package
```

Benchmark 腳本、固定測試題與 schema 都在 repo 內；`benchmarks/` 保存本機逐次模型輸出，不進 Git。視覺資產的模型、Higgsfield job ID 與製作方式記錄在 [assets/readme/README.md](assets/readme/README.md)。

## 授權

[MIT](LICENSE) — fork、改版、商用都歡迎；第三方來源仍保留各自的 MIT 聲明。

---

<p align="center">
  Built and tested by <a href="https://tenten.co">Tenten</a> · <a href="https://github.com/tentenco/skills">Explore more Tenten Skills</a>
</p>
