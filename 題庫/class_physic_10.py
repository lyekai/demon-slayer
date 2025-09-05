import os
import streamlit as st
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv

st.set_page_config(
    page_title="高中物理學習目標互動教室",
    page_icon="🔬",
    layout="centered",
    initial_sidebar_state="expanded"
)

st.title("高中物理學習目標互動教室 🔬")
st.markdown("從期中考題自動產生學習目標，並進行互動式教學。")
st.divider()

if "conversation" not in st.session_state:
    st.session_state.conversation = []

if "lesson_started" not in st.session_state:
    st.session_state.lesson_started = False

if "learning_goals" not in st.session_state:
    st.session_state.learning_goals = None

if "teacher_persona" not in st.session_state:
    st.session_state.teacher_persona = None

# --- Gemini API 設定 ---
load_dotenv()
gemini_api_key = os.getenv("GEMINI_API_KEY")

if not gemini_api_key:
    st.error("找不到 Gemini API 金鑰。請在專案根目錄建立 .env 檔案並設定 'GEMINI_API_KEY'。")
    st.stop()

genai.configure(api_key=gemini_api_key)

# 選擇要使用的 Gemini 模型
MODEL_NAME = "gemini-2.5-flash-lite"
try:
    gemini_model = genai.GenerativeModel(MODEL_NAME)
except Exception as e:
    st.error(f"無法載入模型 '{MODEL_NAME}'。錯誤訊息：{e}")
    st.stop()

# --- 資料處理函式 ---
@st.cache_data
def load_data(file_path):
    """載入並快取 CSV 檔案。"""
    try:
        df = pd.read_csv(file_path)
        if '單元' not in df.columns or '題目' not in df.columns:
            st.error("CSV 檔案中找不到 '單元' 或 '題目' 欄位。")
            st.stop()
        return df
    except FileNotFoundError:
        st.error(f"找不到檔案 '{file_path}'。請確認檔案是否存在。")
        st.stop()
    except Exception as e:
        st.error(f"載入 CSV 檔案時發生錯誤：{e}")
        st.stop()

# --- 輔助函式：儲存文字到檔案 ---
def save_to_file(file_path, content):
    """將文字內容儲存到指定的檔案中。"""
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        st.success(f"已成功將學習目標儲存至 {file_path}")
    except Exception as e:
        st.error(f"儲存檔案時發生錯誤：{e}")

# --- 主要應用程式邏輯 ---
def initial_setup():
    """顯示初始的設定介面，以及生成後的學習目標。"""
    file_name = '高中一年級物理.csv'
    if not os.path.exists(file_name):
        st.error(f"錯誤：找不到檔案 '{file_name}'。")
        st.stop()

    df = load_data(file_name)
    unique_units = sorted(df['單元'].unique().tolist())
    
    selected_unit = st.selectbox(
        '請選擇一個單元:',
        options=[""] + unique_units,
        index=0,
        help="選擇一個單元來分析其考題並產生學習目標。"
    )

    # 點擊按鈕生成學習目標
    if selected_unit and st.button('分析考題並產生學習目標', type="primary"):
        unit_questions_df = df[df['單元'] == selected_unit]
        questions = unit_questions_df['題目'].tolist()
        questions_text = "\n".join(questions)
        
        if questions:
            with st.spinner('正在與 Gemini 溝通中...'):
                prompt_for_goals = f"""
                你是高中物理老師。請分析以下關於「{selected_unit}」單元的期中考考題，並根據這些題目所涵蓋的知識點，設計一個完整的課程單元內容。
                你的輸出格式必須是條列式，清楚列出各個小節的學習目標。

                以下是所有相關考題：
                {questions_text}

                請開始設計。
                """
                learning_goals_content = genai.GenerativeModel(MODEL_NAME).generate_content(prompt_for_goals).text
                st.session_state.learning_goals = learning_goals_content
                save_to_file("class.txt", learning_goals_content)
                st.rerun()
        else:
            st.warning("這個單元沒有找到任何題目資料。")
    
    # 在學習目標生成後，將其顯示在介面上
    if st.session_state.learning_goals:
        st.subheader('自動產生的學習目標:')
        st.markdown(st.session_state.learning_goals)
        st.divider()

        if st.button("開始上課", type="secondary"):
            st.session_state.lesson_started = True
            st.session_state.conversation = [] # 清空舊的對話紀錄
            st.rerun()

