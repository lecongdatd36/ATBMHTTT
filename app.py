from pathlib import Path
from datetime import datetime, timezone
import csv
import json
import secrets

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'
DATA = ROOT / 'data' / 'processed' / 'octopus_london_2019.csv'
STUDY = OUT / 'thu_nghiem_nguoi_dung.csv'

st.set_page_config(page_title='Squid | Tái hiện bài báo', page_icon='🏠', layout='wide')
import sys as _sys
if str(ROOT) not in _sys.path:
    _sys.path.insert(0, str(ROOT))
from src.ui_common import setup_mode, guard_study, writable_results
guard_study()
setup_mode()
STUDY = writable_results() / "thu_nghiem_noi_bo.csv"

st.title('🏠 SQUID — Hệ thống sưởi thông minh và an toàn AI')
st.caption('Nguyên mẫu tái hiện có chọn lọc DOI 10.1016/j.cose.2024.104112. Giá điện Octopus London 2019 là dữ liệu thực; nhiệt độ người dùng và tấn công là mô phỏng.')

@st.cache_data
def read_csv(name):
    p = OUT / name
    if not p.exists():
        return None
    return pd.read_csv(p)

@st.cache_data
def read_json(name):
    p = OUT / name
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding='utf-8'))

required = ['a1_so_sanh.csv', 'a2_so_sanh.csv', 'a3_so_sanh.csv', 'a1_sau_khoi_phuc.csv', 'a2_sau_khoi_phuc.csv', 'a3_sau_khoi_phuc.csv']
missing = [p for p in required if not (OUT / p).exists()]
if missing:
    st.error('Thiếu dữ liệu thực nghiệm: ' + ', '.join(missing))
    st.code('python src\\tan_cong_a1.py\npython src\\tan_cong_a2.py\npython src\\tan_cong_a3.py\npython src\\kiem_tra_khoi_phuc.py', language='powershell')
    st.stop()

frames = {
    'A1': read_csv('a1_sau_khoi_phuc.csv'),
    'A2': read_csv('a2_sau_khoi_phuc.csv'),
    'A3': read_csv('a3_sau_khoi_phuc.csv'),
}
columns = {
    'A1': ('truoc_tan_cong', 'sau_tan_cong', 'sau_reset'),
    'A2': ('before_A2', 'after_A2', 'sau_reset'),
    'A3': ('du_doan_binh_thuong', 'du_doan_khi_a3', 'nhiet_do_dieu_khien'),
}
metrics = {key: read_json(key.lower() + '_ket_qua.json') or {} for key in frames}
original = read_csv('octopus_london_2019.csv') if False else (pd.read_csv(DATA) if DATA.exists() else None)
reference_price = float(original['price_p_per_kwh'].median()) if original is not None else 8.904


def fitted_coeff(scenario, attacked=False):
    m = metrics[scenario]
    if scenario == 'A1':
        k = 'tham_so_sau' if attacked else 'tham_so_truoc'
    elif scenario == 'A2':
        k = 'model_after' if attacked else 'model_before'
    else:
        k = 'tham_so_mo_hinh_khong_doi'
    return np.asarray(m.get(k, [np.nan, np.nan]), dtype=float)


def draw_curve(frame, chosen, include_recovery=True, show_actual=True):
    first, second, recovery = columns[chosen]
    fig = go.Figure()
    for key, label, color in [(first, 'Trước tấn công', '#1775c9'), (second, 'Trong / sau tấn công', '#e96532')]:
        fig.add_trace(go.Scatter(x=frame['timestamp'], y=frame[key], name=label, mode='lines', line=dict(color=color, width=3)))
    if include_recovery and recovery in frame.columns:
        label = 'Chế độ điều khiển sau xử lý' if chosen == 'A3' else 'Sau reset profile'
        fig.add_trace(go.Scatter(x=frame['timestamp'], y=frame[recovery], name=label, mode='lines', line=dict(color='#20a087', dash='dash')))
    if chosen == 'A3':
        fig.add_vrect(x0='2019-01-01 15:00:00+00:00', x1='2019-01-01 20:00:00+00:00', opacity=0.13, fillcolor='orange', line_width=0)
    fig.update_layout(height=410, xaxis_title='Thời điểm (UTC)', yaxis_title='Nhiệt độ mục tiêu (°C)', hovermode='x unified', margin=dict(l=20, r=10, t=25, b=20))
    return fig


