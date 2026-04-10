

# import streamlit as st
# import os
# import pandas as pd

# from genai.train_vae import train_from_csv
# from genai.generate_data import generate_synthetic, save_synthetic

# st.markdown("""
# <style>

# /* Hide top-right menu (⋮) */
# #MainMenu {
#     visibility: hidden;
# }

# /* Hide Deploy button */
# [data-testid="stDeployButton"] {
#     display: none !important;
# }

# /* Hide Settings / Theme menu */
# [data-testid="stToolbar"] {
#     display: none !important;
# }

# /* Hide Streamlit footer */
# footer {
#     visibility: hidden;
# }

# /* Hide Streamlit header completely */
# header {
#     visibility: hidden;
# }

# /* Remove extra top padding after hiding header */
# .block-container {
#     padding-top: 1rem !important;
# }

# </style>
# """, unsafe_allow_html=True)

# # ---------------------------------------------------
# # PAGE CONFIG
# # ---------------------------------------------------
# st.set_page_config(
#     page_title="Gen-AI Synthetic Data Studio",
#     page_icon="🧠",
#     layout="wide",
#     initial_sidebar_state="expanded"
# )

# # Hide default page navigation
# st.markdown("""
# <style>
# [data-testid="stSidebarNav"] {
#     display: none;
# }
# </style>
# """, unsafe_allow_html=True)
# # st.set_page_config(
# #     page_title="Gen-AI Synthetic Data Studio",
# #     page_icon="🧠",
# #     layout="wide",
# #     initial_sidebar_state="expanded"
# # )

# # ---------------------------------------------------
# # AUTH CHECK
# # ---------------------------------------------------

# if "authenticated" not in st.session_state:
#     st.session_state.authenticated = False

# if not st.session_state.authenticated:
#     st.switch_page("pages/login.py")
#     st.stop()


# # ---------------------------------------------------
# # CUSTOM STYLING (Professional Sidebar Look)
# # ---------------------------------------------------

# st.markdown("""
# <style>

# /* Sidebar Styling */
# [data-testid="stSidebar"] {
#     background-color: #f8fafc;
# }

# [data-testid="stSidebar"] button {
#     font-weight: 500;
# }

# /* Page Title Spacing */
# .block-container {
#     padding-top: 2rem;
# }

# /* Dataframe Styling */
# [data-testid="stDataFrame"] {
#     border-radius: 10px;
# }

# </style>
# """, unsafe_allow_html=True)


# # ---------------------------------------------------
# # HEADER
# # ---------------------------------------------------

# st.markdown("""
# # 🧠 Gen-AI Synthetic Data Studio

# Generate high-quality synthetic tabular datasets using  
# **Variational Autoencoders (VAE)**.
# """)

# st.divider()


# # ---------------------------------------------------
# # SIDEBAR (Professional Layout)
# # ---------------------------------------------------

# with st.sidebar:

#     st.markdown("## 🧠 Gen-AI Studio")

#     st.success("🟢 Logged in")

#     if st.button("🚪 Logout", width='stretch'):
#         st.session_state.authenticated = False
#         st.rerun()

#     st.divider()

#     # -------------------------
#     # DATASET
#     # -------------------------

#     st.markdown("### 📂 Dataset")

#     uploaded_file = st.file_uploader(
#         "Upload CSV File",
#         type=["csv"]
#     )

#     st.divider()

#     # -------------------------
#     # TRAINING PARAMETERS
#     # -------------------------

#     st.markdown("### ⚙️ Training Parameters")

#     epochs = st.number_input(
#         "Epochs",
#         min_value=1,
#         max_value=500,
#         value=20
#     )

#     batch_size = st.number_input(
#         "Batch Size",
#         min_value=4,
#         max_value=512,
#         value=32
#     )

#     lr = st.number_input(
#         "Learning Rate",
#         min_value=1e-6,
#         max_value=1.0,
#         value=1e-3,
#         format="%.6f"
#     )

#     st.divider()

#     # -------------------------
#     # GENERATION
#     # -------------------------

#     st.markdown("### 📊 Generation")

#     n_generate = st.number_input(
#         "Rows to Generate",
#         min_value=1,
#         max_value=100000,
#         value=500
#     )

#     model_dir = st.text_input(
#         "Model Directory",
#         value="models"
#     )

#     st.divider()

#     # -------------------------
#     # ACTION BUTTONS
#     # -------------------------

