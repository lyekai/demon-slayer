import os
import pandas as pd
import google.generativeai as genai

# ✅ 設定 Gemini API 金鑰
os.environ["GEMINI_API_KEY"] = "AIzaSyDdBUI09bflxOmX-uDEpCrx-DZg_fofLGU"
genai.configure(api_key=os.environ["GEMINI_API_KEY"])

# ✅ 載入 Gemini 模型
model = genai.GenerativeModel("gemini-2.5-flash")

# ✅ 讀取 CSV 檔案
df = pd.read_csv("國小三年級自然.csv", encoding='utf-8')  # 根據需要改成 utf-8-sig 或 big5

# ✅ 儲存錯誤題目
errors = []

# ✅ 處理每一筆資料（跳過空值）
for i, row in df.iterrows():
    try:
        question = str(row["題目"]).strip()
        user_answer = str(row["答案"]).strip()

        if not question or not user_answer:
            continue

        prompt = f"""
你是一位國小自然科老師，請根據三年級自然課本內容，判斷下列是非題的正確答案（O 或 X），並簡短解釋原因。
題目：{question}
學生的答案是：{user_answer}
請你回覆以下格式：
正確答案：（O或X）
說明：（簡短解釋）
        """

        response = model.generate_content(prompt)
        reply = response.text.strip()

        # 嘗試解析 Gemini 回覆
        correct_line = [line for line in reply.splitlines() if "正確答案：" in line][0]
        explain_line = [line for line in reply.splitlines() if "說明：" in line][0]

        correct_answer = correct_line.replace("正確答案：", "").strip()
        explanation = explain_line.replace("說明：", "").strip()

        # 比對學生答案
        if correct_answer != user_answer:
            errors.append({
                "題號": i + 1,
                "題目": question,
                "學生答案": user_answer,
                "正確答案": correct_answer,
                "說明": explanation
            })

    except Exception as e:
        print(f"⚠️ 第{i+1}題處理失敗：{e}")
        continue

# ✅ 顯示錯題或全對訊息
if errors:
    print("❌ 發現錯題如下：\n")
    for err in errors:
        print(f"第{err['題號']}題：{err['題目']}")
        print(f"學生答案：{err['學生答案']} → 正確答案：{err['正確答案']}")
        print(f"說明：{err['說明']}\n")
else:
    print("✅ 恭喜，所有題目皆正確！")

# ✅ 建立植物單元摘要
summary_prompt = """
請以國小三年級程度，簡單說明自然科第一單元「植物」的重點內容，包含葉子的構造（如葉片、葉柄、葉脈）、植物的生長條件、觀察植物的方法，以及常見迷思（例如葉紋和葉脈的混淆）
"""

summary_response = model.generate_content(summary_prompt)
summary_text = summary_response.text.strip()

# ✅ 輸出成檔案
with open("result.txt", "w", encoding="utf-8") as f:
    f.write("📘 三年級自然第一單元《植物》學習摘要：\n")
    f.write(summary_text + "\n\n")

    if errors:
        f.write("❌ 以下為錯誤題目分析：\n")
        for err in errors:
            f.write(f"\n第{err['題號']}題：{err['題目']}\n")
            f.write(f"學生答案：{err['學生答案']} → 正確答案：{err['正確答案']}\n")
            f.write(f"說明：{err['說明']}\n")
    else:
        f.write("✅ 所有題目皆正確，無錯題！")

print("📄 分析完成，結果已寫入 result.txt")