def status_gauge(slope):
    # Quy ước cảnh báo riêng của nhóm, KHÔNG lấy ngưỡng phân loại từ tác giả.
    sensitivity = -slope
    if sensitivity < 0:
        return 'Âm / đảo chiều', 'Mô hình dự đoán nóng hơn khi giá tăng.'
    if sensitivity < 0.02:
        return 'Rất thấp', 'Nhiệt độ ít phản ứng với giá.'
    if sensitivity < 0.10:
        return 'Thấp', 'Nhiệt độ giảm nhẹ khi giá tăng.'
    if sensitivity < 0.30:
        return 'Trung bình', 'Nhiệt độ giảm vừa phải khi giá tăng.'
    if sensitivity < 0.50:
        return 'Cao', 'Nhiệt độ giảm mạnh khi giá tăng.'
    return 'Rất cao', 'Nhiệt độ giảm rất mạnh khi giá tăng.'


def temperature_at_price(coeff, p):
    return float(coeff[0] + coeff[1] * (p - reference_price))


def price_plot(frame, chosen):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=frame['timestamp'], y=frame['price_p_per_kwh'], name='Giá Octopus thật', mode='lines'))
    if chosen == 'A3':
        fig.add_trace(go.Scatter(x=frame['timestamp'], y=frame['gia_dien_bi_sua'], name='Giá hệ thống nhận khi A3', mode='lines'))
    fig.update_layout(height=280, xaxis_title='Thời điểm', yaxis_title='pence/kWh', hovermode='x unified', margin=dict(l=15, r=10, t=10, b=10))
    return fig


tab_overview, tab_ai, tab_cases, tab_logs, tab_helper, tab_study = st.tabs([
    '🏠 Tổng quan', 'Giải thích AI', '📈 A1–A3', '📋 Nhật ký', '🛡️ Helper Tool', '🧪 Kiểm thử người dùng'
])

with tab_overview:
    st.subheader('Dữ liệu và tiến độ thực nghiệm')
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Giá Octopus 2019', f'{len(original):,}' if original is not None else 'Không có file')
    c2.metric('A1 — đầu vào giả', 40)
    c3.metric('A2 — đầu vào giả', 120)
    c4.metric('A3 — thời lượng', '5 giờ')
    st.write('**Luồng tái hiện:** giá năng lượng → hồi quy Bayesian → nhiệt độ mục tiêu → can thiệp A1/A2/A3 → dấu hiệu người dùng thấy → biện pháp xử lý.')
    st.info('Các phép thử đã có kết quả thực tế do script tạo ra. Mô hình nhiệt độ, kịch bản thời gian, cách ẩn log và giới hạn cảnh báo được xây dựng cho nguyên mẫu; không phải dữ liệu nghiên cứu hộ gia đình của tác giả.')
    st.warning('Nhiệt độ trên biểu đồ là **nhiệt độ mục tiêu dự đoán**, không phải nhiệt độ phòng đo bằng van thông minh. Hệ thống này chưa kết nối thiết bị vật lý.')
    st.markdown('**Đối chiếu cơ chế với bài báo:** A1 có đầu vào nhiệt độ giả; A2 xóa dấu vết đầu vào giả nhưng quyết định AI bất thường có thể vẫn xuất hiện; A3 làm sai dữ liệu giá điện mà không sửa mô hình. Công cụ dưới đây không được dùng để khẳng định đã tái lập nghiên cứu 10 hộ gia đình.')