#     st.markdown("### 🚀 Actions")

#     train_btn = st.button(
#         "🚀 Train Model",
#         width='stretch'
#     )

#     gen_btn = st.button(
#         "📊 Generate Data",
#         width='stretch')


# # ---------------------------------------------------
# # CSV HANDLING
# # ---------------------------------------------------

# if uploaded_file:

#     csv_path = "data/uploaded.csv"

#     os.makedirs("data", exist_ok=True)

#     with open(csv_path, "wb") as f:
#         f.write(uploaded_file.getbuffer())

# else:

#     csv_path = "./data/Bank Customer Churn Prediction.csv"


# # ---------------------------------------------------
# # DATASET INFO PANEL
# # ---------------------------------------------------

# st.info(f"📄 Dataset in use: `{csv_path}`")


# # ---------------------------------------------------
# # DATASET PREVIEW
# # ---------------------------------------------------

# try:

#     df_preview = pd.read_csv(csv_path)

#     st.markdown("### 📊 Dataset Preview")

#     st.dataframe(
#         df_preview.head(10),
#         width='stretch'
#     )

# except Exception:
#     st.warning("Unable to preview dataset.")


# # ---------------------------------------------------
# # TRAINING SECTION
# # ---------------------------------------------------

# if train_btn:

#     with st.spinner("🧠 Training model... Please wait"):

#         try:

#             os.makedirs(model_dir, exist_ok=True)

#             model_path, model_dir_used = train_from_csv(
#                 csv_path,
#                 model_save_dir=model_dir,
#                 epochs=int(epochs),
#                 batch_size=int(batch_size),
#                 lr=float(lr),
#             )

#             st.success("✅ Training completed successfully!")

#             st.code(model_path)

#         except Exception as e:

#             st.error(f"❌ Training failed: {e}")


# # ---------------------------------------------------
# # GENERATION SECTION
# # ---------------------------------------------------

# if gen_btn:

#     with st.spinner("📊 Generating synthetic data..."):

#         try:

#             df_synth = generate_synthetic(
#                 int(n_generate),
#                 model_dir=model_dir
#             )

#             out_path = os.path.join(
#                 model_dir,
#                 "synthetic_output.csv"
#             )

#             save_synthetic(
#                 df_synth,
#                 out_path
#             )

#             st.success("✅ Synthetic data generated successfully!")

#             st.download_button(
#                 "⬇️ Download Synthetic CSV",
#                 open(out_path, "rb"),
#                 file_name="synthetic_output.csv",
#                 width='stretch'
#             )

#             st.markdown("### 📊 Generated Data Preview")

#             st.dataframe(
#                 df_synth.head(20),
#                 width='stretch'
#             )

#         except Exception as e:

#             st.error(f"❌ Generation failed: {e}")

# streamlit_app.py

# import streamlit as st
# import os
# import pandas as pd

# from genai.train_vae import train_from_csv
# from genai.generate_data import generate_synthetic, save_synthetic


# # ---------------------------------------------------
# # PAGE CONFIG (MUST BE FIRST)
# # ---------------------------------------------------

# st.set_page_config(
#     page_title="Gen-AI Synthetic Data Studio",
#     page_icon="🧠",
#     layout="wide"
# )

# # ---------------------------------------------------
# # HIDE STREAMLIT DEFAULT UI
# # ---------------------------------------------------

# st.markdown("""
# <style>

# /* Hide menu + deploy + header */
# #MainMenu {visibility: hidden;}
# header {visibility: hidden;}
# footer {visibility: hidden;}
# [data-testid="stDeployButton"] {display: none;}
# [data-testid="stToolbar"] {display: none;}
# [data-testid="stSidebarNav"] {display: none;}

# /* Better spacing */
# .block-container {
#     padding-top: 1.5rem;
# }

# /* Card-like sections */
# .section {
#     padding: 1rem;
#     border-radius: 12px;
#     background-color: #f8fafc;
#     margin-bottom: 1rem;
# }

# </style>
# """, unsafe_allow_html=True)


# # ---------------------------------------------------
# # AUTH CHECK
# # ---------------------------------------------------

# if "authenticated" not in st.session_state:
#     st.session_state.authenticated = False

# if not st.session_state.authenticated:
#     st.switch_page("pages/login.py")
#     st.stop()


# # ---------------------------------------------------
# # HEADER
# # ---------------------------------------------------

