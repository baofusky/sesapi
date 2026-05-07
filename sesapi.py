import streamlit as st
import requests
import json
import time

# ページ設定
st.set_page_config(page_title="SES API Tester", layout="wide")
st.title("🛡️ Symantec Endpoint Security API テスター")

# --- セッション状態の初期化 ---
if 'access_token' not in st.session_state:
    st.session_state.access_token = None
if 'log_history' not in st.session_state:
    st.session_state.log_history = ""
if 'last_query' not in st.session_state:
    st.session_state.last_query = None

def add_log(message):
    st.session_state.log_history += f"{message}\n\n"

# --- サイドバー：OAuth 認証設定 ---
with st.sidebar:
    st.header("OAuth 認証設定")
    st.markdown("""
    **Step 1:** Client ID / Secret を入力  
    **Step 2:** トークンを取得
    """)
    
    client_id = st.text_input("Client ID", placeholder="例: client_xxxxxxxxxxxx")
    client_secret = st.text_input("Client Secret", type="password", placeholder="例: secret_xxxxxxxxxxxx")
    
    # 認証エンドポイントを固定
    AUTH_URL = "https://api.sep.securitycloud.symantec.com/v1/oauth2/tokens"

    if st.button("アクセストークンを取得", use_container_width=True):
        if not client_id or not client_secret:
            st.error("Client ID と Secret を入力してください")
        else:
            try:
                # OAuth2 Client Credentials Flow 
                # (SESの仕様に基づき payload を構成)
                payload = {
                    'grant_type': 'client_credentials',
                    'client_id': client_id,
                    'client_secret': client_secret
                }
                headers = {'Content-Type': 'application/x-www-form-urlencoded'}
                
                response = requests.post(AUTH_URL, data=payload, headers=headers, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    st.session_state.access_token = data.get("access_token")
                    st.success("トークン取得に成功しました！")
                    add_log(f"【認証成功】トークンが更新されました。")
                else:
                    st.error(f"認証エラー: {response.status_code}")
                    add_log(f"【認証エラー】ステータス: {response.status_code}\n詳細: {response.text}")
            except Exception as e:
                st.error(f"接続に失敗しました: {e}")

# --- メインエリア：API実行 ---
st.header("API 実行")

col1, col2 = st.columns([1, 4])
with col1:
    method = st.selectbox("メソッド", ["GET", "POST", "DELETE", "PUT", "PATCH"])
with col2:
    # APIのベースURL。末尾にエンドポイント（例: agents）を足して使用
    api_url = st.text_input(
        "リクエストURL", 
        value="https://api.sep.securitycloud.symantec.com/v1/",
        placeholder="https://api.sep.securitycloud.symantec.com/v1/..."
    )

# 実際に送信されたQueryの表示
if st.session_state.last_query:
    with st.expander("🔍 送信リクエストの詳細を表示 (デバッグ用)", expanded=False):
        st.code(st.session_state.last_query, language="http")

exec_col1, exec_col2 = st.columns(2)
with exec_col1:
    st.subheader("リクエストボディ (JSON)")
    body_text = st.text_area("JSONデータを入力してください", height=250, placeholder='{"example": "data"}')

with exec_col2:
    st.subheader("ログとレスポンス内容")
    st.text_area("実行履歴", value=st.session_state.log_history, height=250)

# --- API実行ボタン ---
if st.button("🚀 APIを実行する", use_container_width=True):
    if not api_url or api_url == "https://api.sep.securitycloud.symantec.com/v1/":
        st.warning("エンドポイントを含むURLを入力してください。")
    elif not st.session_state.access_token:
        st.warning("先に「アクセストークンを取得」してください。")
    else:
        # ヘッダー設定 (Bearerトークンを使用)
        headers = {
            'Authorization': f'Bearer {st.session_state.access_token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        # JSONボディのパース
        body_json = None
        if body_text.strip():
            try:
                body_json = json.loads(body_text)
            except json.JSONDecodeError:
                st.error("リクエストボディが有効なJSON形式ではありません。")
                st.stop()

        # Query情報の保存（Authorizationトークンは一部隠して表示）
        query_info = f"{method} {api_url}\n"
        query_info += "\n".join([f"{k}: {v}" for k, v in headers.items() if k != 'Authorization'])
        query_info += f"\nAuthorization: Bearer [ACCESS_TOKEN_HIDDEN]"
        if body_json:
            query_info += f"\n\nBody:\n{json.dumps(body_json, indent=2, ensure_ascii=False)}"
        st.session_state.last_query = query_info

        try:
            add_log(f"--- APIコール開始: {method} {api_url.split('/')[-1]} ---")
            start_time = time.time()
            
            response = requests.request(
                method=method, 
                url=api_url, 
                headers=headers,
                json=body_json if method in ["POST", "PUT", "PATCH"] else None,
                timeout=30
            )
            
            elapsed = time.time() - start_time
            add_log(f"ステータス: {response.status_code} ({elapsed:.2f}秒)")
            
            try:
                res_content = json.dumps(response.json(), indent=2, ensure_ascii=False)
            except:
                res_content = response.text
            add_log(f"レスポンスボディ:\n{res_content}")
            
            st.rerun()
        except Exception as e:
            add_log(f"通信エラー: {str(e)}")
            st.rerun()

if st.button("ログをクリア"):
    st.session_state.log_history = ""
    st.session_state.last_query = None
    st.rerun()
