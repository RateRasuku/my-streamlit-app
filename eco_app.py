import streamlit as st
import streamlit_authenticator as stauth
import pandas as pd
import os
import datetime

st.set_page_config(page_title="こども脱炭素エコポイント", layout="centered")

# --- 1. ユーザー認証設定 (指定の4人メンバー) ---
credentials = {
    "usernames": {
        "satoshi": {"name": "satoshi さん", "password": "123", "authorized": True},
        "hideki": {"name": "hideki さん", "password": "69", "authorized": True},
        "haru": {"name": "haru さん", "password": "456", "authorized": True},
        "keisuke": {"name": "keisuke さん", "password": "789", "authorized": True}
    }
}

authenticator = stauth.Authenticate(
    credentials, 
    "eco_app_cookie_v2", 
    "eco_auth_key_v2", 
    cookie_expiry_days=30
)

# ログイン画面の表示
authenticator.login()

# ログインに成功した場合の処理
if st.session_state["authentication_status"]:
    # サイドバーにログイン情報を表示
    with st.sidebar:
        st.write(f"👤 ログイン中: **{st.session_state['name']}**")
        authenticator.logout(location='sidebar')
    
    # --- 2. データベース（CSV）の準備 ---
    DB_FILE = "eco_points.csv"
    if not os.path.exists(DB_FILE):
        df = pd.DataFrame(columns=["date", "user", "challenge", "points"])
        df.to_csv(DB_FILE, index=False, encoding="utf-8")

    st.title('🌱 こども脱炭素エコポイント')
    st.write("毎日のエコな行動をチェックして、ポイントをためよう！")
    
    st.divider()

    # --- 3. 【新機能】カレンダーで日付を選択 ---
    st.header("📅 日付をえらぶ")
    # 今日を中心に、過去や未来の日付を選択できるカレンダーを設置
    selected_date = st.date_input("いつのエコ行動を記録しますか？", datetime.date.today())
    # 登録用に「2026/07/12」のような文字形式に変換
    date_str = selected_date.strftime("%Y/%m/%d")
    
    st.info(f"現在 **【 {date_str} 】** の記録を入力・表示しています。")
    st.divider()

    # --- 4. チャレンジ項目と配点の設定 ---
    challenges = [
        ("① 誰もいない部屋の電気をこまめに消した", 10, "電気を節約すると、発電所で燃やすガスや石炭が減って、CO2（二酸化炭素）を減らせるよ！"),
        ("② ご飯を残さずにきれいに食べた", 15, "食べ残し（食品ロス）を燃やすときに出る煙や、運ぶトラックのガソリンを減らせるよ！"),
        ("③ 近くの移動は、歩くか自転車で行った", 20, "ガソリンを燃やして走る車に乗らないのが、一番の脱炭素になるよ！"),
        ("④ お買い物のときにマイバッグを使った", 10, "プラスチックのゴミ袋を作ったり燃やしたりするときのCO2をストップできるよ！"),
        ("⑤ シャワーの水をこまめに止めた", 15, "お水をきれいにして家まで届けるのにも、たくさんの電気が使われているんだよ！")
    ]

    # --- 5. ポイント申請セクション ---
    st.header("✨ チャレンジを報告する")
    
    selected_challenges = []
    
    for title, pts, desc in challenges:
        with st.container(border=True):
            checked = st.checkbox(f"**{title}** (+{pts} pt)", key=f"{title}_{date_str}")
            st.caption(f"💡 理由：{desc}")
            if checked:
                selected_challenges.append((title, pts))

    st.write("")
    if st.button("🚀 ポイントを登録する", use_container_width=True, type="primary"):
        if selected_challenges:
            new_records = []
            for title, pts in selected_challenges:
                new_records.append([date_str, st.session_state["name"], title, pts])
            
            df_new = pd.DataFrame(new_records, columns=["date", "user", "challenge", "points"])
            df_existing = pd.read_csv(DB_FILE)
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
            df_combined.to_csv(DB_FILE, index=False, encoding="utf-8")
            
            total_earned = sum(pts for _, pts in selected_challenges)
            st.success(f"すごーい！ 🎉 {date_str} に {total_earned} ポイントをゲットしたよ！")
            st.balloons() 
        else:
            st.warning("チェックが入っていません。できたエコ行動にチェックを入れてね！")

    st.divider()

    # --- 6. 【新機能】ポイント確認 & 2種類のグラフセクション ---
    st.header("📊 みんなのポイント状況")
    
    df_led = pd.read_csv(DB_FILE)
    
    if not df_led.empty:
        # データの型を揃える
        df_led["points"] = df_led["points"].astype(int)

        # タブを作って画面をスッキリさせる
        tab1, tab2 = st.tabs(["🏆 累計ランキング", "📈 日ごとのポイント推移"])

        with tab1:
            st.subheader("これまでの合計ランキング")
            ranking_df = df_led.groupby("user")["points"].sum().reset_index()
            ranking_df = ranking_df.sort_values(by="points", ascending=False).reset_index(drop=True)
            ranking_df.index = ranking_df.index + 1
            ranking_df.columns = ["お名前", "これまでの合計ポイント"]
            
            st.dataframe(ranking_df, use_container_width=True)
            st.bar_chart(data=ranking_df, x="お名前", y="これまでの合計ポイント")

        with tab2:
            st.subheader("日別の獲得ポイント推移")
            # 日付とユーザーごとにポイントを集計
            daily_df = df_led.groupby(["date", "user"])["points"].sum().reset_index()
            # グラフで見やすいように並び替え
            daily_df = daily_df.sort_values(by="date")
            daily_df.columns = ["日付", "お名前", "獲得ポイント"]
            
            # 折れ線グラフで日ごとの推移を表示（人ごとに色分け）
            st.line_chart(data=daily_df, x="日付", y="獲得ポイント", color="お名前")
            st.dataframe(daily_df, use_container_width=True)
            
    else:
        st.info("まだ誰もポイントを登録していません。最初のチャレンジャーになろう！")

# ログインに失敗した場合
elif st.session_state["authentication_status"] is False:
    st.error('ユーザー名またはパスワードがまちがっているよ')

# まだ入力されていない状態
elif st.session_state["authentication_status"] is None:
    st.warning('ユーザー名とパスワードを入力してね')