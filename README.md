## 專案說明

- 專案為全家自動化推播模組分析，實作 sftp 與 後台推播兩種
- 專案目前有 api 與 job

## 專案建置

1. 安裝 [python](https://www.python.org/downloads/ "下載連結")，注意安裝時勾選 pip 與添加 python 環境變數路徑
2. 安裝專案所需的套件
   ```bash
   pip install -r requirements.txt
   ```

### 註記

- main.py: 程式起始點
- dict.txt: 補充辭典
- dict.segment.txt: 補充辭典含權重與詞性(但權重與詞性可能不太正確)
- requirements.txt: 套件清單

### 問題排解

- 安裝 python 會自行安裝 pip，若 pip 無法使用大概率是電腦環境變數沒配置 python 路徑
