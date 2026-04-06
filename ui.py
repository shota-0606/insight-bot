import streamlit as st
import requests

st.set_page_config(page_title="AIチャット分析", layout="wide")

st.title("📊 顧客インサイト分析ダッシュボード")

# -----------------------
# 入力エリア
# -----------------------
st.header("💬 チャット")

user_input = st.text_input("メッセージを入力")

if st.button("送信"):
    res = requests.post(
        "http://localhost:8000/chat",
        json={"text": user_input}
    )

    data = res.json()

    st.subheader("🤖 AIの回答")
    st.write(data["reply"])

    st.subheader("📊 分析結果")

    # 👇 感情に応じた表示（追加）
    if data["sentiment"] == "negative":
        st.error("⚠️ ネガティブな問い合わせです")
    elif data["sentiment"] == "positive":
        st.success("😊 ポジティブなフィードバックです")
    else:
        st.info("😐 中立的な問い合わせです")

    st.write(f"カテゴリ: {data['category']}")
    st.write(f"優先度: {data['priority']}")
    st.write(f"課題: {data['issue']}")
    st.write(f"ニーズ: {data['need']}")

# -----------------------
# 分析エリア
# -----------------------
st.header("📊 分析ダッシュボード")

if st.button("分析を更新"):
    res = requests.get("http://localhost:8000/analysis")
    data = res.json()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("カテゴリ分布")
        st.bar_chart(data["category_counts"])

    with col2:
        st.subheader("ニーズ分布")
        st.bar_chart(data["need_counts"])

    st.subheader("ネガティブ件数")
    st.metric(label="件数", value=data["negative_count"])  # 👈 見た目強化

    st.subheader("改善提案")
    st.success(data["suggestion"])  # 👈 見た目強化