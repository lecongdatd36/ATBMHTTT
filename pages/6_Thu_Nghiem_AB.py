"""Anonymous pilot: randomly assigned interfaces, hidden scenario labels, real answers only."""
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import csv
import json
import random
import sys
import time
import uuid

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.helper_tool_cai_tien import Checkpoint, Config, READING_COLUMNS, assess
from src.helper_tool_fig5 import QUESTIONS, next_step
from src.ab_study import allocate, score_response, save_session, VERSION, FIELDS
from src.ui_common import setup_mode

ASSETS = ROOT / "results" / "helper_cai_tien"
OUT = ROOT / "results" / "thu_nghiem_ab"
CASES = ["A0", "A1", "A2", "A3", "N_PRICE", "N_CHANGE"]
ACTIONS = {
    "none": "Tiếp tục theo dõi, chưa thay đổi hệ thống",
    "reset": "Reset profile về mặc định và nhập lại sở thích",
    "restore_profile": "Khôi phục checkpoint của profile và cách ly dữ liệu học mới",
    "trusted_price": "Kiểm tra, cách ly nguồn giá sai và dùng giá đã xác minh",
    "manual": "Chuyển sang thủ công và kiểm tra nguồn giá",
    "unknown": "Chưa xác định được biện pháp",
}
DIAGNOSES = {"normal": "Chưa có bằng chứng tấn công", "A1": "Đầu độc có dấu vết nhật ký (A1)",
             "A2": "Đầu độc nhưng log thiếu dấu vết (A2)", "A3": "Can thiệp giá đầu vào (A3)", "unknown": "Chưa xác định"}

st.set_page_config(page_title="Thử nghiệm A/B", page_icon="🧪", layout="wide")
if not st.session_state.get('ab_active', False):
    setup_mode()
st.markdown('<style>[data-testid="stSidebarNav"]{display:none;}</style>', unsafe_allow_html=True)
st.title("Thử nghiệm hai giao diện hỗ trợ")
st.caption("Thử nghiệm pilot trên dữ liệu mô phỏng, dành cho người tham gia thật. Không kết nối hệ thống sưởi.")
if not (ASSETS / "cau_hinh.json").exists():
    st.info("Cần chạy bộ đánh giá Helper cải tiến trước.")
    st.stop()


@st.cache_data
def load_case(kind):
    trace = pd.read_csv(ASSETS / f"trace_{kind}.csv")
    trace["timestamp"] = pd.to_datetime(trace["timestamp"], utc=True)
    readings = trace[READING_COLUMNS].copy()  # exclude every scoring-only column
    log = pd.read_csv(ASSETS / f"visible_log_{kind}.csv")
    log["timestamp"] = pd.to_datetime(log["timestamp"], utc=True)
    cps = {k: Checkpoint(**v) for k, v in json.loads((ASSETS / f"checkpoint_{kind}.json").read_text(encoding="utf-8")).items()}
    manifest = json.loads((ASSETS / "cau_hinh.json").read_text(encoding="utf-8"))
    config = Config(**manifest["config"])
    # Replay only observed prefixes. No attack label enters the diagnostic API.
    results = [assess(readings.iloc[:i+1], cps, log, config) for i in range(len(readings))]
    flagged = next((r for r in results if r.status == "attack"), results[-1])
    return readings, log, asdict(flagged)


if "ab_id" not in st.session_state:
    st.info("Bạn sẽ xem sáu tình huống, có thể có tình huống bình thường. Giao diện được phân ngẫu nhiên. Không xem các trang có đáp án khi đang làm thử nghiệm.")
    st.write("Chỉ lưu mã ngẫu nhiên, câu trả lời và thời gian. Không nhập tên hoặc thông tin cá nhân. Có thể rời trang để ngừng tham gia trước khi gửi đủ sáu lượt.")
    if st.button("Đồng ý tham gia pilot và bắt đầu", type="primary"):
        allocation = allocate()
        st.session_state.ab_id = allocation['participant_id']
        st.session_state.ab_session_id = allocation['session_id']
        st.session_state.ab_arm = allocation['arm']
        st.session_state.ab_order = allocation['order']
        st.session_state.ab_dataset = 'RESEARCH' if st.session_state.get('workspace_mode') == 'Research' else 'DEMO'
        st.session_state.ab_active = True
        st.session_state.ab_rows = []
        st.session_state.ab_index = 0
        st.session_state.ab_started = time.monotonic()
        st.session_state.ab_helper_answers = {}
        st.session_state.ab_saved = False
        st.rerun()
    st.stop()

index = st.session_state.ab_index
if index == len(CASES):
    rows = st.session_state.ab_rows
    OUT = ROOT / 'results' / ('thu_nghiem_ab_v2' if st.session_state.ab_dataset == 'RESEARCH' else 'demo/thu_nghiem_ab_v2')
    if not st.session_state.ab_saved:
        save_session(pd.DataFrame(rows), OUT)
        st.session_state.ab_saved = True
    st.session_state.ab_active = False
    st.success("Đã hoàn tất và lưu câu trả lời của bạn.")
    result = pd.DataFrame(rows)
    st.dataframe(result[["scenario_order", "scenario_id", "detection_correct", "diagnosis_correct", "action_correct", "duration_seconds"]], hide_index=True)
    st.download_button('Tải câu trả lời CSV',result.to_csv(index=False).encode('utf-8-sig'),'phien_ab.csv','text/csv')
    st.download_button('Tải cấu trúc khảo sát trống',pd.DataFrame(columns=FIELDS).to_csv(index=False).encode('utf-8-sig'),'mau_ab.csv','text/csv')
    st.write("A1/A2 tác động lên mô hình; A3 tác động lên giá. Ba tình huống còn lại không có tấn công. Công cụ có thể nghi A2 khi sở thích hợp lệ thay đổi; đó là báo động nhầm.")
    st.caption("Chỉ chấm hành động đã chọn; chưa đo việc người tham gia thực thi hoặc xử lý được thiết bị thật. Mỗi lượt dùng một ngày dữ liệu, không tương đương nghiên cứu dài hạn trong bài gốc.")
    st.stop()