# st.markdown("""
# # 🧠 Gen-AI Synthetic Data Studio
# Generate synthetic datasets using **Variational Autoencoders (VAE)**
# """)

# st.divider()


# # ---------------------------------------------------
# # TOP CONTROL PANEL (REPLACES SIDEBAR)
# # ---------------------------------------------------

# col1, col2, col3 = st.columns(3)

# with col1:
#     st.markdown("### 📂 Dataset")
#     uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

# with col2:
#     st.markdown("### ⚙️ Training")

#     epochs = st.number_input("Epochs", 1, 500, 20)
#     batch_size = st.number_input("Batch Size", 4, 512, 32)
#     lr = st.number_input("Learning Rate", 1e-6, 1.0, 1e-3, format="%.6f")

# with col3:
#     st.markdown("### 📊 Generation")

#     n_generate = st.number_input("Rows to Generate", 1, 100000, 500)
#     model_dir = st.text_input("Model Directory", "models")

# st.divider()


# # ---------------------------------------------------
# # ACTION BUTTONS
# # ---------------------------------------------------

# btn1, btn2, btn3 = st.columns(3)

# with btn1:
#     train_btn = st.button("🚀 Train Model", width='stretch')

# with btn2:
#     gen_btn = st.button("📊 Generate Data", width='stretch')

# with btn3:
#     if st.button("🚪 Logout", width='stretch'):
#         st.session_state.authenticated = False
#         st.rerun()


# # ---------------------------------------------------
# # CSV HANDLING
# # ---------------------------------------------------

# if uploaded_file:
#     csv_path = "data/uploaded.csv"
#     os.makedirs("data", exist_ok=True)

#     with open(csv_path, "wb") as f:
#         f.write(uploaded_file.getbuffer())
# else:
#     csv_path = "./data/Bank Customer Churn Prediction.csv"


# # ---------------------------------------------------
# # DATASET INFO
# # ---------------------------------------------------

# st.info(f"📄 Dataset in use: `{csv_path}`")


# # ---------------------------------------------------
# # DATA PREVIEW
# # ---------------------------------------------------

# try:
#     df_preview = pd.read_csv(csv_path)

#     st.markdown("### 📊 Dataset Preview")

#     st.dataframe(df_preview.head(10), width='stretch')

# except:
#     st.warning("Unable to preview dataset")


# # ---------------------------------------------------
# # TRAINING
# # ---------------------------------------------------

# if train_btn:

#     with st.spinner("🧠 Training model..."):

#         try:
#             os.makedirs(model_dir, exist_ok=True)

#             model_path, _ = train_from_csv(
#                 csv_path,
#                 model_save_dir=model_dir,
#                 epochs=int(epochs),
#                 batch_size=int(batch_size),
#                 lr=float(lr),
#             )

#             st.success("✅ Training completed!")

#             st.code(model_path)

#         except Exception as e:
#             st.error(f"❌ Training failed: {e}")


# # ---------------------------------------------------
# # GENERATION
# # ---------------------------------------------------

# if gen_btn:

#     with st.spinner("📊 Generating synthetic data..."):

#         try:
#             df_synth = generate_synthetic(
#                 int(n_generate),
#                 model_dir=model_dir
#             )

#             out_path = os.path.join(model_dir, "synthetic_output.csv")

#             save_synthetic(df_synth, out_path)

#             st.success("✅ Synthetic data generated!")

#             st.download_button(
#                 "⬇️ Download CSV",
#                 open(out_path, "rb"),
#                 file_name="synthetic_output.csv",
#                 width='stretch'
#             )

#             st.markdown("### 📊 Generated Data Preview")

#             st.dataframe(df_synth.head(20), width='stretch')

#         except Exception as e:
#             st.error(f"❌ Generation failed: {e}")
            
import streamlit as st
import os
import pandas as pd

from genai.train_vae import train_from_csv
from genai.generate_data import generate_synthetic, save_synthetic

# ---------------------------------------------------
# PAGE CONFIG (MUST BE FIRST)
# ---------------------------------------------------

st.set_page_config(
    page_title="Gen-AI Synthetic Data Studio",
    page_icon="✦",
    layout="wide"
)

# ---------------------------------------------------
# STYLES
# ---------------------------------------------------

st.markdown(
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">',
    unsafe_allow_html=True
)