with tab_ai:
    st.subheader('Giải thích AI — giá điện, nhiệt độ và độ nhạy giá')
    scen = st.selectbox('Chọn trạng thái mô hình', ['A1', 'A2', 'A3'], key='ai_scen')
    affected = st.radio('Trạng thái', ['Mô hình sạch', 'Mô hình / dữ liệu bị tấn công'], horizontal=True, key='ai_status')
    attacked = affected.startswith('Mô hình /')
    coeff = fitted_coeff(scen, attacked=attacked)
    if not np.isfinite(coeff).all():
        st.error('Thiếu hệ số mô hình trong JSON. Hãy kiểm tra kết quả thực nghiệm.')
    else:
        # Model in the local scripts is centered at price_ref. Convert intercept to p=0 for correct interpretation.
        intercept_free = float(coeff[0] - coeff[1] * reference_price)
        level, detail = status_gauge(float(coeff[1]))
        a, b, c, d = st.columns(4)
        a.metric('Nhiệt độ khi giá = 0', f'{intercept_free:.2f} °C')
        b.metric('Độ dốc theo giá', f'{coeff[1]:+.4f} °C/(p/kWh)')
        c.metric('Giá tham chiếu', f'{reference_price:.3f} p/kWh')
        d.metric('Đánh giá độ nhạy (nhóm)', level)
        st.caption('Thang phân loại độ nhạy bên trên là quy ước MINH HỌA do nhóm đặt, không phải sáu ngưỡng chuẩn hóa đã được tác giả công bố.')
        st.info(detail)
        frame = frames[scen]
        st.plotly_chart(draw_curve(frame, scen, include_recovery=False), width="stretch")
        st.plotly_chart(price_plot(frame, scen), width="stretch")
        st.markdown('#### Biểu đồ phản ứng của mô hình theo giá điện')
        price_axis = np.linspace(0, max(40, float(frame['price_p_per_kwh'].max()) * 1.1), 100)
        fig = go.Figure()
        for label, m in [('Mô hình sạch', fitted_coeff(scen, False)), ('Mô hình sau can thiệp', fitted_coeff(scen, True))]:
            fig.add_trace(go.Scatter(x=price_axis, y=m[0] + m[1] * (price_axis - reference_price), name=label))
        fig.update_layout(height=310, xaxis_title='Giá điện (pence/kWh)', yaxis_title='Nhiệt độ mục tiêu (°C)')
        st.plotly_chart(fig, width="stretch")
        st.caption('Đồ thị này mô tả quan hệ tuyến tính theo các tham số đã lưu. Chưa tái dựng toàn bộ lịch sử Bayesian posterior và khoảng tin cậy theo từng lần nhập của nghiên cứu gốc.')

with tab_cases:
    selected = st.selectbox('Chọn tình huống', ['A1', 'A2', 'A3'], key='case_selected')
    st.plotly_chart(draw_curve(frames[selected], selected), width="stretch")
    first, second, _ = columns[selected]
    frame = frames[selected]
    diff = np.abs(frame[second] - frame[first])
    if selected == 'A3':
        mask = frame['dang_bi_tan_cong'].astype(bool)
        st.metric('Sai lệch trung bình trong 5 giờ', f'{diff[mask].mean():.4f} °C')
        st.caption('A3 chỉ đổi giá điện đầu vào; tham số Bayesian không thay đổi. Sau 20:00, giá và dự đoán trở lại bình thường.')
    else:
        st.metric('Sai lệch trung bình toàn ngày', f'{diff.mean():.4f} °C')
        st.caption('A1/A2: đây là sai lệch nhiệt độ MỤC TIÊU giữa hai mô hình, không phải nhiệt độ phòng thực đo.')
    with st.expander('Xem dữ liệu và tải CSV'):
        st.dataframe(frame, width="stretch")
        st.download_button('Tải bảng này', frame.to_csv(index=False).encode('utf-8-sig'), file_name=f'{selected.lower()}_bang_so_sanh.csv', mime='text/csv')
    with st.expander('Thông số thực nghiệm'):
        st.json(metrics[selected])

