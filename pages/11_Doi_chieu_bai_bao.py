from pathlib import Path
import sys
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.ui_common import setup_mode,guard_study
st.set_page_config(page_title='Đối chiếu bài báo',layout='wide');guard_study();setup_mode()
st.title('Đối chiếu với nghiên cứu gốc')
choice=st.selectbox('Tài liệu', ['PAPER_MAPPING.md','RESEARCH_GAP.md','RELATED_WORK.md','CODE_REVIEW.md'])
path=ROOT/'docs'/choice
if path.exists():st.markdown(path.read_text(encoding='utf-8'))
else:st.info('Tài liệu chưa được sinh.')