st.markdown("""<style>

/* ── Reset ───────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }

/* ── App shell ───────────────────────────────────── */
[data-testid="stAppViewContainer"] {
    background: #f9fafb;
    font-family: 'Inter', sans-serif;
}

/* Subtle grid texture */
[data-testid="stAppViewContainer"]::before {
    content: "";
    position: fixed;
    inset: 0;
    background-image:
        linear-gradient(rgba(99,102,241,.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(99,102,241,.03) 1px, transparent 1px);
    background-size: 40px 40px;
    pointer-events: none;
    z-index: 0;
}

/* ── Hide Streamlit chrome ───────────────────────── */
#MainMenu { visibility: hidden; }
header { visibility: hidden; }
footer { visibility: hidden; }
[data-testid="stDeployButton"] { display: none; }
[data-testid="stToolbar"] { display: none; }
[data-testid="stSidebarNav"] { display: none; }
[data-testid="stDecoration"] { display: none; }

/* ── Main block ──────────────────────────────────── */
[data-testid="stMainBlockContainer"] {
    position: relative;
    z-index: 1;
    padding: 0 2.5rem 3rem !important;
    max-width: 1280px !important;
    margin: 0 auto !important;
}

/* ── Typography ──────────────────────────────────── */
p, div, span, label, input {
    font-family: 'Inter', sans-serif !important;
}

h1, h2, h3, h4, h5 {
    font-family: 'Inter', sans-serif !important;
    color: #111827 !important;
    letter-spacing: -.02em !important;
}

/* ── Top navbar ──────────────────────────────────── */
.navbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 1.1rem 0;
    border-bottom: 1px solid #e5e7eb;
    margin-bottom: 2rem;
    background: #f9fafb;
}

.navbar-left {
    display: flex;
    align-items: center;
    gap: .75rem;
}

.navbar-logo {
    width: 34px;
    height: 34px;
    background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-size: 15px;
    font-weight: 700;
    box-shadow: 0 2px 8px rgba(99,102,241,.35);
}

.navbar-title {
    font-size: 1rem;
    font-weight: 700;
    color: #111827;
    letter-spacing: -.02em;
}

.navbar-badge {
    font-size: .68rem;
    font-weight: 600;
    color: #6366f1;
    background: #eef2ff;
    border: 1px solid #c7d2fe;
    border-radius: 99px;
    padding: 2px 8px;
}

.navbar-right {
    display: flex;
    align-items: center;
    gap: 1rem;
}

.navbar-user {
    display: flex;
    align-items: center;
    gap: .5rem;
    font-size: .825rem;
    color: #6b7280;
    font-weight: 500;
}

.navbar-avatar {
    width: 28px;
    height: 28px;
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-size: .7rem;
    font-weight: 700;
}

.status-pill {
    display: flex;
    align-items: center;
    gap: .35rem;
    font-size: .72rem;
    font-weight: 500;
    color: #059669;
    background: #ecfdf5;
    border: 1px solid #a7f3d0;
    border-radius: 99px;
    padding: 3px 10px;
}

.status-dot {
    width: 6px;
    height: 6px;
    background: #10b981;
    border-radius: 50%;
    animation: blink 2s infinite;
}

@keyframes blink {
    0%, 100% { opacity: 1; }
    50% { opacity: .3; }
}

/* ── Page header ─────────────────────────────────── */
.page-header {
    margin-bottom: 1.8rem;
}

.page-title {
    font-size: 1.5rem;
    font-weight: 700;
    color: #111827;
    letter-spacing: -.03em;
    margin-bottom: .3rem;
}

.page-subtitle {
    font-size: .875rem;
    color: #6b7280;
}

/* ── Cards ───────────────────────────────────────── */
.card {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    padding: 1.4rem 1.5rem;
    box-shadow: 0 1px 3px rgba(0,0,0,.06), 0 1px 2px rgba(0,0,0,.04);
    margin-bottom: 1rem;
}

.card-label {
    font-size: .7rem;
    font-weight: 600;
    color: #9ca3af;
    letter-spacing: .08em;
    text-transform: uppercase;
    margin-bottom: .9rem;
    display: flex;
    align-items: center;
    gap: .4rem;
}

.card-label-dot {
    width: 6px;
    height: 6px;
    background: #6366f1;
    border-radius: 50%;
    flex-shrink: 0;
}

/* ── Section divider ─────────────────────────────── */
.section-label {
    font-size: .7rem;
    font-weight: 600;
    color: #9ca3af;
    letter-spacing: .1em;
    text-transform: uppercase;
    margin: 1.5rem 0 .75rem;
    display: flex;
    align-items: center;
    gap: .6rem;
}

.section-label::after {
    content: "";
    flex: 1;
    height: 1px;
    background: #f3f4f6;
}

/* ── Inputs ──────────────────────────────────────── */
[data-testid="stNumberInput"] label,
[data-testid="stTextInput"] label,
[data-testid="stFileUploader"] label {
    font-family: 'Inter', sans-serif !important;
    font-size: .78rem !important;
    font-weight: 500 !important;
    color: #374151 !important;
    letter-spacing: -.01em !important;
    text-transform: none !important;
    margin-bottom: .3rem !important;
}

[data-testid="stNumberInput"] [data-baseweb="base-input"],
[data-testid="stTextInput"] [data-baseweb="base-input"] {
    background: white !important;
    border: 1px solid #d1d5db !important;
    border-radius: 8px !important;
    box-shadow: 0 1px 2px rgba(0,0,0,.05) !important;
}

[data-testid="stNumberInput"] [data-baseweb="base-input"]:focus-within,
[data-testid="stTextInput"] [data-baseweb="base-input"]:focus-within {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,.12) !important;
}

[data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
    color: #111827 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .875rem !important;
}

/* Number input steppers */
[data-testid="stNumberInput"] button {
    background: #f9fafb !important;
    border: 1px solid #e5e7eb !important;
    color: #6b7280 !important;
    border-radius: 6px !important;
    margin: 0 3px !important;
}

[data-testid="stNumberInput"] button:hover {
    background: #f3f4f6 !important;
    color: #374151 !important;
}

/* ── File uploader ───────────────────────────────── */
[data-testid="stFileUploader"] section {
    background: #fafafa !important;
    border: 1.5px dashed #d1d5db !important;
    border-radius: 10px !important;
}

[data-testid="stFileUploader"] section:hover {
    border-color: #6366f1 !important;
    background: #f5f3ff !important;
}

[data-testid="stFileUploader"] section p,
[data-testid="stFileUploader"] section span,
[data-testid="stFileUploader"] section small {
    color: #9ca3af !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .8rem !important;
}

/* ── General buttons ─────────────────────────────── */
[data-testid="stButton"] button {
    background: white !important;
    border: 1px solid #e5e7eb !important;
    color: #374151 !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .875rem !important;
    font-weight: 500 !important;
    padding: .55rem 1.1rem !important;
    box-shadow: 0 1px 2px rgba(0,0,0,.05) !important;
    transition: all .15s !important;
    letter-spacing: -.01em !important;
}

[data-testid="stButton"] button:hover {
    background: #f9fafb !important;
    border-color: #d1d5db !important;
    box-shadow: 0 2px 6px rgba(0,0,0,.08) !important;
}

/* Train — indigo primary */
[data-testid="stButton"]:nth-of-type(1) button {
    background: #6366f1 !important;
    border-color: #6366f1 !important;
    color: white !important;
    box-shadow: 0 2px 8px rgba(99,102,241,.3) !important;
}

[data-testid="stButton"]:nth-of-type(1) button:hover {
    background: #4f46e5 !important;
    border-color: #4f46e5 !important;
    box-shadow: 0 4px 14px rgba(99,102,241,.4) !important;
    transform: translateY(-1px) !important;
}

/* Generate — violet outline */
[data-testid="stButton"]:nth-of-type(2) button {
    background: #f5f3ff !important;
    border-color: #c4b5fd !important;
    color: #6d28d9 !important;
}

[data-testid="stButton"]:nth-of-type(2) button:hover {
    background: #ede9fe !important;
    border-color: #a78bfa !important;
}

/* Logout — red ghost */
[data-testid="stButton"]:nth-of-type(3) button {
    background: white !important;
    border-color: #fca5a5 !important;
    color: #ef4444 !important;
}

[data-testid="stButton"]:nth-of-type(3) button:hover {
    background: #fef2f2 !important;
    border-color: #f87171 !important;
}

/* ── Download button ─────────────────────────────── */
[data-testid="stDownloadButton"] button {
    background: #6366f1 !important;
    border: 1px solid #6366f1 !important;
    color: white !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .875rem !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 8px rgba(99,102,241,.3) !important;
}

[data-testid="stDownloadButton"] button:hover {
    background: #4f46e5 !important;
    box-shadow: 0 4px 14px rgba(99,102,241,.4) !important;
    transform: translateY(-1px) !important;
}

/* ── Dataframe ───────────────────────────────────── */
[data-testid="stDataFrame"] {
    border: 1px solid #e5e7eb !important;
    border-radius: 10px !important;
    overflow: hidden !important;
    box-shadow: 0 1px 3px rgba(0,0,0,.05) !important;
}

/* ── Alerts ──────────────────────────────────────── */
[data-testid="stAlert"] {
    border-radius: 10px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .85rem !important;
}

/* ── Spinner ─────────────────────────────────────── */
[data-testid="stSpinner"] p {
    color: #6366f1 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .85rem !important;
}

/* ── Code ────────────────────────────────────────── */
[data-testid="stCode"] {
    background: #f8fafc !important;
    border: 1px solid #e5e7eb !important;
    border-radius: 8px !important;
}

[data-testid="stCode"] code {
    font-family: 'JetBrains Mono', monospace !important;
    font-size: .8rem !important;
    color: #4f46e5 !important;
}

/* ── Divider ─────────────────────────────────────── */
hr { border-color: #f3f4f6 !important; margin: 1.5rem 0 !important; }

/* ── Column gaps ─────────────────────────────────── */
[data-testid="stHorizontalBlock"] { gap: 1rem !important; }

/* ── Input tooltip ───────────────────────────────── */
[data-testid="InputInstructions"] { display: none !important; }

/* ── Scrollbar ───────────────────────────────────── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #f9fafb; }
::-webkit-scrollbar-thumb { background: #e5e7eb; border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: #d1d5db; }

</style>""", unsafe_allow_html=True)