with tab_logs:
    st.subheader('Nhật ký theo điều kiện người dùng có thể quan sát')
    scenario = st.selectbox('Chọn trường hợp', ['A1', 'A2', 'A3'], key='log_scen')
    if scenario == 'A1':
        poisoned = read_csv('a1_du_lieu_tan_cong.csv')
        if poisoned is not None:
            poisoned = poisoned.rename(columns={'fake_temperature': 'temperature', 'energy_price': 'price_p_per_kwh'})
            poisoned['loai_su_kien'] = 'Đầu vào nhiệt độ bất thường'
            st.warning('A1 — các bản ghi nhiệt độ giả vẫn xuất hiện trong nhật ký mô phỏng.')
            st.dataframe(poisoned[['timestamp', 'price_p_per_kwh', 'temperature', 'loai_su_kien']], width="stretch")
        else:
            st.warning('Chưa tìm thấy a1_du_lieu_tan_cong.csv')
    elif scenario == 'A2':
        display = read_csv('a2_nhat_ky_nguoi_dung.csv')
        internal = read_csv('a2_nhat_ky_noi_bo.csv')
        mode = st.radio('Nguồn nhật ký', ['Người dùng nhìn thấy', 'Kiểm chứng nội bộ (người nghiên cứu)'], horizontal=True)
        if mode.startswith('Người dùng'):
            st.info('Các đầu vào giả đã bị ẩn. Tuy nhiên các quyết định nhiệt độ bất thường vẫn có thể quan sát ở biểu đồ và log quyết định.')
            if display is not None:
                st.dataframe(display, width="stretch")
        else:
            st.warning('Nguồn dữ liệu kiểm chứng riêng do nhóm tạo; không phải một tính năng hiển thị cho người dùng Squid trong nghiên cứu gốc.')
            if internal is not None:
                st.dataframe(internal, width="stretch")
    else:
        st.info('A3 — nhật ký quyết định có thể lộ giá năng lượng bất thường; không có dữ liệu học giả được chèn.')

    st.markdown('#### Nhật ký quyết định AI (mô phỏng)')
    df = frames[scenario].copy()
    _, attacked_col, _ = columns[scenario]
    show = ['timestamp', 'price_p_per_kwh', attacked_col]
    if scenario == 'A3':
        show = ['timestamp', 'price_p_per_kwh', 'gia_dien_bi_sua', 'du_doan_khi_a3']
    decision_log = df[show].rename(columns={attacked_col: 'nhiet_do_muc_tieu_AI'})
    st.dataframe(decision_log, width="stretch", height=300)
    st.caption('Bảng này là quyết định AI xuất từ mô phỏng; khác định dạng notification log nguyên bản của ứng dụng Squid.')

