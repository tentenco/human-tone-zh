# Tenten Human Tone TW

繁體中文（臺灣）的去 AI 味 skill。它不靠禁詞替換，也不替作者發明個性；先保住事實、引文、決策與原有聲音，再刪除模型旁白、價值拔高、空泛收尾與簡轉繁痕跡。

目前版本：`0.15.0`

## 適合處理

- 電子報、社群貼文、觀點文與長文
- 客服信、正式公告、內部訊息
- README、release note、status update
- 雜誌、白皮書、新聞、學術與出版稿的保守潤飾

不適合逐字翻譯、事實查核、模仿特定作者、改程式碼本體，或在原文沒有素材時代寫「真人故事」。

## 這版多做了什麼

- 把場景放在詞表前面：公告不硬改口語，技術稿不把精確術語當 AI 味
- 把作者的猶豫、怪細節、碎句與時間轉折視為證據，不視為瑕疵
- 第一段沒有獨特資訊時直接刪暖身，不把時代大帽子換句話說
- 使用者要求保留的決策、條件、下一步與限制，先鎖成原子子句
- 技術稿先複製含指標、識別碼、`root cause` 與已知限制的自然句，再刪周邊宣言
- 產品或活動上線仍保留合理發布感，不洗成規格備註
- 自然核心已存在時採 `subtractive`：只刪人工頭尾，核心句逐字保留
- 依立場／事件／現在立場，或決策影響／責任／補救未定配置段落，不靠同義改寫製造人味
- 把「沒有比較喜歡」「講不死」「不是不想」等臺灣口語與否定範圍視為作者證據

## 安裝

把 repository 放進 Codex skills 目錄：

```bash
git clone <your-repository-url> ~/.codex/skills/tenten-human-tone-tw
```

也可以先建立 `.skill` 封裝：

```bash
make package
```

產物會出現在 `dist/tenten-human-tone-tw-<version>.skill`。

## 使用

安裝後可直接說：

```text
用 tenten-human-tone-tw 幫我把這封電子報去 AI 味，保留數字和我的立場，直接交付可寄版本。
```

```text
這段 release note 改自然一點，但版本、端點、錯誤碼和已知限制一字不要漂。
```

原文已自然時，skill 應原文放行或只做必要小修。

## Benchmark

專案有兩道互補的驗收：

1. 真人感 benchmark：固定短文與長文案例，每題兩次生成；Claude Opus 在不知道 A/B 身分的情況下換序盲評。主要指標為 `80% 盲評 + 20% 靜態安全`。
2. 原始 40 題回歸：沿用 `speak-human-tw` 的 26 題 SF（該改）與 14 題 SNF（不可誤殺），確認新規則沒有犧牲安全邊界。

v0.15.0 的最後未見題結果：

| 指標 | baseline | v0.15.0 |
| --- | ---: | ---: |
| Opus 雙向盲評 | 73.56 | 84.33 |
| 靜態保真 | 93.82 | 100.00 |
| 80/20 綜合分數 | 77.61 | 87.46 |
| Critical violations | 1 | 0 |

相對提升為 **+12.69%**。這是針對「只刪人工層、保留作者口語與責任、用語意段落整理」的專項 holdout，不代表所有繁體中文場景都固定提升 12.69%。原始 40 題安全回歸中，baseline 與 v0.15.0 都是 SF 26/26、SNF 誤殺 0/14。

完整迭代、廣域結果與限制記錄在 [benchmark report](reports/benchmark-v0.15.0.md)；評分定義見 [evals/rubric.md](evals/rubric.md)。

重跑 v0.15 最後確認：

```bash
python3 scripts/run_benchmark.py \
  --skill-path . \
  --label candidate-v15 --iteration v15-recheck \
  --split holdout --repetitions 2 --jobs 4 \
  --model gpt-5.6-sol --reasoning medium \
  --evals evals/v15-final-holdout.json

python3 scripts/static_grade.py \
  --iteration v15-recheck --label candidate-v15 \
  --split holdout --evals evals/v15-final-holdout.json
```

盲評需要已登入的 Claude CLI：

```bash
python3 scripts/judge_benchmark_batch.py \
  --iteration v15-final-holdout \
  --baseline-label baseline --candidate-label candidate-v15 \
  --split holdout --model opus --effort high \
  --evals evals/v15-final-holdout.json

python3 scripts/aggregate_results.py \
  --iteration v15-final-holdout \
  --baseline-label baseline --candidate-label candidate-v15 \
  --evals evals/v15-final-holdout.json
```

`benchmarks/` 是本機產物，不進 Git；固定測試題、schema、腳本與摘要報告會進版控。

## 開發

```bash
make validate
make package
```

來源版本與使用方式見 [SOURCES.md](SOURCES.md)，第三方聲明見 [NOTICE.md](NOTICE.md) 與 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。

## 授權

[MIT](LICENSE)
