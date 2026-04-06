import json
from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel
from openai import OpenAI

app = FastAPI()

client = OpenAI(api_key="OPENAI_API_KEY")

class Message(BaseModel):
    text: str

# -----------------------
# 感情分析
# -----------------------
def analyze_sentiment(text: str) -> str:
    try:
        res = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "感情を必ずpositive, neutral, negativeのどれか1語で答えてください"
                },
                {"role": "user", "content": text}
            ]
        )
        sentiment = res.choices[0].message.content.strip().lower()

        if sentiment not in ["positive", "neutral", "negative"]:
            return "neutral"

        return sentiment
    except:
        return "neutral"


# -----------------------
# カテゴリ分類
# -----------------------
def classify_category(text: str) -> str:
    text = text.lower()

    if "ログイン" in text or "login" in text:
        return "login"
    elif "エラー" in text or "error" in text:
        return "error"
    elif "パスワード" in text or "password" in text:
        return "password"
    elif "登録" in text or "signup" in text:
        return "signup"
    elif "支払い" in text or "payment" in text:
        return "payment"
    else:
        return "other"


# -----------------------
# 優先度判定
# -----------------------
def detect_priority(text: str) -> str:
    if "至急" in text or "使えない" in text or "緊急" in text:
        return "high"
    elif "少し不便" in text:
        return "low"
    else:
        return "medium"


# -----------------------
# 課題抽出（NEW）
# -----------------------
def extract_issue(text: str) -> str:
    try:
        res = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "ユーザーの発言から課題を一文で要約してください"
                },
                {"role": "user", "content": text}
            ]
        )
        return res.choices[0].message.content.strip()
    except:
        return "不明"


# -----------------------
# ニーズ分類（NEW）
# -----------------------
def detect_need(text: str) -> str:
    try:
        res = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "以下をfunctional, usability, performance, costのどれかで分類してください"
                },
                {"role": "user", "content": text}
            ]
        )
        return res.choices[0].message.content.strip()
    except:
        return "other"


# -----------------------
# チャットAPI
# -----------------------
@app.post("/chat")
def chat(msg: Message):
    try:
        # AI応答
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "あなたはSaaSのサポート担当です"},
                {"role": "user", "content": msg.text}
            ]
        )

        reply = response.choices[0].message.content

        # 分析
        category = classify_category(msg.text)
        sentiment = analyze_sentiment(msg.text)
        priority = detect_priority(msg.text)
        issue = extract_issue(msg.text)       # ★追加
        need = detect_need(msg.text)          # ★追加

        escalate = len(msg.text) > 50 or category == "other"
        unknown = category == "other"

        # ログ
        log = {
            "user": msg.text,
            "ai": reply,
            "category": category,
            "sentiment": sentiment,
            "priority": priority,
            "issue": issue,       # ★追加
            "need": need,         # ★追加
            "escalate": escalate,
            "unknown": unknown,
            "time": datetime.now().isoformat()
        }

        # JSON読み込み
        try:
            with open("chat_log.json", "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            data = []

        data.append(log)

        # 保存
        with open("chat_log.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return {
            "reply": reply,
            "category": category,
            "sentiment": sentiment,
            "priority": priority,
            "issue": issue,
            "need": need,
            "escalate": escalate
        }

    except Exception as e:
        return {"error": str(e)}


# -----------------------
# 分析API（強化版）
# -----------------------
@app.get("/analysis")
def analysis():
    try:
        with open("chat_log.json", "r", encoding="utf-8") as f:
            data = json.load(f)

        category_count = {}
        need_count = {}
        negative_count = 0

        for log in data:
            category = log.get("category", "other")
            need = log.get("need", "other")
            sentiment = log.get("sentiment", "neutral")

            category_count[category] = category_count.get(category, 0) + 1
            need_count[need] = need_count.get(need, 0) + 1

            if sentiment == "negative":
                negative_count += 1

        most_common_category = max(category_count, key=category_count.get)
        most_common_need = max(need_count, key=need_count.get)

        # 改善提案（超重要）
        ai_response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "あなたは優秀なSaaSコンサルタントです"},
                {
                    "role": "user",
                    "content": f"""
                    最も多いカテゴリは {most_common_category} です。
                    最も多いニーズは {most_common_need} です。
                    ネガティブな問い合わせは {negative_count} 件あります。
                    改善案を簡潔に教えてください。
                    """
                }
            ]
        )

        suggestion = ai_response.choices[0].message.content

        return {
            "category_counts": category_count,
            "need_counts": need_count,
            "most_common_category": most_common_category,
            "most_common_need": most_common_need,
            "negative_count": negative_count,
            "suggestion": suggestion
        }

    except Exception as e:
        return {"error": str(e)}