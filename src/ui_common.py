"""Shared study routing. Demo writes are isolated per browser session."""
from pathlib import Path
import uuid
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]


def setup_mode():
    mode = st.sidebar.selectbox('Chế độ làm việc', ['Demo', 'Research'], key='workspace_mode')
    if 'workspace_id' not in st.session_state:
        st.session_state.workspace_id = uuid.uuid4().hex
    st.sidebar.caption('Demo lưu riêng theo phiên. Research lưu vào vùng nghiên cứu mới.')
    st.markdown('<style>:root {--primary-color:#177d8d;} h1,h2,h3{color:#174660;} .stApp{font-family:Arial,sans-serif;}</style>', unsafe_allow_html=True)
    return mode


def writable_results():
    mode = st.session_state.get('workspace_mode','Demo')
    sid = st.session_state.get('workspace_id','local')
    return ROOT/'results'/('demo' if mode == 'Demo' else 'research')/sid


def guard_study():
    if st.session_state.get('ab_active',False):
        st.info('Phiên A/B đang diễn ra. Vui lòng hoàn tất tại trang Thử nghiệm A/B trước khi xem kết quả.')
        st.stop()
