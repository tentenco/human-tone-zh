# 來源與版本

本專案以 `speak-human-tw` 為基底，參考另外兩個繁體中文人性化 skill。評測時固定來源版本，避免上游更新讓結果失去可重現性。

| 來源 | 用途 | 固定版本 |
| --- | --- | --- |
| `speak-human-tw-master` | baseline、38 類 AI 痕跡、臺灣化與保真規則 | 本機封存版 `SKILL.md` SHA-256 `b9f77d3771fb97ea6f1b717ba5e8ed76151322beb32bbbecfa2823869c0c2269` |
| [tentenco/shuorenhua-zh-tw](https://github.com/tentenco/shuorenhua-zh-tw) | 場景、Tier、scope、Residual Audit、出版與邊界案例 | `837b193e8f5a170308d6e951e1a8a1d02eb6619e` |
| [tentenco/Better-Humanizer-zh-TW](https://github.com/tentenco/Better-Humanizer-zh-TW) | 出版語體、標點、術語一致性與 60 分品質觀念 | `8edf19db1c501ebb3a25823cac07fd3b0ee45c21` |

三個來源皆保留原授權。新 skill 不照抄來源的自評分數；`evals/` 另建盲測基準，專門測量「更像真人」是否真的改善。
