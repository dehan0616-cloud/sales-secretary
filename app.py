import streamlit as st
import pandas as pd
import os
import datetime

# --- 🎨 介面設定 ---
st.set_page_config(
    page_title="龍廷建設 - 智能代銷中控台",
    page_icon="🏙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 檔案設定 ---
CLIENT_FILE = "clients.csv"
PROJECT_FILE = "projects.csv"
UNIT_FILE = "units.csv"
ORDER_FILE = "orders.csv"
TASK_FILE = "tasks.csv"

# --- 核心功能：讀取與寫入 ---
def load_data(filename, columns):
    if os.path.exists(filename):
        try:
            df = pd.read_csv(filename)
            for col in columns:
                if col not in df.columns:
                    df[col] = ""
            df = df.fillna("")
            return df
        except:
            return pd.DataFrame(columns=columns)
    else:
        return pd.DataFrame(columns=columns)

def save_data(df, filename):
    df.to_csv(filename, index=False)

# --- 讀取資料 ---
df_c = load_data(CLIENT_FILE, ["姓名", "電話", "建案", "狀態", "來源", "居住區域", "購屋意願", "職業", "備註"])
df_p = load_data(PROJECT_FILE, ["建案名稱", "基地位置", "總戶數", "開賣日期", "狀態"])
df_u = load_data(UNIT_FILE, ["建案", "戶別", "樓層", "坪數", "格局", "表價", "底價", "狀態", "買方"])
df_o = load_data(ORDER_FILE, ["成交日期", "客戶", "建案", "戶別", "總價", "訂金", "簽約金", "繳款狀態"])
df_t = load_data(TASK_FILE, ["日期", "時間", "事項", "客戶", "類型", "狀態"])

# --- 側邊欄 ---
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/1018/1018663.png", width=80)
st.sidebar.title("代銷中控台")
st.sidebar.caption("版本: V10.0 (穩定修復版)")

menu = st.sidebar.radio("功能導航", 
    ["📊 戰情總覽", "🏙️ 建案與銷控", "📝 客戶管理", "✍️ 成交與合約", "💰 財務跟催", "📅 行程管家"],
)

# --- 1. 戰情總覽 ---
if menu == "📊 戰情總覽":
    st.title("📊 銷售戰情室")
    
    col1, col2, col3, col4 = st.columns(4)
    total_sales = pd.to_numeric(df_o['總價'], errors='coerce').sum()
    col1.metric("總來客數", f"{len(df_c)} 人")
    col2.metric("總庫存", f"{len(df_u)} 戶")
    col3.metric("已成交", f"{len(df_o)} 戶")
    col4.metric("總銷金額", f"${int(total_sales/10000):,} 萬")
    
    st.divider()
    
    # 今日任務
    st.markdown("### 🔔 今日待辦")
    today = str(datetime.date.today())
    tasks = df_t[(df_t["日期"] == today) & (df_t["狀態"] != "已完成")]
    if not tasks.empty:
        for i, task in tasks.iterrows():
            st.warning(f"⏰ **{task['時間']}** | {task['類型']}：{task['事項']} (客戶: {task['客戶']})")
    else:
        st.success("🍵 今日無緊急待辦。")

# --- 2. 建案與銷控 ---
elif menu == "🏙️ 建案與銷控":
    st.title("🏙️ 建案與銷控中心")
    
    tab1, tab2, tab3 = st.tabs(["🔲 戶別銷控表", "➕ 新增戶別/建案", "🔧 修改與刪除"])
    
    # -- 1. 銷控表 --
    with tab1:
        if df_p.empty:
            st.warning("請先新增建案！")
        else:
            projs = [str(x) for x in df_p["建案名稱"].unique() if str(x).strip() != ""]
            target_proj = st.selectbox("選擇建案", projs)
            proj_units = df_u[df_u["建案"] == target_proj]
            
            if proj_units.empty:
                st.info("尚無戶別資料。")
            else:
                try:
                    proj_units["樓層"] = pd.to_numeric(proj_units["樓層"], errors='coerce')
                    grid_df = proj_units.pivot_table(index="樓層", columns="戶別", values="狀態", aggfunc="first")
                    grid_df = grid_df.sort_index(ascending=False)
                    st.dataframe(grid_df, use_container_width=True, height=500)
                    st.caption("🔴 已售 | 🟢 可售 | 🟡 保留")
                except:
                    st.dataframe(proj_units)

    # -- 2. 新增區 --
    with tab2:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("🏗️ 新增建案")
            with st.form("add_p"):
                p_name = st.text_input("建案名稱")
                p_loc = st.text_input("基地位置")
                p_units = st.number_input("總戶數", value=100)
                p_date = st.date_input("開賣日期", datetime.date.today())
                if st.form_submit_button("確認開案"):
                    new_proj = pd.DataFrame([{"建案名稱": p_name, "基地位置": p_loc, "總戶數": p_units, "開賣日期": str(p_date), "狀態": "銷售中"}])
                    df_p = pd.concat([df_p, new_proj], ignore_index=True)
                    save_data(df_p, PROJECT_FILE)
                    st.success("建案已新增！")
                    st.rerun()
        
        with c2:
            st.subheader("➕ 新增戶別")
            with st.form("add_u"):
                projs = [str(x) for x in df_p["建案名稱"].unique() if str(x).strip() != ""]
                u_proj = st.selectbox("所屬建案", projs if projs else ["無"])
                u_n = st.text_input("戶別 (如 A1)")
                u_f = st.number_input("樓層", value=1)
                u_p = st.number_input("表價 (萬)", value=1000)
                if st.form_submit_button("新增戶別"):
                    if u_proj != "無":
                        new_u = pd.DataFrame([{"建案": u_proj, "戶別": u_n, "樓層": u_f, "表價": u_p, "狀態": "🟢 可售", "買方": "", "坪數": 30, "格局": "3房", "底價": 900}])
                        df_u = pd.concat([df_u, new_u], ignore_index=True)
                        save_data(df_u, UNIT_FILE)
                        st.success(f"{u_n} 已新增！")
                        st.rerun()

    # -- 3. 修改刪除區 --
    with tab3:
        st.subheader("🔧 修改或刪除戶別資料")
        projs = [str(x) for x in df_p["建案名稱"].unique() if str(x).strip() != ""]
        edit_proj = st.selectbox("編輯-選擇建案", projs if projs else ["無"], key="edit_proj_sel")
        
        if edit_proj != "無":
            units_in_proj = df_u[df_u["建案"] == edit_proj]
            unit_names = units_in_proj["戶別"].unique().tolist()
            edit_unit_name = st.selectbox("選擇要編輯的戶別", unit_names, key="edit_unit_sel")
            
            if edit_unit_name:
                mask = (df_u["建案"] == edit_proj) & (df_u["戶別"] == edit_unit_name)
                current_data = df_u[mask].iloc[0]
                
                with st.form("edit_unit_form"):
                    c1, c2, c3 = st.columns(3)
                    new_floor = c1.number_input("樓層", value=int(current_data["樓層"]))
                    new_price = c2.number_input("表價 (萬)", value=float(current_data["表價"]))
                    
                    # === 🟢 這裡加了防呆修正 (戶別) ===
                    # 檢查目前的狀態是不是合法的選項，如果不是，就選第一個
                    unit_opts = ["🟢 可售", "🟡 保留", "🔴 已售"]
                    curr_st = current_data["狀態"]
                    st_idx = unit_opts.index(curr_st) if curr_st in unit_opts else 0
                    
                    new_status = c3.selectbox("狀態", unit_opts, index=st_idx)
                    
                    c4, c5 = st.columns(2)
                    update_btn = c4.form_submit_button("💾 儲存修改")
                    delete_confirm = c5.checkbox("⚠️ 我要刪除此戶別 (勾選後按儲存)")
                    
                    if update_btn:
                        if delete_confirm:
                            df_u = df_u[~mask]
                            save_data(df_u, UNIT_FILE)
                            st.success(f"已刪除 {edit_unit_name}！")
                            st.rerun()
                        else:
                            idx = df_u[mask].index[0]
                            df_u.loc[idx, "樓層"] = new_floor
                            df_u.loc[idx, "表價"] = new_price
                            df_u.loc[idx, "狀態"] = new_status
                            save_data(df_u, UNIT_FILE)
                            st.success(f"{edit_unit_name} 資料已更新！")
                            st.rerun()

# --- 3. 客戶管理 ---
elif menu == "📝 客戶管理":
    st.title("📝 客戶資料管理")
    
    tab1, tab2, tab3 = st.tabs(["➕ 新增客戶", "👥 客戶總表", "🔧 編輯與刪除"])
    
    # 選項清單
    STATUS_OPTS = ["新客", "回籠", "已付訂", "已簽約", "已交屋"]

    # -- 1. 新增 --
    with tab1:
        with st.form("add_c"):
            c1, c2 = st.columns(2)
            name = c1.text_input("客戶姓名")
            phone = c2.text_input("電話")
            c3, c4 = st.columns(2)
            projs = [str(x) for x in df_p["建案名稱"].unique() if str(x).strip() != ""]
            proj = c3.selectbox("意向建案", projs if projs else ["無"])
            source = c4.text_input("來源")
            
            c5, c6, c7 = st.columns(3)
            area = c5.text_input("區域")
            job = c6.text_input("職業")
            intent = c7.selectbox("意願", ["高", "中", "低"])
            status = st.selectbox("狀態", STATUS_OPTS)
            note = st.text_area("備註")
            
            if st.form_submit_button("存檔"):
                new = pd.DataFrame([{"姓名": name, "電話": phone, "建案": proj, "狀態": status, "來源": source, "居住區域": area, "職業": job, "購屋意願": intent, "備註": note}])
                df_c = pd.concat([df_c, new], ignore_index=True)
                save_data(df_c, CLIENT_FILE)
                st.success("成功！")

    # -- 2. 總表 --
    with tab2:
        search = st.text_input("🔍 搜尋客戶")
        if search:
            mask = df_c.astype(str).apply(lambda x: x.str.contains(search)).any(axis=1)
            st.dataframe(df_c[mask], use_container_width=True)
        else:
            st.dataframe(df_c, use_container_width=True)

    # -- 3. 編輯與刪除 --
    with tab3:
        st.subheader("🔧 編輯或刪除客戶")
        
        if df_c.empty:
            st.info("目前沒有客戶資料。")
        else:
            client_options = df_c["姓名"] + " | " + df_c["電話"]
            selected_option = st.selectbox("請選擇要編輯的客戶", client_options)
            
            if selected_option:
                sel_name = selected_option.split(" | ")[0]
                sel_phone = selected_option.split(" | ")[1]
                
                mask = (df_c["姓名"] == sel_name) & (df_c["電話"] == sel_phone)
                if not df_c[mask].empty:
                    current_c = df_c[mask].iloc[0]
                    
                    with st.form("edit_client_form"):
                        c1, c2 = st.columns(2)
                        new_name = c1.text_input("姓名", value=current_c["姓名"])
                        new_phone = c2.text_input("電話", value=current_c["電話"])
                        
                        c3, c4 = st.columns(2)
                        projs = [str(x) for x in df_p["建案名稱"].unique() if str(x).strip() != ""]
                        curr_proj = current_c["建案"] if current_c["建案"] in projs else projs[0] if projs else "無"
                        new_proj = c3.selectbox("建案", projs, index=projs.index(curr_proj) if projs and curr_proj in projs else 0)
                        
                        # === 🟢 這裡加了防呆修正 (客戶) ===
                        # 這是最重要的部分！如果狀態找不到，就選第一個，不會報錯
                        curr_status = current_c["狀態"]
                        if curr_status in STATUS_OPTS:
                            status_idx = STATUS_OPTS.index(curr_status)
                        else:
                            status_idx = 0 # 找不到就預設「新客」
                        
                        new_status = c4.selectbox("狀態", STATUS_OPTS, index=status_idx)
                        
                        new_note = st.text_area("備註", value=current_c["備註"])
                        
                        c5, c6 = st.columns(2)
                        save_btn = c5.form_submit_button("💾 儲存變更")
                        del_check = c6.checkbox("⚠️ 刪除此客戶 (勾選後按儲存)")
                        
                        if save_btn:
                            if del_check:
                                df_c = df_c[~mask]
                                save_data(df_c, CLIENT_FILE)
                                st.warning(f"已刪除 {sel_name}！")
                                st.rerun()
                            else:
                                idx = df_c[mask].index[0]
                                df_c.loc[idx, "姓名"] = new_name
                                df_c.loc[idx, "電話"] = new_phone
                                df_c.loc[idx, "建案"] = new_proj
                                df_c.loc[idx, "狀態"] = new_status
                                df_c.loc[idx, "備註"] = new_note
                                save_data(df_c, CLIENT_FILE)
                                st.success(f"{new_name} 資料更新成功！")
                                st.rerun()

# --- 4. 成交與合約 ---
elif menu == "✍️ 成交與合約":
    st.title("✍️ 成交簽約中心")
    tab1, tab2 = st.tabs(["➕ 新增成交", "🔧 管理訂單"])
    
    with tab1:
        with st.form("deal"):
            projs = [str(x) for x in df_p["建案名稱"].unique() if str(x).strip() != ""]
            target_proj = st.selectbox("建案", projs if projs else ["無"])
            clients = df_c[df_c["建案"]==target_proj]["姓名"].unique().tolist()
            client = st.selectbox("客戶", clients if clients else ["無符合客戶"])
            units = df_u[(df_u["建案"]==target_proj) & (df_u["狀態"]=="🟢 可售")]
            unit_list = units["戶別"].unique().tolist()
            unit = st.selectbox("戶別", unit_list if unit_list else ["無可售戶別"])
            price = st.number_input("總價", step=10000)
            
            if st.form_submit_button("成交"):
                if client!="無符合客戶" and unit!="無可售戶別":
                    new_o = pd.DataFrame([{"成交日期": str(datetime.date.today()), "客戶": client, "建案": target_proj, "戶別": unit, "總價": price, "繳款狀態": "已付訂"}])
                    df_o = pd.concat([df_o, new_o], ignore_index=True)
                    save_data(df_o, ORDER_FILE)
                    idx = df_u[(df_u["建案"]==target_proj)&(df_u["戶別"]==unit)].index
                    df_u.loc[idx, "狀態"] = "🔴 已售"
                    save_data(df_u, UNIT_FILE)
                    c_idx = df_c[df_c["姓名"]==client].index
                    df_c.loc[c_idx, "狀態"] = "已付訂"
                    save_data(df_c, CLIENT_FILE)
                    st.balloons()
                    st.success("成交成功！")
    
    with tab2:
        st.subheader("管理訂單 (刪除誤植)")
        if df_o.empty:
            st.info("無訂單")
        else:
            order_opts = df_o["成交日期"] + " | " + df_o["建案"] + " " + df_o["戶別"] + " | " + df_o["客戶"]
            sel_order = st.selectbox("選擇要刪除的訂單", order_opts)
            if st.button("🗑️ 刪除此訂單"):
                sel_date, sel_house, sel_who = sel_order.split(" | ")
                sel_proj = sel_house.split(" ")[0]
                sel_unit = sel_house.split(" ")[1]
                mask = (df_o["建案"]==sel_proj) & (df_o["戶別"]==sel_unit) & (df_o["客戶"]==sel_who)
                df_o = df_o[~mask]
                save_data(df_o, ORDER_FILE)
                st.warning("訂單已刪除！請記得去「建案與銷控」把該戶別狀態改回「🟢 可售」喔！")
                st.rerun()

# --- 5. 財務跟催 ---
elif menu == "💰 財務跟催":
    st.title("💰 財務跟催")
    st.dataframe(df_o)

# --- 6. 行程管家 ---
elif menu == "📅 行程管家":
    st.title("📅 行程管家")
    col1, col2 = st.columns([1,2])
    with col1:
        with st.form("add_t"):
            d = st.date_input("日期")
            t = st.time_input("時間")
            what = st.text_input("事項")
            who = st.selectbox("客戶", ["無"]+df_c["姓名"].unique().tolist())
            type_t = st.selectbox("類型", ["回訪","簽約","收款"])
            if st.form_submit_button("新增"):
                new = pd.DataFrame([{"日期": str(d), "時間": str(t), "事項": what, "客戶": who, "類型": type_t, "狀態": "未完成"}])
                df_t = pd.concat([df_t, new], ignore_index=True)
                save_data(df_t, TASK_FILE)
                st.rerun()
    with col2:
        st.subheader("待辦清單 (勾選刪除)")
        if not df_t.empty:
            for i, row in df_t.iterrows():
                c1, c2 = st.columns([4, 1])
                c1.write(f"{row['日期']} {row['時間']} | {row['事項']}")
                if c2.button("刪除", key=f"del_t_{i}"):
                    df_t = df_t.drop(i)
                    save_data(df_t, TASK_FILE)
                    st.rerun()