def chat_interface():
    """顯示互動式教學介面。"""
    st.header("互動教室：與老師對話")

    # 將學習目標顯示在這裡，確保課程開始後也能看到
    if st.session_state.learning_goals:
        st.subheader('本次課程的學習目標:')
        st.markdown(st.session_state.learning_goals)
        st.divider()

    # 選擇老師風格
    st.subheader("請選擇老師的風格：")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("幽默", help="老師會用有趣的方式上課。"):
            st.session_state.teacher_persona = "幽默"
            st.rerun()
    with col2:
        if st.button("嚴肅", help="老師會以嚴謹的態度授課。"):
            st.session_state.teacher_persona = "嚴肅"
            st.rerun()
    with col3:
        if st.button("認真", help="老師會專注於知識點，深入講解。"):
            st.session_state.teacher_persona = "認真"
            st.rerun()

    if st.session_state.teacher_persona:
        st.info(f"你選擇了 {st.session_state.teacher_persona} 風格的老師。")

        # 檢查是否為新課程，如果是，則讓老師自動開始對話
        if not st.session_state.conversation:
            with st.spinner("老師正在準備課程中..."):
                # 準備給 Gemini 的第一個提示詞，讓老師介紹自己和課程
                intro_prompt = f"""
                你現在是一位高中物理老師，你的名字叫做Molly，你的學生叫做至浩，你的教學風格是：{st.session_state.teacher_persona}。
                本次課程的學習目標如下：
                {st.session_state.learning_goals}

                請根據這些學習目標，以你的風格向學生打招呼，並簡要介紹今天第一個要學習的主題。接著，提出一個問題來開啟課程。請直接開始教學，不需要等學生說話。
                """
                try:
                    response = genai.GenerativeModel(MODEL_NAME).generate_content(intro_prompt)
                    teacher_response = response.text
                    st.session_state.conversation.append({"role": "model", "content": teacher_response})
                    st.rerun()
                except Exception as e:
                    st.error(f"Gemini API 呼叫失敗。錯誤訊息：{e}")
                    st.session_state.conversation.append({"role": "model", "content": "發生錯誤，無法開始教學。請稍後再試。"})
                    st.rerun()

    # 顯示對話歷史
    for message in st.session_state.conversation:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # 處理學生輸入
    if st.session_state.teacher_persona and st.session_state.conversation:
        if prompt := st.chat_input("輸入你的回覆..."):
            st.session_state.conversation.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # 準備給 Gemini 的提示詞
            system_prompt = f"""
            你現在是一位高中物理老師，正在進行互動式教學。
            你的教學風格是：{st.session_state.teacher_persona}。
            本次課程的學習目標如下：
            {st.session_state.learning_goals}

            請根據學習目標，循序漸進地講解課程內容。每講完一個小節，請提出一個問題來檢查學生的理解。當學生回答後，請給予適當的回饋並繼續下一小節的課程。
            """

            # 轉換對話歷史為 Gemini API 期望的格式
            formatted_conversation = []
            # 將系統提示詞附加到第一則使用者訊息中
            formatted_conversation.append({
                "role": "user",
                "parts": [{"text": f"{system_prompt}\n\n{st.session_state.conversation[0]['content']}"}]
            })
            # 將後續對話訊息轉換為正確格式
            for message in st.session_state.conversation[1:]:
                formatted_conversation.append({
                    "role": message["role"],
                    "parts": [{"text": message["content"]}]
                })
            
            # 呼叫 Gemini API
            with st.spinner("老師正在思考..."):
                try:
                    response = genai.GenerativeModel(MODEL_NAME).generate_content(formatted_conversation)
                    teacher_response = response.text
                    st.session_state.conversation.append({"role": "model", "content": teacher_response})
                    with st.chat_message("model"):
                        st.markdown(teacher_response)
                except Exception as e:
                    st.error(f"Gemini API 呼叫失敗。錯誤訊息：{e}")
                    st.session_state.conversation.append({"role": "model", "content": "發生錯誤，無法繼續教學。請稍後再試。"})
                    with st.chat_message("model"):
                        st.markdown("發生錯誤，無法繼續教學。請稍後再試。")
    elif st.session_state.teacher_persona:
        # 如果選了老師風格但還沒開始對話，這裡不顯示 chat_input
        pass
    else:
        st.warning("請先選擇老師風格。")

if __name__ == "__main__":
    if not st.session_state.lesson_started:
        initial_setup()
    else:
        chat_interface()