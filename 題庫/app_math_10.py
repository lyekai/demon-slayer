import os
import random
import pandas as pd
from flask import Flask, render_template, request, jsonify, session
from dotenv import load_dotenv
import google.generativeai as genai

# 載入 .env 環境變數
load_dotenv()

# 設定 Gemini API
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash-lite')

# 載入題目資料
df = pd.read_csv("高中一年級數學.csv")
df = df.dropna(subset=["題目", "標準答案"])

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "default_secret_key")  # 用於 session 管理

# 初始狀態設定
INITIAL_PLAYER_LIFE = 100
INITIAL_MONSTER_LIFE = 1000
INITIAL_PLAYER_DEF = 0
INITIAL_PLAYER_ATTACK = 25
INITIAL_MONSTER_ATTACK = 40

def init_session():
    """初始化 session 狀態（遊戲開始或重置時呼叫）"""
    session.setdefault("coin", 0)
    session.setdefault("player_life", INITIAL_PLAYER_LIFE)
    session.setdefault("player_def", INITIAL_PLAYER_DEF)
    session.setdefault("player_attack", INITIAL_PLAYER_ATTACK)
    session.setdefault("monster_life", INITIAL_MONSTER_LIFE)
    session.setdefault("monster_attack", INITIAL_MONSTER_ATTACK)

@app.route("/")
def index():
    init_session()
    return render_template("index.html")

@app.route("/get_status")
def get_status():
    init_session()
    return jsonify({
        "coin": session["coin"],
        "player_life": session["player_life"],
        "player_def": session["player_def"],
        "monster_life": session["monster_life"],
        "player_attack": session["player_attack"],
        "monster_attack": session["monster_attack"]
    })
    
@app.route("/set_monster_stage", methods=["POST"])
def set_monster_stage():
    data = request.get_json()
    stage = data.get("stage", 1)
    if stage == 2:
        session["monster_life"] = 2500
        session["monster_attack"] = 70
    else:
        session["monster_life"] = INITIAL_MONSTER_LIFE
        session["monster_attack"] = INITIAL_MONSTER_ATTACK
    session["stage"] = stage
    return jsonify({
        "monster_life": session["monster_life"],
        "monster_attack": session["monster_attack"],
        "stage": stage
    })


@app.route("/update_status", methods=["POST"])
def update_status():
    data = request.get_json()
    player_life = data.get("player_life")
    monster_life = data.get("monster_life")
    if player_life is not None:
        session["player_life"] = max(0, int(player_life))
    if monster_life is not None:
        session["monster_life"] = max(0, int(monster_life))
    return jsonify({
        "player_life": session["player_life"],
        "monster_life": session["monster_life"]
    })

@app.route("/get_question", methods=["GET"])
def get_question():
    question = df.sample(1).iloc[0]
    qtype = question["題型"]
    data = {
        "type": qtype,
        "question": question["題目"],
        "answer": str(question["標準答案"])
    }
    if qtype == "選擇題":
        data.update({
            "choice1": question["選項1."],
            "choice2": question["選項2."],
            "choice3": question["選項3."],
            "choice4": question["選項4."]
        })
    return jsonify(data)

@app.route("/check_answer", methods=["POST"])
def check_answer():
    data = request.get_json()
    user_answer = str(data.get("user_answer"))
    correct_answer = str(data.get("correct_answer"))
    question_text = data.get("question")

    if user_answer == correct_answer:
        return jsonify({
            "correct": True,
            "explanation": "太棒了！答對了！"
        })
    else:
        prompt = (
            f"學生在高中一年級數學課程中回答錯了這題：\n"
            f"「{question_text}」，正確答案是「{correct_answer}」。"
            f"請給一段簡單、口語化的解說，並說明選擇「{correct_answer}」的理由，幫助學生理解。"
            f"注意：若有特殊數學符號請勿輸出$…$等不相關字元，例如根號請輸出√\n"
        )
        response = model.generate_content(prompt)
        return jsonify({
            "correct": False,
            "explanation": response.text
        })

@app.route("/play_coin", methods=["POST"])
def play_coin():
    session["coin"] = session.get("coin", 0) + random.randint(10, 30)
    return jsonify({"coin": session["coin"]})

@app.route("/attack_monster", methods=["POST"])
def attack_monster():
    session["monster_life"] = max(0, session.get("monster_life", INITIAL_MONSTER_LIFE) - session.get("player_attack", INITIAL_PLAYER_ATTACK))
    return jsonify({"monster_life": session["monster_life"]})

@app.route("/play_life", methods=["POST"])
def play_life():
    damage = max(0, session.get("monster_attack", INITIAL_MONSTER_ATTACK) - session.get("player_def", INITIAL_PLAYER_DEF))
    session["player_life"] = max(0, session.get("player_life", INITIAL_PLAYER_LIFE) - damage)
    return jsonify({"player_life": session["player_life"]})

# 升級攻擊力
@app.route("/upgrade_attack", methods=["POST"])
def upgrade_attack():
    cost = 50
    if session.get("coin", 0) >= cost:
        session["coin"] -= cost
        session["player_attack"] = session.get("player_attack", INITIAL_PLAYER_ATTACK) + 5
        return jsonify({
            "success": True,
            "coin": session["coin"],
            "player_attack": session["player_attack"]
        })
    return jsonify({"success": False, "message": "金幣不足"})

# 升級防禦力
@app.route("/upgrade_defense", methods=["POST"])
def upgrade_defense():
    cost = 50
    if session.get("coin", 0) >= cost:
        session["coin"] -= cost
        session["player_def"] = session.get("player_def", INITIAL_PLAYER_DEF) + 3
        return jsonify({
            "success": True,
            "coin": session["coin"],
            "player_def": session["player_def"]
        })
    return jsonify({"success": False, "message": "金幣不足"})

# 回復生命值
@app.route("/restore_life", methods=["POST"])
def restore_life():
    cost = 100
    player_life = session.get("player_life", INITIAL_PLAYER_LIFE)
    if player_life >= INITIAL_PLAYER_LIFE:
        return jsonify({"success": False, "message": "血量已經是滿的"})
    if session.get("coin", 0) < cost:
        return jsonify({"success": False, "message": "金幣不足"})
    session["coin"] -= cost
    session["player_life"] = INITIAL_PLAYER_LIFE
    return jsonify({
        "success": True,
        "coin": session["coin"],
        "player_life": session["player_life"]
    })

# 新增重置遊戲狀態路由
@app.route("/restart", methods=["POST"])
def restart():
    session["coin"] = 0
    session["player_life"] = INITIAL_PLAYER_LIFE
    session["player_def"] = INITIAL_PLAYER_DEF
    session["player_attack"] = INITIAL_PLAYER_ATTACK
    session["monster_life"] = INITIAL_MONSTER_LIFE
    session["monster_attack"] = INITIAL_MONSTER_ATTACK
    return jsonify({
        "coin": session["coin"],
        "player_life": session["player_life"],
        "player_def": session["player_def"],
        "player_attack": session["player_attack"],
        "monster_life": session["monster_life"],
        "monster_attack": session["monster_attack"]
    })

if __name__ == "__main__":
    app.run(debug=True)