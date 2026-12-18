# 繁體中文簡體字檢查（zh-tw-simplified-check）

寫給台灣使用者的簡體字檢查工具：掃文字檔與 Office 檔，列出混進來的簡體字和行號。

用 AI 寫中文文件時，模型偶爾會混進簡體字（「税」「这」「后」），交給客戶前很難用肉眼抓到。這支程式用「只存在於簡體」的字元清單比對，抓到就列出來。

- 純 Python 標準庫，單一檔案
- 支援 `.md` `.txt` `.csv` `.json` `.html` `.tsv` `.docx` `.pptx` `.xlsx`（Office 檔讀內文、頁首頁尾、註解、投影片與備註、儲存格）
- 清單約 2,200 字：常用簡體字，加上 [OpenCC](https://github.com/BYVoid/OpenCC) 字表 `STCharacters.txt`（Apache-2.0）中「本身不是任何繁體字」的字，取用方式見 `NOTICE`；簡繁共用、台灣也合法的字（例如「千」「系」「松」「台」「里」「干」）不收，避免誤報
- 同一行有日文假名時，不報簡體與日文新字體共用的字（例如引用日文原文的「国」「会」）
- 可以當 Claude Code 或 Codex 的 hook，寫檔後自動檢查

## 安裝

需要 Python 3.8 以上。

```bash
git clone https://github.com/yoyo8462/zh-tw-simplified-check.git
cd zh-tw-simplified-check
```

## 用法

```bash
python3 check_simplified.py 報告.docx 簡報.pptx 筆記.md
```

範例輸出：

```text
⚠️ examples/sample_bad.md：疑似簡體字 2 個：税（第 3 行）、这（第 4 行）
✓ examples/sample_ok.md：沒有發現疑似簡體字
```

有疑似簡體字時結束碼為 1，可以接在交件前的檢查腳本或 CI 裡。

行號的意思：文字檔是原檔行號；Office 檔是把內文抽出來之後的行號（大致對應段落、投影片文字框或儲存格的順序），不是 Word 頁碼或 Excel 列號，找位置時用抓到的字搜尋最快。

### 例外詞

繁體本來就這樣寫的詞（「皇后」「王后」「拮据」）已內建在 `ALLOW_WORDS`。人名、品牌等自己的例外，寫在一個文字檔（一行一個詞），用 `--allow` 帶入或設環境變數：

```bash
python3 check_simplified.py 文件.md --allow examples/allow_words.txt
export ZH_TW_ALLOW_FILE=~/my_allow_words.txt
```

### 當 Claude Code hook 用

在 `~/.claude/settings.json` 加一個 PostToolUse hook（matcher 設 `Write|Edit`），指令是：

```bash
python3 /你的路徑/zh-tw-simplified-check/check_simplified.py
```

不帶參數時程式從 stdin 讀 hook JSON，只檢查寫入的 `.md`／`.txt`；有簡體字就回傳 `decision: block` 和原因，模型會看到並自行改正。PostToolUse 是在檔案寫入**之後**才執行，所以它擋不住第一次寫入，只負責把問題回報給模型去改。Codex 的 `apply_patch` hook 也支援（從 patch 內容找檔名）。hook 模式的例外詞只讀 `ZH_TW_ALLOW_FILE` 環境變數。

## 測試

```bash
python3 tests/test_check_simplified.py
```

`examples/` 裡的 `sample_bad.md`、`sample_allow.md`、`allow_words.txt` 故意含簡體字，是測試用的樣本。

## 限制

- 這是字元清單比對，不是簡繁轉換引擎：只抓「只有簡體才有」的字。簡繁同形、但台灣用法不同的詞（例如「信息」「視頻」這類用語差異）抓不到。
- 清單沒收的罕用字會漏判；抓到的字可能是日文或古籍引文，仍需人工判斷。
- 不自動改字，只列出位置。

## 授權

[Apache-2.0](LICENSE)。字元清單有一部分取自 OpenCC，見 [NOTICE](NOTICE)。

## 免責聲明

個人作品，與任職機構無關；檢查結果僅供參考，交付前仍需人工複核。
