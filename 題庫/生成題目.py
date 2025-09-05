import os
import pandas as pd
import google.generativeai as genai
import re

# 1. 設定 Gemini API Key
os.environ["GEMINI_API_KEY"] = "AIzaSyDdBUI09bflxOmX-uDEpCrx-DZg_fofLGU"
genai.configure(api_key=os.environ["GEMINI_API_KEY"])

# 2. 載入模型
model = genai.GenerativeModel("gemini-2.5-flash-lite")

# 3. 讀取原始題庫 CSV（100題）
df = pd.read_csv("國小三年級自然.csv", encoding="utf-8").dropna(subset=["題目", "標準答案"])
print(f"讀取題目數：{len(df)}")

# 4. 準備題目列表文字
qa_lines = [f"題號{i+1}：{row['題目']}" for i, row in df.iterrows()]

# 5. Step1: 生成該單元教學內容摘要
summary_prompt = f"""
你是一位國小三年級自然科老師。以下是該單元的 {len(df)} 題是非題題目：

{chr(10).join(qa_lines)}

請根據以上題目內容判斷這份考卷所屬的自然科單元主題，並撰寫一份詳細的教學內容摘要，內容須包含：
- 單元名稱與主題重點
- 重要核心概念（例如植物的構造、生長條件、觀察方法等）
- 學生常見的迷思與錯誤理解
- 教學建議加強重點

請以「國小三年級學生能理解的程度」撰寫，語氣親切且容易理解。
"""

print("📘 生成單元教學內容摘要...")
summary_response = model.generate_content(summary_prompt)
summary_text = summary_response.text.strip()
print("摘要生成完成。")

# 6. Step2: 根據教學內容摘要，請 Gemini 仿照原題風格產生 300 題是非題與標準答案（O/X）
gen_prompt = f"""
你是一位國小三年級自然科老師。根據以下教學內容摘要，請仿照原始題目風格，產生 300 題新的是非題，並附上標準答案（O 或 X）。

教學內容摘要：
{summary_text}

請輸出格式如下，題號從1開始：
題號1：<題目文字>
答案：O 或 X

題號2：<題目文字>
答案：O 或 X

...

請確保題目內容符合教學摘要，題目用詞淺顯易懂，適合國小三年級學生。
"""

print("🧠 生成 300 題新的是非題中，請稍候...")
gen_response = model.generate_content(gen_prompt)
gen_text = gen_response.text.strip()
print("300題生成完成。")

# 7. 解析 Gemini 輸出，拆成題目與答案
# 先分塊：以「題號」開頭分段，避免貪婪匹配錯誤
pattern_blocks = r"(題號\s*\d+：.+?)(?=題號\s*\d+：|$)"
blocks = re.findall(pattern_blocks, gen_text, re.DOTALL)

matches = []
for block in blocks:
    q_match = re.search(r"題號\s*\d+：(.+?)\n答案：\s*([OoXx])", block, re.DOTALL)
    if q_match:
        question = q_match.group(1).strip()
        answer = q_match.group(2).upper()
        matches.append((question, answer))

if len(matches) < 300:
    print(f"警告：解析到的題數不足，僅解析到 {len(matches)} 題")
    print("以下為前500字 Gemini 輸出，方便檢查格式：\n")
    print(gen_text[:500])

# 8. 建立 DataFrame 輸出 CSV
new_df = pd.DataFrame(matches, columns=["題目", "標準答案"])
new_df.index += 1  # 題號從1開始（索引）

new_df.to_csv("test.csv", index=False, encoding="utf-8-sig")
print("✅ test.csv 生成完成，包含題目與標準答案兩欄")