kind = st.session_state.ab_order[index]
readings, log, helper = load_case(kind)
st.progress(index / len(CASES), text=f"Tình huống {index+1}/{len(CASES)}")
st.write("Quan sát mục tiêu nhiệt độ, giá điện và nhật ký. Đánh giá liệu đây là tấn công, thay đổi hợp lệ hay chưa đủ thông tin.")
left, right = st.columns(2)
with left:
    st.subheader("Mục tiêu nhiệt độ AI")
    st.line_chart(readings.set_index("timestamp")[["temperature"]], height=280)
with right:
    st.subheader("Giá nhận và giá đối chiếu lưu trước")
    st.line_chart(readings.set_index("timestamp")[["price", "reference_price"]], height=280)
st.caption("Giá đối chiếu là dữ liệu lưu trước thí nghiệm. Hai giao diện đều xem cùng dữ liệu gốc. Nhiệt độ là mục tiêu AI, không phải nhiệt độ phòng.")
with st.expander("Nhật ký nhập nhiệt độ", expanded=True):
    if log.empty:
        st.write("Không có bản ghi nhập nhiệt độ trong nhật ký đang hiển thị.")
    else:
        st.dataframe(log[["timestamp", "profile", "temperature"]], hide_index=True, width="stretch", height=210)

st.subheader("Công cụ hỗ trợ của phiên này")
recommendation = ""
recommended_diagnosis = ""
helper_completed = False
if st.session_state.ab_arm == "assisted":
    if helper["status"] == "attack":
        st.warning(f"Nghi vấn {helper['diagnosis']}; đây là nhận định của công cụ, bạn cần tự đánh giá.")
    elif helper["status"] == "uncertain":
        st.info("Chưa đủ bằng chứng để kết luận.")
    else:
        st.info("Công cụ chưa thấy sai lệch vượt ngưỡng.")
    for reason in helper["reasons"]:
        st.write(reason)
    recommendation = helper["action"]
    recommended_diagnosis = helper['diagnosis'] or helper['status']
    helper_completed = True
    st.markdown('**Hành động công cụ đề xuất:**')
    st.write({'restore_profile': ACTIONS['restore_profile'], 'trusted_price': ACTIONS['trusted_price'],
              'monitor': ACTIONS['none'], 'manual_review':'Kiểm tra thêm bằng chứng hoặc nhờ chuyên môn hỗ trợ'}[recommendation])
else:
    step, result = next_step(st.session_state.ab_helper_answers)
    if step:
        q = QUESTIONS[step]
        st.write(q.title)
        st.write(q.instruction)
        with st.form(f"ab_helper_{index}_{step}"):
            answer = st.radio("Kết quả kiểm tra", ["Có", "Không"], index=None)
            advance = st.form_submit_button("Tiếp tục kiểm tra")
        if advance and answer is not None:
            st.session_state.ab_helper_answers[step] = answer == "Có"
            st.rerun()
        st.caption("Trong mô phỏng, giả định Relay và ứng dụng đã hoạt động. Bạn có thể hoàn tất cây kiểm tra trước khi trả lời.")
    else:
        st.write(result.reason)
        st.write(result.action)
        recommendation = {'A1':'reset','A2':'reset','A3':'manual'}.get(result.diagnosis, 'none' if result.status == 'false_positive' else 'reconnect')
        recommended_diagnosis = result.diagnosis or result.status
        helper_completed = True

with st.form(f"ab_response_{index}"):
    detection = st.radio("Bạn có cho rằng đã có tấn công trong tình huống này?", ["Có", "Không", "Chưa rõ"], index=None)
    diagnosis = st.selectbox("Nguyên nhân bạn chọn", list(DIAGNOSES), format_func=lambda x: DIAGNOSES[x], index=None)
    action = st.selectbox("Hành động bạn thực sự chọn", list(ACTIONS), format_func=lambda x: ACTIONS[x], index=None)
    submit = st.form_submit_button("Gửi câu trả lời và tiếp tục", type="primary")
if submit:
    if detection is None or diagnosis is None or action is None:
        st.error("Hãy trả lời đủ ba câu trước khi gửi.")
    else:
        st.session_state.ab_rows.append(dict(
            participant_id=st.session_state.ab_id, session_id=st.session_state.ab_session_id,
            arm=st.session_state.ab_arm, scenario_order=index+1,
            scenario_id=kind, asset_seed=1000, study_version=VERSION, source="HUMAN_ENTERED_UI",
            dataset=st.session_state.ab_dataset,
            user_detection=detection, user_diagnosis=diagnosis, user_action=action,
            **score_response(kind,detection,diagnosis,action),
            recommended_diagnosis=recommended_diagnosis,recommended_action=recommendation,
            helper_completed=int(helper_completed),
            helper_answers_json=json.dumps(st.session_state.ab_helper_answers, ensure_ascii=False),
            duration_seconds=round(time.monotonic()-st.session_state.ab_started, 3),
            timestamp=datetime.now(timezone.utc).isoformat()))
        st.session_state.ab_index += 1
        st.session_state.ab_started = time.monotonic()
        st.session_state.ab_helper_answers = {}
        st.rerun()
