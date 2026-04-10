import os
import time
import secrets
import requests
import streamlit as st
import hmac
import base64
import hashlib
from urllib.parse import urlencode
from auth_store import authenticate_user, create_user

st.set_page_config(page_title="Login", page_icon="🔐", layout="wide")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GITHUB_AUTH_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USERINFO_URL = "https://api.github.com/user"
GITHUB_EMAILS_URL = "https://api.github.com/user/emails"


def _secret_or_env(key: str) -> str:
    env_val = os.getenv(key, "").strip()
    if env_val:
        return env_val
    try:
        return str(st.secrets.get(key, "")).strip()
    except Exception:
        return ""


def _oauth_state_secret() -> str:
    secret = _secret_or_env("OAUTH_STATE_SECRET")
    if not secret:
        # Fallback keeps app functional locally; set OAUTH_STATE_SECRET for stronger security.
        secret = "local-dev-oauth-state-secret-change-me"
    return secret


def _make_oauth_state(provider: str) -> str:
    ts = str(int(time.time()))
    nonce = secrets.token_urlsafe(10)
    payload = f"{provider}:{ts}:{nonce}"
    sig = hmac.new(_oauth_state_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("utf-8").rstrip("=")
    return f"{payload}:{sig_b64}"


def _validate_oauth_state(state: str, provider: str, max_age_seconds: int = 900) -> bool:
    try:
        parts = state.split(":")
        if len(parts) < 4:
            return False
        p = parts[0]
        ts = int(parts[1])
        nonce = parts[2]
        sig_b64 = parts[3]
        if p != provider:
            return False
        if int(time.time()) - ts > max_age_seconds:
            return False

        payload = f"{p}:{ts}:{nonce}"
        expected_sig = hmac.new(_oauth_state_secret().encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("utf-8").rstrip("=")
        return hmac.compare_digest(sig_b64, expected_b64)
    except Exception:
        return False


def _google_credentials():
    return {
        "client_id": _secret_or_env("GOOGLE_CLIENT_ID"),
        "client_secret": _secret_or_env("GOOGLE_CLIENT_SECRET"),
        "redirect_uri": _secret_or_env("GOOGLE_REDIRECT_URI"),
    }


def _google_enabled():
    creds = _google_credentials()
    return all([creds["client_id"], creds["client_secret"], creds["redirect_uri"]])


def _google_authorize_url():
    creds = _google_credentials()
    state = _make_oauth_state("google")
    params = {
        "client_id": creds["client_id"],
        "redirect_uri": creds["redirect_uri"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def _clear_oauth_query_params():
    try:
        st.query_params.clear()
    except Exception:
        pass


def _github_credentials():
    return {
        "client_id": _secret_or_env("GITHUB_CLIENT_ID"),
        "client_secret": _secret_or_env("GITHUB_CLIENT_SECRET"),
        "redirect_uri": _secret_or_env("GITHUB_REDIRECT_URI"),
    }


def _github_enabled():
    creds = _github_credentials()
    return all([creds["client_id"], creds["client_secret"], creds["redirect_uri"]])


def _github_authorize_url():
    creds = _github_credentials()
    state = _make_oauth_state("github")
    params = {
        "client_id": creds["client_id"],
        "redirect_uri": creds["redirect_uri"],
        "scope": "read:user user:email",
        "state": state,
    }
    return f"{GITHUB_AUTH_URL}?{urlencode(params)}"


def _oauth_provider_from_state(state: str):
    if state.startswith("google:"):
        return "google"
    if state.startswith("github:"):
        return "github"
    return "unknown"


def _handle_google_callback(code: str, returned_state: str):
    if not _google_enabled():
        st.error("Google login is not configured. Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REDIRECT_URI.")
        _clear_oauth_query_params()
        return

    if not _validate_oauth_state(returned_state, "google"):
        st.error("Google login failed due to invalid OAuth state. Please try again.")
        _clear_oauth_query_params()
        return

    creds = _google_credentials()
    token_resp = requests.post(
        GOOGLE_TOKEN_URL,
        data={
            "code": code,
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
            "redirect_uri": creds["redirect_uri"],
            "grant_type": "authorization_code",
        },
        timeout=20,
    )

    if token_resp.status_code != 200:
        st.error("Google token exchange failed. Check OAuth redirect URI and client credentials.")
        _clear_oauth_query_params()
        return

    access_token = token_resp.json().get("access_token")
    if not access_token:
        st.error("Google login failed: no access token returned.")
        _clear_oauth_query_params()
        return

    user_resp = requests.get(
        GOOGLE_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=20,
    )
    if user_resp.status_code != 200:
        st.error("Google login failed: could not fetch user profile.")
        _clear_oauth_query_params()
        return

    profile = user_resp.json()
    display_name = profile.get("name") or profile.get("email") or "google-user"

    st.session_state.authenticated = True
    st.session_state.logged_in_user = display_name
    st.session_state.google_profile = profile
    _clear_oauth_query_params()
    st.success("Google sign-in successful. Redirecting...")
    time.sleep(0.4)
    st.rerun()


def _handle_github_callback(code: str, returned_state: str):
    if not _github_enabled():
        st.error("GitHub login is not configured. Set GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, and GITHUB_REDIRECT_URI.")
        _clear_oauth_query_params()
        return

    if not _validate_oauth_state(returned_state, "github"):
        st.error("GitHub login failed due to invalid OAuth state. Please try again.")
        _clear_oauth_query_params()
        return

    creds = _github_credentials()
    token_resp = requests.post(
        GITHUB_TOKEN_URL,
        data={
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
            "code": code,
            "redirect_uri": creds["redirect_uri"],
        },
        headers={"Accept": "application/json"},
        timeout=20,
    )

    if token_resp.status_code != 200:
        st.error("GitHub token exchange failed. Check OAuth app callback URL and credentials.")
        _clear_oauth_query_params()
        return

    access_token = token_resp.json().get("access_token")
    if not access_token:
        st.error("GitHub login failed: no access token returned.")
        _clear_oauth_query_params()
        return

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/vnd.github+json",
    }
    user_resp = requests.get(GITHUB_USERINFO_URL, headers=headers, timeout=20)
    if user_resp.status_code != 200:
        st.error("GitHub login failed: could not fetch user profile.")
        _clear_oauth_query_params()
        return

    profile = user_resp.json()
    email = profile.get("email")
    if not email:
        emails_resp = requests.get(GITHUB_EMAILS_URL, headers=headers, timeout=20)
        if emails_resp.status_code == 200:
            emails = emails_resp.json()
            primary_verified = next((e.get("email") for e in emails if e.get("primary") and e.get("verified")), None)
            email = primary_verified or (emails[0].get("email") if emails else None)

    display_name = profile.get("name") or profile.get("login") or email or "github-user"
    st.session_state.authenticated = True
    st.session_state.logged_in_user = display_name
    st.session_state.github_profile = profile
    if email:
        st.session_state.github_email = email
    _clear_oauth_query_params()
    st.success("GitHub sign-in successful. Redirecting...")
    time.sleep(0.4)
    st.rerun()


def _handle_oauth_callback():
    params = st.query_params
    code = params.get("code")
    state = params.get("state", "")
    if isinstance(code, list):
        code = code[0] if code else ""
    if isinstance(state, list):
        state = state[0] if state else ""
    if not code:
        return

    provider = _oauth_provider_from_state(state)
    if provider == "google":
        _handle_google_callback(code, state)
    elif provider == "github":
        _handle_github_callback(code, state)
    else:
        st.error("OAuth callback state was invalid or missing provider information.")
        _clear_oauth_query_params()

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

_handle_oauth_callback()

if st.session_state.authenticated:
    try:
        st.switch_page("streamlit_app.py")
    except Exception:
        st.success("You are already logged in.")
        st.page_link("streamlit_app.py", label="Continue to Home", icon="🏠")
    st.stop()

# st.markdown(
#     """
#     <style>
#     [data-testid="stAppViewContainer"] {
#         background: #f8f9fa;
#     }

#     [data-testid="stHeader"] {
#         background: transparent;
#     }

#     .login-container {
#         max-width: 400px;
#         margin: 2rem auto;
#         padding: 2rem;
#         background: white;
#         border-radius: 8px;
#         box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
#         border: 1px solid #e9ecef;
#     }

#     .login-header {
#         text-align: center;
#         margin-bottom: 2rem;
#     }

#     .login-title {
#         font-size: 1.8rem;
#         font-weight: 600;
#         color: #212529;
#         margin-bottom: 0.5rem;
#     }

#     .login-subtitle {
#         color: #6c757d;
#         font-size: 0.95rem;
#     }

#     .divider {
#         margin: 1.5rem 0;
#         text-align: center;
#         color: #6c757d;
#         font-size: 0.9rem;
#         position: relative;
#     }

#     .divider:before,
#     .divider:after {
#         content: "";
#         position: absolute;
#         top: 50%;
#         width: 40%;
#         border-top: 1px solid #dee2e6;
#     }

#     .divider:before {
#         left: 0;
#     }

#     .divider:after {
#         right: 0;
#     }

#     .helper-text {
#         font-size: 0.85rem;
#         color: #6c757d;
#         text-align: center;
#         margin-top: 1rem;
#         padding: 1rem;
#         background: #f8f9fa;
#         border-radius: 4px;
#         border: 1px solid #e9ecef;
#     }

#     [data-testid="stForm"] {
#         border: none;
#         padding: 0;
#     }

#     [data-baseweb="tab-list"] {
#         background: #f8f9fa;
#         border-radius: 6px;
#         padding: 4px;
#         border: 1px solid #dee2e6;
#         margin-bottom: 1.5rem;
#     }

#     [data-baseweb="tab"] {
#         border-radius: 4px !important;
#         color: #6c757d !important;
#         font-weight: 500 !important;
#     }

#     [aria-selected="true"] {
#         background: white !important;
#         color: #495057 !important;
#         box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
#     }

#     [data-testid="stTextInput"] [data-baseweb="base-input"] {
#         border: 1px solid #ced4da;
#         border-radius: 4px;
#         background: white;
#     }

#     [data-testid="stTextInput"] [data-baseweb="base-input"]:focus-within {
#         border-color: #0d6efd;
#         box-shadow: 0 0 0 2px rgba(13, 110, 253, 0.25);
#     }

#     [data-testid="stFormSubmitButton"] button {
#         width: 100%;
#         background: #0d6efd;
#         color: white;
#         border: none;
#         border-radius: 4px;
#         padding: 0.75rem;
#         font-weight: 500;
#         transition: background-color 0.2s;
#     }

#     [data-testid="stFormSubmitButton"] button:hover {
#         background: #0b5ed7;
#     }

#     [data-testid="stButton"] button {
#         border: 1px solid #ced4da;
#         background: white;
#         color: #495057;
#         border-radius: 4px;
#         font-weight: 500;
#         transition: all 0.2s;
#     }

#     [data-testid="stButton"] button:hover {
#         border-color: #adb5bd;
#         background: #f8f9fa;
#     }

#     .strength-indicator {
#         height: 4px;
#         border-radius: 2px;
#         background: #e9ecef;
#         margin: 0.5rem 0;
#         overflow: hidden;
#     }

#     .strength-bar {
#         height: 100%;
#         border-radius: 2px;
#         transition: width 0.3s ease;
#     }
#     </style>
#     """,
#     unsafe_allow_html=True,
# )
st.markdown(
    """
    <style>
   [data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #f0f4ff 0%, #fafafa 100%);
    min-height: 100vh;
}

    [data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stHeader"] { display: none !important; }
[data-testid="stToolbar"] { display: none !important; }
header { display: none !important; }

[data-testid="stMainBlockContainer"] > div:first-child {
    max-width: 440px !important;
    margin: 0 auto !important;
    padding: 2.5rem 1rem !important;
}

    .login-container {
        max-width: 400px;
        margin: 2rem auto;
        padding: 2rem;
        background: white;
        border-radius: 8px;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
        border: 1px solid #e9ecef;
    }

    .login-header {
        text-align: center;
        margin-bottom: 2rem;
    }

    .login-title {
        font-size: 1.8rem;
        font-weight: 600;
        color: #212529;
        margin-bottom: 0.5rem;
    }

    .login-subtitle {
        color: #6c757d;
        font-size: 0.95rem;
    }

    .divider {
        margin: 1.5rem 0;
        text-align: center;
        color: #6c757d;
        font-size: 0.9rem;
        position: relative;
    }

    .divider:before,
    .divider:after {
        content: "";
        position: absolute;
        top: 50%;
        width: 40%;
        border-top: 1px solid #dee2e6;
    }

    .divider:before {
        left: 0;
    }

    .divider:after {
        right: 0;
    }

    .helper-text {
        font-size: 0.85rem;
        color: #6c757d;
        text-align: center;
        margin-top: 1rem;
        padding: 1rem;
        background: #f8f9fa;
        border-radius: 4px;
        border: 1px solid #e9ecef;
    }

    [data-testid="stForm"] {
        border: none;
        padding: 0;
    }

    [data-baseweb="tab-list"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid #e2e8f0 !important;
    border-radius: 0 !important;
    padding: 0 !important;
    gap: 0 !important;
    margin-bottom: 1.8rem !important;
}

[data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    color: #94a3b8 !important;
    font-weight: 500 !important;
    font-size: 0.95rem !important;
    padding: 0.6rem 1.2rem !important;
    margin-bottom: -2px !important;
    transition: color 0.2s !important;
}

[data-baseweb="tab"]:hover {
    color: #4f46e5 !important;
    background: transparent !important;
}

[aria-selected="true"] {
    background: transparent !important;
    color: #4f46e5 !important;
    border-bottom: 2px solid #4f46e5 !important;
    box-shadow: none !important;
    font-weight: 600 !important;
}

/* Hide the default red indicator bar Streamlit adds */
[data-testid="stTabBar"] [role="tabpanel"] { display: none; }
[data-baseweb="tab-highlight"] { display: none !important; }
[data-baseweb="tab-border"] { display: none !important; }

    [data-testid="stTextInput"] [data-baseweb="base-input"] {
    border: 1px solid #e2e8f0 !important;
    border-radius: 8px !important;
    background: white !important;
    box-shadow: none !important;
    outline: none !important;
}

[data-testid="stTextInput"] [data-baseweb="base-input"]:focus-within {
    border: 1px solid #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.12) !important;
    outline: none !important;
}

/* Fix the broken border on individual input sides */
[data-testid="stTextInput"] input {
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    background: transparent !important;
}

/* Remove Streamlit's inner border overrides */
[data-baseweb="base-input"] > div {
    border: none !important;
    box-shadow: none !important;
}

[data-baseweb="input"] {
    border: none !important;
    box-shadow: none !important;
}

  [data-testid="stFormSubmitButton"] button {
    width: 100%;
    background: linear-gradient(135deg, #4f46e5, #7c3aed);
    color: white;
    border: none;
    border-radius: 8px;
    padding: 0.75rem;
    font-weight: 600;
    font-size: 0.95rem;
    transition: all 0.2s;
    box-shadow: 0 4px 15px rgba(79,70,229,0.35);
}

[data-testid="stFormSubmitButton"] button:hover {
    opacity: 0.9;
    transform: translateY(-1px);
    box-shadow: 0 6px 20px rgba(79,70,229,0.45);
}

    [data-testid="stButton"] button,
[data-testid="stLinkButton"] a {
    border: 1px solid #e2e8f0 !important;
    background: white !important;
    color: #374151 !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
    transition: all 0.2s !important;
    text-decoration: none !important;
}

[data-testid="stButton"] button:hover,
[data-testid="stLinkButton"] a:hover {
    border-color: #6366f1 !important;
    background: #f5f3ff !important;
    color: #4f46e5 !important;
}

    .strength-indicator {
        height: 4px;
        border-radius: 2px;
        background: #e9ecef;
        margin: 0.5rem 0;
        overflow: hidden;
    }

    .strength-bar {
        height: 100%;
        border-radius: 2px;
        transition: width 0.3s ease;
    }
    /* Hide "Press Enter to submit form" tooltip */
[data-testid="InputInstructions"] {
    display: none !important;
}
/* Remove red wrapper border around input containers */
[data-testid="stTextInput"] > div {
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
}

[data-testid="stTextInput"] > div:focus-within {
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
}

/* Also remove from the base input wrapper */
[data-baseweb="form-control"] {
    border: none !important;
    box-shadow: none !important;
}
/* Remove yellow active line under tabs completely */
[data-baseweb="tab-highlight"] {
    display: none !important;
}

/* Remove focus outline from tabs */
[data-baseweb="tab"]:focus,
[data-baseweb="tab"]:focus-visible,
[role="tab"]:focus,
[role="tab"]:focus-visible {
    outline: none !important;
    box-shadow: none !important;
}

/* Force custom active tab styling (no yellow line) */
[aria-selected="true"] {
    border-bottom: 2px solid #4f46e5 !important;
}

/* Remove any leftover browser highlight */
*:focus {
    outline: none !important;
}
/* Nuclear fix for Streamlit tab yellow line */
[data-testid="stTabs"] div[role="tablist"]::after {
    display: none !important;
}

/* Remove ONLY the top running line */
[data-testid="stDecoration"] {
    height: 0px !important;
    min-height: 0px !important;
    display: block !important;
    background: none !important;
}

/* Remove the animated progress child */
[data-testid="stDecoration"] > div {
    height: 0px !important;
    min-height: 0px !important;
    background: none !important;
}

    </style>
    """,
    unsafe_allow_html=True,
)

# Remove the ambient fog and complex layout
# st.markdown(
#     """
#     <div class="login-container">
#         <div class="login-header">
#             <div class="login-title">Gen-AI Studio</div>
#             <div class="login-subtitle">Sign in to access your synthetic data workspace</div>
#         </div>
#     </div>
#     """,
#     unsafe_allow_html=True,
# )
st.markdown(
    """
    <div style="text-align:center; padding: 1.5rem 0 0.5rem;">
        <div style="font-size:1.6rem; font-weight:700; color:#1a1a2e; 
                    letter-spacing:-0.02em;">✦ Gen-AI Studio</div>
        <div style="color:#64748b; font-size:0.9rem; margin-top:0.3rem;">
            Sign in to your synthetic data workspace</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Defaults to avoid NameError before tab forms run on rerender.
login_submit = False
signup_submit = False
remember_me = True
username = ""
password = ""
full_name = ""
new_username = ""
new_email = ""
new_password = ""
confirm_password = ""

login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

with login_tab:
    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("Email or Username", placeholder="you@company.com")
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
        )

        # if password.strip():
        #     strength = min(len(password.strip()), 12)
        #     pct = int((strength / 12) * 100)
        #     if pct < 35:
        #         clr = "#dc3545"
        #     elif pct < 70:
        #         clr = "#ffc107"
        #     else:
        #         clr = "#28a745"
        #     st.markdown(
        #         f"<div class='strength-indicator'><div class='strength-bar' style='width:{pct}%; background:{clr};'></div></div>",
        #         unsafe_allow_html=True,
        #     )

        row_left, row_right = st.columns([1, 1])
        with row_left:
            remember_me = st.toggle("Remember me", value=True)
        with row_right:
            st.markdown("<div style='text-align:right; margin-top:8px;'><a href='#' style='color:#0d6efd; text-decoration:none; font-size:13px;'>Forgot password?</a></div>", unsafe_allow_html=True)

        login_submit = st.form_submit_button("Sign in", use_container_width=True)

    st.markdown("<div class='divider'>or continue with</div>", unsafe_allow_html=True)

    _g_url = _google_authorize_url() if _google_enabled() else "#"
    _gh_url = _github_authorize_url() if _github_enabled() else "#"

    st.markdown(
        '<div style="display:flex;gap:12px;margin-top:4px;">'

        '<a href="' + _g_url + '" style="flex:1;display:flex;align-items:center;justify-content:center;gap:8px;padding:10px;background:white;border:1px solid #e2e8f0;border-radius:8px;text-decoration:none;color:#374151;font-size:0.875rem;font-weight:500;">'
        '<svg width="18" height="18" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l3.66-2.84z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/></svg>'
        ' Google</a>'

        '<a href="' + _gh_url + '" style="flex:1;display:flex;align-items:center;justify-content:center;gap:8px;padding:10px;background:white;border:1px solid #e2e8f0;border-radius:8px;text-decoration:none;color:#374151;font-size:0.875rem;font-weight:500;">'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="#24292e"><path d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"/></svg>'
        ' GitHub</a>'

        '<a href="#" onclick="alert(\'Microsoft sign-in is not configured yet.\');return false;" style="flex:1;display:flex;align-items:center;justify-content:center;gap:8px;padding:10px;background:white;border:1px solid #e2e8f0;border-radius:8px;text-decoration:none;color:#374151;font-size:0.875rem;font-weight:500;">'
        '<svg width="18" height="18" viewBox="0 0 23 23"><rect x="1" y="1" width="10" height="10" fill="#F25022"/><rect x="12" y="1" width="10" height="10" fill="#7FBA00"/><rect x="1" y="12" width="10" height="10" fill="#00A4EF"/><rect x="12" y="12" width="10" height="10" fill="#FFB900"/></svg>'
        ' Microsoft</a>'

        '</div>',
        unsafe_allow_html=True,
    )
    # st.markdown(social_html, unsafe_allow_html=True)
    # social_1, social_2, social_3 = st.columns(3)
    # with social_1:
    #     if _google_enabled():
    #         st.link_button("🔵 Google", _google_authorize_url(), use_container_width=True)
    #     else:
    #         st.button("🔵 Google", use_container_width=True, disabled=True)
    # with social_2:
    #     if _github_enabled():
    #         st.link_button("🟣 GitHub", _github_authorize_url(), use_container_width=True)
    #     else:
    #         st.button("🟣 GitHub", use_container_width=True, disabled=True)
    # with social_3:
    
        # if st.button("🟦 Microsoft", use_container_width=True):
        #     st.info("Microsoft sign-in is not configured yet.")

    # if not _google_enabled():
    #     st.caption("To enable Google login, set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and GOOGLE_REDIRECT_URI.")
    # if not _github_enabled():
    #     st.caption("To enable GitHub login, set GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET, and GITHUB_REDIRECT_URI.")

    if not remember_me:
        st.caption("Session will persist only until browser refresh.")

with signup_tab:
    with st.form("signup_form", clear_on_submit=False):
        full_name = st.text_input("Full Name", placeholder="Aftab Khan")
        new_username = st.text_input("Username", placeholder="aftab")
        new_email = st.text_input("Email", placeholder="aftab@example.com")
        new_password = st.text_input(
            "Password",
            type="password",
            placeholder="Minimum 6 characters",
        )
        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Repeat your password",
        )

        if new_password.strip():
            s2 = min(len(new_password.strip()), 12)
            p2 = int((s2 / 12) * 100)
            c2 = "#dc3545" if p2 < 35 else ("#ffc107" if p2 < 70 else "#28a745")
            st.markdown(
                f"<div class='strength-indicator'><div class='strength-bar' style='width:{p2}%; background:{c2};'></div></div>",
                unsafe_allow_html=True,
            )

        signup_submit = st.form_submit_button("Create Account", use_container_width=True)

# Remove the promo card section completely
saved_user = os.getenv("APP_LOGIN_USER", "admin")
saved_email = os.getenv("APP_LOGIN_EMAIL", "admin@example.com")
saved_password = os.getenv("APP_LOGIN_PASSWORD", "admin123")

if login_submit:
    has_error = False
    entered_user = username.strip()
    entered_pass = password.strip()

    if not entered_user:
        st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
        st.error("Please enter your email or username.")
        has_error = True
    if len(entered_pass) < 6:
        st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
        st.error("Password must be at least 6 characters.")
        has_error = True

    if not has_error:
        with st.spinner("Signing you in..."):
            # time.sleep(0.9)
            time.sleep(0.3)


        store_ok, user = authenticate_user(entered_user, entered_pass)
        env_ok = entered_user.lower() in {saved_user.strip().lower(), saved_email.strip().lower()} and entered_pass == saved_password

        if store_ok or env_ok:
            st.session_state.authenticated = True
            st.session_state.logged_in_user = entered_user if user is None else user.get("username", entered_user)
            st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
            st.success("Login successful. Redirecting to home...")
            time.sleep(0.6)
            if hasattr(st, "switch_page"):
                st.switch_page("streamlit_app.py")
            else:
                st.page_link("streamlit_app.py", label="Open Home", icon="🏠")
        else:
            st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
            st.error("Invalid credentials. Please try again.")

if signup_submit:
    signup_error = False
    if len(full_name.strip()) < 2:
        st.error("Please enter your full name.")
        signup_error = True
    if len(new_username.strip()) < 3:
        st.error("Username must be at least 3 characters.")
        signup_error = True
    if "@" not in new_email.strip() or "." not in new_email.strip():
        st.error("Please enter a valid email address.")
        signup_error = True
    if len(new_password.strip()) < 6:
        st.error("Password must be at least 6 characters.")
        signup_error = True
    if new_password != confirm_password:
        st.error("Password and confirm password do not match.")
        signup_error = True

    if not signup_error:
        with st.spinner("Creating your account..."):
            time.sleep(0.8)
        ok, msg = create_user(
            username=new_username,
            email=new_email,
            password=new_password,
            full_name=full_name,
        )
        if ok:
            st.success("Account created successfully. Use Login tab to sign in.")
        else:
            st.error(msg)

# st.markdown(
#     "<div class='helper-text'>Default login: admin / admin123. You can also set APP_LOGIN_USER, APP_LOGIN_EMAIL, and APP_LOGIN_PASSWORD.</div>",
#     unsafe_allow_html=True,
# )


