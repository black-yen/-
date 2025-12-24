import streamlit as st
import pandas as pd
from datetime import date

# --- 1. 初始化資料與狀態 ---
# 我們使用 session_state 來模擬資料庫，這樣管理者改了數字，教練那邊會立刻變

# 預設的費率表 (如果系統第一次跑，會用這個)
DEFAULT_RATES = {
    "主教": {"基礎": 180, "進階": 195, "高級": 240, "速樁": 240},
    "實習主教": {"基礎": 140, "進階": 155, "高級": 190, "速樁": 190},
    "助教": {"基礎": 400, "進階": 400, "高級": 400, "進高合": 500, "速樁": 600},
    "實習助教": {"基礎": 200, "進階": 200, "高級": 200, "進高合": 300, "速樁": 300}
}

# 將費率載入 session_state (記憶體)
if 'current_rates' not in st.session_state:
    st.session_state['current_rates'] = DEFAULT_RATES

if 'salary_records' not in st.session_state:
    st.session_state['salary_records'] = []

# --- 2. 介面設定 ---
st.set_page_config(page_title="薪資系統 (分級版)", page_icon="🔐")

# --- 3. 側邊欄：身份切換 ---
with st.sidebar:
    st.header("🔐 身份登入")
    user_role = st.radio("請選擇您的身份：", ["👨‍🏫 教練 (員工)", "🛠️ 管理者 (老闆)"])
    
    st.divider()
    if user_role == "🛠️ 管理者 (老闆)":
        password = st.text_input("請輸入管理者密碼", type="password")
        is_admin = (password == "1234") # 預設密碼是 1234
        if not is_admin and password:
            st.error("密碼錯誤！")
    else:
        is_admin = False

# ==========================================
# 🔴 場景 A：管理者模式 (修改薪資)
# ==========================================
if is_admin:
    st.title("🛠️ 後台管理系統")
    st.success("登入成功！您可以在此調整薪資費率。")
    
    st.subheader("1. 調整薪資費率")
    st.info("直接點擊表格內的數字即可修改，改完按 Enter。")

    # 將字典轉換成 DataFrame 讓管理者編輯
    # 為了方便編輯，我們轉置表格 (Rows=職位, Cols=班級)
    df_rates = pd.DataFrame(st.session_state['current_rates']).T
    
    # 顯示可編輯的表格 (Data Editor)
    edited_df = st.data_editor(df_rates, use_container_width=True)

    # 儲存按鈕
    if st.button("💾 儲存設定"):
        # 將編輯後的表格轉回字典格式存入系統
        st.session_state['current_rates'] = edited_df.to_dict()
        st.toast("費率已更新！教練端的計算公式已同步變更。")

    st.divider()
    st.subheader("2. 查看所有教練紀錄")
    if st.session_state['salary_records']:
        all_records = pd.DataFrame(st.session_state['salary_records'])
        st.dataframe(all_records, use_container_width=True)
        
        # 計算總發放金額
        total_payout = all_records["總金額"].sum()
        st.metric("本月累積發放薪資", f"${total_payout:,}")
    else:
        st.write("目前尚無任何打卡紀錄。")

# ==========================================
# 🟢 場景 B：教練模式 (只能填寫)
# ==========================================
elif user_role == "👨‍🏫 教練 (員工)":
    st.title("🤖 薪資紀錄小幫手")
    st.caption("請回答問題，我幫你算今天的薪水。")
    
    # --- 讀取最新的費率 ---
    # 注意：這裡讀取的是 session_state，所以管理者剛改完，這裡就會變
    CURRENT_RATES = st.session_state['current_rates']

    # Q1
    st.subheader("Q1. 基本資料")
    col1, col2 = st.columns(2)
    with col1:
        coach_name = st.text_input("您的名字", "莊祥霖")
    with col2:
        my_role = st.selectbox("您的職位", ["主教", "實習主教", "助教", "實習助教"])

    # Q2
    st.subheader("Q2. 課程資料")
    c1, c2 = st.columns(2)
    with c1:
        r_date = st.date_input("日期", date.today())
    with c2:
        # 這裡動態抓取該職位有哪些班級種類 (防止管理者亂加欄位後這邊沒更新)
        available_classes = list(CURRENT_RATES[my_role].keys())
        my_class = st.selectbox("班級類型", available_classes)

    # Q3 計算
    st.subheader("Q3. 上課狀況")
    salary = 0
    count = 0
    
    # 取得單價 (從管理者設定的表中)
    unit_price = CURRENT_RATES[my_role][my_class]

    if "主教" in my_role:
        count = st.number_input(f"【{my_class}】來了多少學生？", min_value=0, value=0)
        salary = count * unit_price
        st.info(f"💰 目前設定：{my_role}/{my_class} 每人 ${unit_price}")
        if count > 0:
            st.write(f"試算：{count} 人 x ${unit_price} = **${salary}**")
    else:
        st.info(f"💰 目前設定：{my_role}/{my_class} 固定薪資 ${unit_price}")
        salary = unit_price

    # 結算
    if st.button("✅ 送出紀錄"):
        new_data = {
            "日期": r_date,
            "姓名": coach_name,
            "職位": my_role,
            "班級": my_class,
            "數據(人/堂)": count if "主教" in my_role else 1,
            "總金額": salary
        }
        st.session_state['salary_records'].append(new_data)
        st.success(f"已紀錄！金額 ${salary}")

# ==========================================
# 🔴 場景 C：未登入 (管理者選了但密碼錯)
# ==========================================
else:
    st.warning("⚠️ 請輸入正確的管理者密碼 (預設: 1234)")