# ---------------------------------------------------
# AUTH CHECK
# ---------------------------------------------------

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.switch_page("pages/login.py")
    st.stop()

logged_in_user = st.session_state.get("logged_in_user", "User")
avatar_letter = logged_in_user[0].upper() if logged_in_user else "U"

# ---------------------------------------------------
# NAVBAR
# ---------------------------------------------------

st.markdown(
    '<div class="navbar">'
    '<div class="navbar-left">'
    '<div class="navbar-logo">✦</div>'
    '<span class="navbar-title">Gen-AI Studio</span>'
    '<span class="navbar-badge">Synthetic Data</span>'
    '</div>'
    '<div class="navbar-right">'
    '<div class="status-pill"><div class="status-dot"></div>Ready</div>'
    '<div class="navbar-user">'
    '<div class="navbar-avatar">' + avatar_letter + '</div>'
    + logged_in_user +
    '</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True
)

# ---------------------------------------------------
# PAGE HEADER
# ---------------------------------------------------

st.markdown("""
<div class="page-header">
    <div class="page-title">Synthetic Data Workspace</div>
    <div class="page-subtitle">Train a VAE model on your dataset and generate high-quality synthetic data</div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------
# CONFIG PANELS
# ---------------------------------------------------

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown('<div class="card"><div class="card-label"><div class="card-label-dot"></div>Dataset</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"], label_visibility="collapsed")
    st.markdown('<p style="font-size:.72rem;color:#9ca3af;margin-top:.4rem;">Supported format: .csv</p>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="card"><div class="card-label"><div class="card-label-dot"></div>Training Config</div>', unsafe_allow_html=True)
    epochs = st.number_input("Epochs", 1, 500, 20)
    batch_size = st.number_input("Batch Size", 4, 512, 32)
    lr = st.number_input("Learning Rate", 1e-6, 1.0, 1e-3, format="%.6f")
    st.markdown('</div>', unsafe_allow_html=True)

with col3:
    st.markdown('<div class="card"><div class="card-label"><div class="card-label-dot"></div>Generation Config</div>', unsafe_allow_html=True)
    n_generate = st.number_input("Rows to Generate", 1, 100000, 500)
    model_dir = st.text_input("Model Directory", "models")
    st.markdown('</div>', unsafe_allow_html=True)

# ---------------------------------------------------
# ACTION BUTTONS
# ---------------------------------------------------

st.markdown('<div style="height:.25rem"></div>', unsafe_allow_html=True)

btn1, btn2, btn3, _ = st.columns([1.6, 1.8, .8, 2])

with btn1:
    train_btn = st.button("→  Train Model", width='stretch')

with btn2:
    gen_btn = st.button("⊕  Generate Synthetic Data", width='stretch')

with btn3:
    if st.button("Logout", width='stretch'):
        st.session_state.authenticated = False
        st.rerun()

st.markdown('<div style="height:1rem"></div>', unsafe_allow_html=True)

# ---------------------------------------------------
# CSV HANDLING
# ---------------------------------------------------

if uploaded_file:
    csv_path = "data/uploaded.csv"
    os.makedirs("data", exist_ok=True)
    with open(csv_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
else:
    csv_path = "./data/Bank Customer Churn Prediction.csv"

# ---------------------------------------------------
# DATASET INFO BAR
# ---------------------------------------------------

try:
    df_check = pd.read_csv(csv_path)
    rows, cols = df_check.shape
    fname = os.path.basename(csv_path)
    st.markdown(
        '<div style="display:flex;align-items:center;justify-content:space-between;'
        'background:white;border:1px solid #e5e7eb;border-radius:10px;'
        'padding:.85rem 1.4rem;margin-bottom:1.2rem;'
        'box-shadow:0 1px 3px rgba(0,0,0,.05);font-family:Inter,sans-serif;font-size:.825rem;">'
        '<div style="display:flex;align-items:center;gap:.75rem;">'
        '<div style="width:30px;height:30px;background:#eef2ff;border-radius:7px;'
        'display:flex;align-items:center;justify-content:center;font-size:14px;">📄</div>'
        '<div>'
        '<div style="font-weight:600;color:#111827;">' + fname + '</div>'
        '<div style="font-size:.72rem;color:#9ca3af;margin-top:1px;">Active dataset</div>'
        '</div></div>'
        '<div style="display:flex;gap:1.5rem;">'
        '<div style="text-align:center;">'
        '<div style="font-size:1rem;font-weight:700;color:#6366f1;">' + f"{rows:,}" + '</div>'
        '<div style="font-size:.7rem;color:#9ca3af;">rows</div>'
        '</div>'
        '<div style="width:1px;background:#f3f4f6;"></div>'
        '<div style="text-align:center;">'
        '<div style="font-size:1rem;font-weight:700;color:#6366f1;">' + str(cols) + '</div>'
        '<div style="font-size:.7rem;color:#9ca3af;">columns</div>'
        '</div></div></div>',
        unsafe_allow_html=True
    )
except Exception:
    st.markdown(
        '<div style="background:#fef2f2;border:1px solid #fecaca;border-radius:10px;'
        'padding:.85rem 1.4rem;margin-bottom:1.2rem;'
        'font-family:Inter,sans-serif;font-size:.825rem;color:#ef4444;">'
        '⚠ No dataset found — upload a CSV or place one in ./data/'
        '</div>',
        unsafe_allow_html=True
    )

# ---------------------------------------------------
# DATA PREVIEW
# ---------------------------------------------------

try:
    df_preview = pd.read_csv(csv_path)
    st.markdown('<div class="section-label">Dataset Preview</div>', unsafe_allow_html=True)
    st.dataframe(df_preview.head(10), width='stretch', hide_index=False)
except Exception:
    st.warning("Unable to preview dataset.")

# ---------------------------------------------------
# TRAINING
# ---------------------------------------------------

if train_btn:
    with st.spinner("Training VAE model — this may take a moment..."):
        try:
            os.makedirs(model_dir, exist_ok=True)
            model_path, _ = train_from_csv(
                csv_path,
                model_save_dir=model_dir,
                epochs=int(epochs),
                batch_size=int(batch_size),
                lr=float(lr),
            )
            st.success("✓  Model trained successfully.")
            st.code(model_path)
        except Exception as e:
            st.error(f"Training failed: {e}")

# ---------------------------------------------------
# GENERATION
# ---------------------------------------------------

if gen_btn:
    with st.spinner("Generating synthetic data..."):
        try:
            df_synth = generate_synthetic(int(n_generate), model_dir=model_dir)
            out_path = os.path.join(model_dir, "synthetic_output.csv")
            save_synthetic(df_synth, out_path)
            st.success("✓  Synthetic data generated successfully.")
            st.download_button(
                "↓  Download synthetic_output.csv",
                open(out_path, "rb"),
                file_name="synthetic_output.csv",
                width='stretch',
            )
            st.markdown('<div class="section-label">Generated Data Preview</div>', unsafe_allow_html=True)
            st.dataframe(df_synth.head(20), width='stretch')
        except Exception as e:
            st.error(f"Generation failed: {e}")