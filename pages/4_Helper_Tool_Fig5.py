"""Standalone Streamlit page. Run from project root: python -m streamlit run app.py"""
from pathlib import Path
from datetime import datetime, timezone
import csv
import time
import uuid
import sys
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.helper_tool_fig5 import QUESTIONS, next_step

OUT = ROOT / 'results' / 'thu_nghiem_nguoi_dung' / 'helper_fig5'
OUT.mkdir(parents=True, exist_ok=True)

st.set_page_config(page_title='Helper Tool – Fig. 5', page_icon='🔎', layout='centered')
import sys as _sys
if str(ROOT) not in _sys.path:
    _sys.path.insert(0, str(ROOT))
from src.ui_common import setup_mode, guard_study, writable_results
guard_study()
setup_mode()
if OUT == ROOT / 'results' / 'thu_nghiem_nguoi_dung' / 'helper_fig5':
    OUT = writable_results() / "helper_fig5"
    OUT.mkdir(parents=True, exist_ok=True)

st.title('🔎 Helper Tool – Squid')
st.caption('Tái dựng cây câu hỏi theo Vasalou et al. (2025), Hình 5, trang 7. Không phải mã gốc; không tự động phát hiện tấn công.')
st.info('Người thử nghiệm phải quan sát giao diện Squid, biểu đồ và nhật ký trước khi trả lời. Không xem nhãn tấn công của kịch bản trước khi kết thúc.')

if 'ht_id' not in st.session_state:
    st.session_state.ht_id = str(uuid.uuid4())
    st.session_state.ht_started = time.time()
    st.session_state.ht_answers = {}
    st.session_state.ht_saved = False

st.text_input('Mã lượt thử (không nhập tên thật)', value=st.session_state.ht_id, disabled=True)

step, result = next_step(st.session_state.ht_answers)

if step:
    q = QUESTIONS[step]
    st.subheader(q.title)
    st.write(q.instruction)
    st.caption(f'Đã trả lời {len(st.session_state.ht_answers)} bước. Cây quyết định có nhánh rẽ, không nhất thiết hỏi tất cả các câu.')
    with st.form(f'answer_{st.session_state.ht_id}_{step}'):
        yes = st.radio('Kết quả quan sát', ['Có', 'Không'], index=None, horizontal=True,
                       key=f'ht_choice_{st.session_state.ht_id}_{step}')
        # Form choices reach Python only on submit, so the submit button must
        # stay enabled before a choice has reached the server.
        submitted = st.form_submit_button('Ghi nhận và tiếp tục')
    if submitted:
        if yes is None:
            st.error('Hãy chọn Có hoặc Không trước khi tiếp tục.')
        else:
            st.session_state.ht_answers[step] = (yes == 'Có')
            st.rerun()
else:
    st.success('Đã hoàn tất các bước kiểm tra.')
    if result.status == 'attack':
        st.subheader(f'Kết luận: Nghi vấn {result.diagnosis}')
    elif result.status == 'connection_issue':
        st.subheader('Kết luận: Cần xử lý kết nối trước')
    else:
        st.subheader('Kết luận: Không đủ dấu hiệu / báo động nhầm')
    st.write(result.reason)
    st.markdown('**Biện pháp được hướng dẫn:**')
    st.write(result.action)
    st.warning('Đây là đề xuất của Helper Tool. Trong thử nghiệm người dùng, phải ghi riêng hành động mà người tham gia thực sự chọn; không coi đề xuất này là đã khắc phục thành công.')
    if not st.session_state.ht_saved:
        row = {
            'trial_id': st.session_state.ht_id,
            'finished_utc': datetime.now(timezone.utc).isoformat(),
            'duration_seconds': round(time.time()-st.session_state.ht_started, 2),
            'status': result.status,
            'diagnosis': result.diagnosis or '',
            'action_suggested': result.action,
        }
        row.update({f'answer_{key}': ('yes' if st.session_state.ht_answers.get(key) else 'no') if key in st.session_state.ht_answers else '' for key in QUESTIONS})
        path = OUT / f'{st.session_state.ht_id}.csv'
        with open(path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=row.keys()); writer.writeheader(); writer.writerow(row)
        st.session_state.ht_saved = True
    st.caption('Các câu trả lời, kết luận và thời gian đã được lưu tại results/thu_nghiem_nguoi_dung/helper_fig5/.')

if st.button('Bắt đầu lượt thử mới', type='secondary'):
    for key in ['ht_id','ht_started','ht_answers','ht_saved']:
        st.session_state.pop(key, None)
    st.rerun()
