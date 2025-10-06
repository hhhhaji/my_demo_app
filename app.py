import streamlit as st
import requests
import pandas as pd

# === 讀取 ICD-10 CSV ===
df = pd.read_csv("ICD10_2014_2023_comparison.csv")
df.columns = df.columns.str.strip()

# 去掉 NaN，確保疾病名稱都是字串
df = df.dropna(subset=["2014_ICD10_CM_中文名稱", "2023_ICD10_CM_中文名稱"])

# 建立字典（只保留字串 key）
icd_dict_2014 = {k: v for k, v in zip(df["2014_ICD10_CM_中文名稱"], df["2014_ICD10_CM"]) if isinstance(k, str)}
icd_dict_2023 = {k: v for k, v in zip(df["2023_ICD10_CM_中文名稱"], df["2023_ICD10_CM"]) if isinstance(k, str)}

# === LM Studio API 設定 ===
url = "http://localhost:1234/v1/chat/completions"
model_name = "cl3"   # 你在 LM Studio 載入的模型名稱

# === 查詢函式 ===
def query(disease, version="2014"):
    if version == "2014":
        icd = icd_dict_2014.get(disease, "未找到代碼")
    else:
        icd = icd_dict_2023.get(disease, "未找到代碼")

    prompt = f"""
你是一位台灣地區的醫療知識助手。請提供以下資訊：
1. 疾病簡介
2. 常見症狀
3. 可能病因或風險因子
4. 基本照護與就醫建議
請強調這不是診斷，只是資訊參考。
疾病輸入：「{disease}」
ICD-10 {version} 代碼：{icd}
"""

    payload = {"model": model_name, "messages": [{"role": "user", "content": prompt}]}
    r = requests.post(url, json=payload)
    return icd, r.json()["choices"][0]["message"]["content"]

# === Streamlit 介面 ===
st.title("🏥 本地醫療知識查詢系統")
st.caption("⚠️ 本系統僅供資訊參考，不能取代專業醫師診斷。")

# 選擇 ICD 版本
version = st.radio("選擇 ICD-10 版本", ["2014", "2023"], horizontal=True)

# 下拉選單（依版本切換，已過濾 NaN）
if version == "2014":
    disease_options = [""] + sorted([k for k in icd_dict_2014.keys() if isinstance(k, str)])
else:
    disease_options = [""] + sorted([k for k in icd_dict_2023.keys() if isinstance(k, str)])

disease_select = st.selectbox("請從清單選擇疾病名稱", disease_options)

# 自由輸入
disease_input = st.text_input("或自行輸入疾病名稱（支援中英文）")

# 最終疾病名稱（優先使用輸入框）
disease = disease_input.strip() if disease_input.strip() else disease_select

if st.button("查詢") and disease:
    with st.spinner("查詢中，請稍候..."):
        try:
            icd_code, result = query(disease, version)
            st.subheader("📌 查詢結果")
            st.write(f"**ICD-10 {version} 代碼：** {icd_code}")
            st.write(result)
        except Exception as e:
            st.error(f"查詢失敗：{e}")

