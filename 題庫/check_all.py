import os
import pandas as pd
import google.generativeai as genai

# ✅ 設定 Gemini API 金鑰
os.environ["GEMINI_API_KEY"] = "AIzaSyDdBUI09bflxOmX-uDEpCrx-DZg_fofLGU"
genai.configure(api_key=os.environ["GEMINI_API_KEY"])

# ✅ 載入 Gemini 模型
model = genai.GenerativeModel("gemini-2.5-flash-lite")

# ✅ 讀取 CSV 檔案
df = pd.read_csv("國小三年級自然.csv", encoding='utf-8')  # 改 encoding 如有需要

# ✅ 組合題目與標準答案成 prompt 文字
qa_lines = []
for i, row in df.iterrows():
    question = str(row["題目"]).strip()
    correct_answer = str(row["標準答案"]).strip()
    if question and correct_answer:
        qa_lines.append(f"題目{i+1}：{question}\n標準答案：{correct_answer}\n")

# ✅ AI Prompt：針對每一題標準答案，給出說明理由
full_prompt = f"""
你是一位國小自然科老師。以下是國小三年級自然科的是非題，每題附有標準答案（O 或 X）：

你的任務是：
1. 根據題目的敘述與知識背景，說明為什麼這題的標準答案是 O 或 X。
2. 針對每一題提供簡短明確的說明，解釋為什麼這個答案正確。
3. 每題請用以下格式輸出（務必遵守）：

---
題號：<題號>
題目：<題目文字>
標準答案：<O 或 X>
說明：<為什麼是 O 或 X，簡短明確的說明理由>
質疑：(認同/反對)標準答案***反對請註明理由**
---

請依照順序處理所有題目，不要省略題目，不要多出空行。
以下是題目與標準答案：

{''.join(qa_lines)}
"""

print("📘 正在分析每題標準答案的理由，請稍候...")

# ✅ 呼叫 Gemini 進行一次性生成
response = model.generate_content(full_prompt)
reply = response.text.strip()

# ✅ 將說明寫入 result.txt
with open("result.txt", "w", encoding="utf-8") as f:
    f.write("📘 三年級自然第一單元《植物》學習摘要：\n\n")

    # 若要生成摘要內容可以打開這段
    summary_prompt = """
    請以國小三年級程度，根據期中考試自然科題目，說明第一單元「植物」的學習重點，
    包含：葉子的構造（葉片、葉柄、葉脈）、植物的生長條件、觀察植物的方法、
    以及學生常見迷思（例如葉紋和葉脈的混淆）。
    """
    summary_response = model.generate_content(summary_prompt)
    summary_text = summary_response.text.strip()
    f.write(summary_text + "\n\n")

    # 寫入每題說明
    f.write("📄 每題標準答案說明如下：\n")
    f.write(reply + "\n")

print("✅ 分析完成，說明已寫入 result.txt")