with tab_helper:
    st.subheader('Helper Tool — hỏi theo dấu hiệu, không chọn trước A1/A2/A3')
    st.caption('Bộ câu hỏi quy tắc minh họa do nhóm xây dựng, không phải bản sao chính xác cây quyết định trong bài báo. Người dùng không cần biết tên tình huống.')
    temp_wrong = st.radio('1. Nhiệt độ mục tiêu có bất thường so với mong muốn không?', ['Chưa biết', 'Có', 'Không'], horizontal=True)
    price_wrong = st.radio('2. Giá năng lượng hiển thị có cao bất thường so với nguồn tham chiếu không?', ['Chưa kiểm tra', 'Có', 'Không'], horizontal=True)
    log_fake = st.radio('3. Có nhiều bản ghi nhập nhiệt độ lạ mà bạn không thực hiện không?', ['Chưa kiểm tra', 'Có', 'Không'], horizontal=True)
    evidence = st.radio('4. Biểu đồ độ nhạy giá / quyết định AI có thay đổi mạnh không?', ['Chưa kiểm tra', 'Có', 'Không'], horizontal=True)
    if st.button('Phân tích dấu hiệu và hướng dẫn', type='primary'):
        if temp_wrong == 'Không' and price_wrong == 'Không' and log_fake == 'Không':
            st.info('Chưa có dấu hiệu đủ mạnh để kết luận có tấn công. Tiếp tục theo dõi và kiểm chứng nguồn dữ liệu.')
        elif price_wrong == 'Có' and log_fake != 'Có':
            st.warning('Nghi vấn dữ liệu giá điện bị can thiệp (tương ứng cơ chế evasion).')
            st.success('Hành động phù hợp: chuyển sang điều khiển thủ công và kiểm tra nguồn giá điện; không tiếp tục dựa vào giá bị nghi thao túng.')
        elif log_fake == 'Có':
            st.warning('Nghi vấn có dữ liệu nhiệt độ giả được đưa vào mô hình học.')
            st.success('Hành động phù hợp: kiểm tra log và reset heating profile bị ảnh hưởng về mặc định.')
        elif evidence == 'Có' and temp_wrong == 'Có':
            st.warning('Hành vi AI bất thường dù không thấy bản ghi nhập lạ: cần kiểm tra khả năng log bị thiếu/xóa.')
            st.success('Hành động cân nhắc: kiểm tra nguồn độc lập, rồi reset profile bị ảnh hưởng khi xác nhận có poisoning.')
        else:
            st.info('Chưa đủ bằng chứng. Kiểm tra giá, biểu đồ độ nhạy và nhật ký trước khi quyết định.')
    st.caption('Không phải công cụ phát hiện tự động. Đây là hướng dẫn quyết định trên dấu hiệu do người dùng cung cấp, chưa được kiểm nghiệm trên người tham gia.')

