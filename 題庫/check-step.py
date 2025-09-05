import os
import pandas as pd
import google.generativeai as genai
from tqdm import tqdm

# ✅ 設定 Gemini API 金鑰
os.environ["GEMINI_API_KEY"] = "AIzaSyDdBUI09bflxOmX-uDEpCrx-DZg_fofLGU"
genai.configure(api_key=os.environ["GEMINI_API_KEY"])

# ✅ 載入 Gemini 模型
model = genai.GenerativeModel("gemini-2.5-flash-lite")

# ✅ 載入 Excel 檔案
df = pd.read_excel("國小三年級自然.xlsx", engine='openpyxl')

# ✅ 儲存錯誤題目
errors = []

# ✅ 檢查第2列至第11列（只處理 10 題），加入 tqdm 進度條
for i in tqdm(range(21, 31), desc="處理進度"):
    try:
        question = str(df.iloc[i, 2]).strip()      # C欄
        user_answer = str(df.iloc[i, 8]).strip()   # I欄

        if not question or not user_answer:
            continue

        prompt = f"""
你是一位國小自然科老師，請根據三年級自然課本內容，判斷下列是非題的正確答案，若敘述正確選O，錯誤選X，如你的答案與預設答案不同，簡短解釋原因，若相同則該題跳過。
題目：{question}
試題的答案是：{user_answer}
請你回覆以下格式：
正確答案：（O或X）
說明：（簡短解釋）
        """

        response = model.generate_content(prompt)

        # 安全解析回應
        if response.parts and len(response.parts) > 0:
            reply = "".join([part.text for part in response.parts]).strip()
        else:
            print(f"⚠️ 第{i+1}題回應為空，略過")
            continue

        correct_line = [line for line in reply.splitlines() if "正確答案：" in line]
        explain_line = [line for line in reply.splitlines() if "說明：" in line]

        if not correct_line or not explain_line:
            print(f"⚠️ 第{i+1}題回覆格式不正確，內容：\n{reply}\n跳過此題")
            continue

        correct_answer = correct_line[0].replace("正確答案：", "").strip()
        explanation = explain_line[0].replace("說明：", "").strip()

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

# ✅ 顯示錯題或正確結果
if errors:
    print("\n❌ 發現錯題如下：\n")
    for err in errors:
        print(f"第{err['題號']}題：{err['題目']}")
        print(f"學生答案：{err['學生答案']} → 正確答案：{err['正確答案']}")
        print(f"說明：{err['說明']}\n")
else:
    print("\n✅ 前50題皆正確！")

# ✅ 生成摘要（仍保留）
summary_prompt = """
請以國小三年級程度，簡單說明自然科第一單元「植物」的重點內容，包含葉子的構造（如葉片、葉柄、葉脈）、植物的生長條件、觀察植物的方法，以及常見迷思（例如葉紋和葉脈的混淆）
"""
summary_response = model.generate_content(summary_prompt)

if summary_response.parts and len(summary_response.parts) > 0:
    summary_text = "".join([part.text for part in summary_response.parts]).strip()
else:
    summary_text = "⚠️ 未產生摘要內容。"

# ✅ 輸出到 result.txt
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
        f.write("✅ 前10題皆正確，無錯題！")

print("\n📄 分析完成（僅處理第1～10題），結果已寫入 result.txt")