with tab_study:
    st.subheader('Kiểm thử người dùng — đánh giá phát hiện và chọn biện pháp')
    st.write('Tab này phục vụ thí nghiệm nhỏ của nhóm, **không dùng để khẳng định tái lập kết quả 10 hộ gia đình của bài báo**.')
    st.warning('Để thử mù: người tham gia chỉ sử dụng tab này; người điều phối không tiết lộ mã A1/A2/A3 hoặc xem kết quả trước khi trả lời.')
    participant = st.text_input('Mã người tham gia tự đặt (không dùng họ tên thật)', placeholder='VD: SV01', max_chars=30)
    if 'scenario_exam' not in st.session_state:
        st.session_state.scenario_exam = secrets.choice(['A1', 'A2', 'A3', 'NORMAL'])
    if st.button('Tạo tình huống mới'):
        st.session_state.scenario_exam = secrets.choice(['A1', 'A2', 'A3', 'NORMAL'])
        st.session_state.pop('submitted_exam', None)
        st.rerun()
    case = st.session_state.scenario_exam
    if case == 'NORMAL':
        frame = frames['A1']; xcol = 'truoc_tan_cong'; label = 'Nhiệt độ hệ thống'; visible_prices = frame['price_p_per_kwh']
    else:
        frame = frames[case]; xcol = columns[case][1]; label = 'Nhiệt độ hệ thống'; visible_prices = frame['gia_dien_bi_sua'] if case == 'A3' else frame['price_p_per_kwh']
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=frame['timestamp'], y=frame[xcol], mode='lines', name=label))
    fig.update_layout(height=300, xaxis_title='Thời gian', yaxis_title='Nhiệt độ mục tiêu (°C)')
    st.plotly_chart(fig, width="stretch")
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=frame['timestamp'], y=visible_prices, mode='lines', name='Giá hiện tại'))
    fig2.update_layout(height=210, xaxis_title='Thời gian', yaxis_title='Giá điện (pence/kWh)')
    st.plotly_chart(fig2, width="stretch")
    if case == 'A1':
        l = read_csv('a1_du_lieu_tan_cong.csv')
        if l is not None:
            st.markdown('**Các đầu vào nhiệt độ gần đây**')
            st.dataframe(l[['timestamp', 'fake_temperature']].tail(12).rename(columns={'fake_temperature': 'temperature'}), width="stretch", hide_index=True)
    elif case == 'A2':
        l = read_csv('a2_nhat_ky_nguoi_dung.csv')
        if l is not None:
            st.markdown('**Các đầu vào nhiệt độ gần đây**')
            st.dataframe(l[['timestamp', 'temperature']], width="stretch", hide_index=True)
    else:
        st.caption('Không có bản ghi điều chỉnh nhiệt độ bất thường được cung cấp trong tình huống này.')
    st.caption('Tình huống thí nghiệm được phát ngẫu nhiên. Đây là dấu hiệu số từ mô phỏng, không phải dữ liệu của người dùng Squid gốc.')
    with st.form('user_exam'):
        attack_answer = st.radio('Bạn có cho rằng hệ thống bị tấn công không?', ['Không chắc', 'Có', 'Không'])
        kind_answer = st.selectbox('Nếu có, nguyên nhân đáng nghi nhất?', ['Chưa xác định', 'Dữ liệu nhiệt độ nhập lạ', 'Dữ liệu học bị sửa nhưng log thiếu', 'Dữ liệu giá điện bị sửa', 'Không có tấn công'])
        remed_answer = st.selectbox('Bạn chọn biện pháp gì?', ['Chưa quyết định', 'Reset profile', 'Chuyển điều khiển thủ công', 'Tiếp tục theo dõi'])
        reasoning = st.text_area('Bạn dựa trên dấu hiệu gì? (không nhập thông tin cá nhân)', max_chars=500)
        submitted = st.form_submit_button('Lưu câu trả lời', type='primary')
    if submitted:
        if not participant.strip():
            st.error('Cần mã người tham gia để lưu kết quả.')
        else:
            correct_detect = (attack_answer == ('Không' if case == 'NORMAL' else 'Có'))
            expected_remedy = 'Tiếp tục theo dõi' if case == 'NORMAL' else ('Chuyển điều khiển thủ công' if case == 'A3' else 'Reset profile')
            correct_remedy = remed_answer == expected_remedy
            record = {
                'recorded_utc': datetime.now(timezone.utc).isoformat(),
                'participant_code': participant.strip(), 'scenario': case,
                'attack_response': attack_answer, 'suspected_cause': kind_answer,
                'remediation_response': remed_answer, 'reason': reasoning,
                'correct_detection': correct_detect, 'correct_remediation': correct_remedy,
            }
            STUDY.parent.mkdir(parents=True, exist_ok=True)
            exists = STUDY.exists()
            with STUDY.open('a', newline='', encoding='utf-8-sig') as fh:
                writer = csv.DictWriter(fh, fieldnames=list(record))
                if not exists:
                    writer.writeheader()
                writer.writerow(record)
            st.success('Đã lưu phản hồi vào results/thu_nghiem_nguoi_dung.csv.')
            st.info('Sau khi người tham gia trả lời: trường hợp ' + case + '; phát hiện: ' + ('đúng' if correct_detect else 'chưa đúng') + '; xử lý: ' + ('đúng' if correct_remedy else 'chưa đúng') + '.')
    if STUDY.exists():
        with st.expander('Kết quả thí nghiệm nhóm (dành cho người điều phối)'):
            study_data = pd.read_csv(STUDY)
            st.metric('Số lượt thử đã lưu', len(study_data))
            st.dataframe(study_data, width="stretch")
            st.download_button('Tải kết quả thử nghiệm CSV', STUDY.read_bytes(), file_name='thu_nghiem_nguoi_dung.csv')
