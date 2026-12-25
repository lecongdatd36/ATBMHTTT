"""Interactive evidence inspection and causal recovery benchmark."""
from pathlib import Path
import json
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src.helper_tool_cai_tien import Checkpoint, Config, READING_COLUMNS, assess

OUT = ROOT / "results" / "helper_cai_tien"
st.set_page_config(page_title="Helper cải tiến", page_icon="🛡️", layout="wide")
import sys as _sys
if str(ROOT) not in _sys.path:
    _sys.path.insert(0, str(ROOT))
from src.ui_common import setup_mode, guard_study, writable_results
guard_study()
setup_mode()

st.title("Helper cải tiến: bằng chứng → chẩn đoán → kiểm chứng")
st.caption("Nguyên mẫu nghiên cứu của nhóm. Nhiệt độ, hành vi và tấn công là mô phỏng; giá dùng dữ liệu Octopus 2019.")
if not (OUT / "cau_hinh.json").exists():
    st.info("Chạy đánh giá để tạo dữ liệu minh họa và kết quả.")
    st.code(".venv/Scripts/python.exe -m src.danh_gia_helper_cai_tien --seeds 100")
    st.stop()

manifest = json.loads((OUT / "cau_hinh.json").read_text(encoding="utf-8"))
config = Config(**manifest["config"])
summary = pd.read_csv(OUT / "tong_hop.csv")
LEGACY_OUT=OUT
V2_OUT=ROOT/'results/helper_v2_final'
v2_ready=(V2_OUT/'protocol.json').exists() and (V2_OUT/'demo/trace_A2.csv').exists()
use_v2=False
if v2_ready:
    engine=st.radio('Bộ phát hiện',['Helper V2','Baseline'],horizontal=True)
    use_v2=engine=='Helper V2'
    if use_v2:
        from src.helper_tool_v2 import ConfigV2,assess
        config=ConfigV2(**json.loads((V2_OUT/'selected_config.json').read_text(encoding='utf-8'))['config'])
        OUT=V2_OUT/'demo'
        st.caption(f'V2 phát hiện chuỗi nhập bất thường và so độ lệch trung bình {config.mean_window_points} mốc với ngưỡng {config.temperature_delta_c:.2f}°C, chọn từ validation. Demo dùng ngày đầu tiên của test.')
st.info("Checkpoint và giá đối chiếu được giả định nằm ở nguồn đáng tin cậy riêng. Demo chưa có cơ chế xác thực nguồn hoặc kết nối thiết bị thật.")
tab_demo, tab_results, tab_explain = st.tabs(["Kiểm tra từng bằng chứng", "Kết quả và điểm yếu", "Nhóm đã cải thiện gì?"])

with tab_demo:
    labels = {"A0": "Bình thường", "A1": "Đầu độc có log", "A2": "Đầu độc che log", "A3": "Can thiệp giá",
              "N_PRICE": "Giá tăng hợp lệ", "N_CHANGE": "Đổi sở thích hợp lệ",
              "S_NO_REFERENCE": "Can thiệp giá, thiếu nguồn đối chiếu",
              "S_NO_CHECKPOINT": "Đầu độc, checkpoint không được duyệt", "S_SUBTLE": "Đầu độc mức nhẹ"}
    kind = st.selectbox("Kịch bản minh họa (chế độ trình diễn có biết nhãn)", list(labels),
                        index=2, format_func=lambda k: labels[k])
    required = [OUT / f"{prefix}_{kind}.{extension}" for prefix, extension in
                (("trace", "csv"), ("visible_log", "csv"), ("checkpoint", "json"))]
    if any(not p.exists() for p in required):
        st.warning("Thiếu dữ liệu minh họa. Chạy lại lệnh đánh giá ở trên.")
        st.stop()
    trace = pd.read_csv(required[0])
    trace["timestamp"] = pd.to_datetime(trace["timestamp"], utc=True)
    log = pd.read_csv(required[1])
    log["timestamp"] = pd.to_datetime(log["timestamp"], utc=True)
    checkpoints = {k: Checkpoint(**v) for k, v in json.loads(required[2].read_text(encoding="utf-8")).items()}
    flags = trace.index[trace["status"] == "attack"].tolist()
    point = st.slider("Thời điểm quan sát: chỉ dùng dữ liệu đã xuất hiện", 1, len(trace),
                      int(flags[0]+1) if flags else len(trace), key=f"time_{kind}")
    readings = trace[READING_COLUMNS].iloc[:point].copy()
    # assess receives neither attack labels nor the clean trajectory.
    result = assess(readings, checkpoints, log, config)
    current = readings.iloc[-1]
    st.write(f"Mốc {point}: {current['timestamp']} · {result.profile}")
    if result.status == "attack":
        st.warning(f"Nghi vấn {result.diagnosis} · hướng xử lý: " +
                   {"restore_profile": "khôi phục riêng profile và cách ly dữ liệu học mới",
                    "trusted_price": "cách ly giá đang nhận, kiểm tra và dùng nguồn đã xác minh",
                    "manual_review": "kiểm tra bổ sung"}[result.action])
    elif result.status == "uncertain":
        st.warning("Chưa đủ bằng chứng để kết luận; cần kiểm tra bổ sung.")
    else:
        st.success("Chưa phát hiện dấu hiệu vượt ngưỡng.")
    for reason in result.reasons:
        st.write("• " + reason)
    e = result.evidence
    c1, c2, c3 = st.columns(3)
    c1.metric("Lệch dự đoán so checkpoint", "Chưa có" if e["temperature_residual_c"] is None else f"{e['temperature_residual_c']:.2f} °C")
    c2.metric("Lệch giá so nguồn đối chiếu", "Chưa có" if e["price_delta"] is None else f"{e['price_delta']:.2f} p/kWh")
    c3.metric("Lượt nhập thấp trong 90 phút", e["visible_low_inputs"])
    left, right = st.columns(2)
    with left:
        st.line_chart(readings.set_index("timestamp")[["temperature"]], height=270)
    with right:
        st.line_chart(readings.set_index("timestamp")[["price", "reference_price"]], height=270)
    st.caption("Đường nhiệt độ là mục tiêu AI dự đoán, chưa phải nhiệt độ phòng đo thật. Giá cao nhưng hai nguồn khớp nhau sẽ không tự bị coi là A3.")
    with st.expander("Nhật ký người dùng có thể xem ở thời điểm này"):
        visible = log[log["timestamp"] <= current["timestamp"]]
        st.dataframe(visible, hide_index=True, width="stretch")
    with st.expander("Kiểm chứng sau xử lý trong lượt chạy đã lưu"):
        st.write("Đây là kết quả chấm kỹ thuật toàn lượt; mô phỏng bắt đầu xử lý tại mốc công cụ phát hiện. Không thay đổi thiết bị hay profile đang lưu.")
        fig = go.Figure()
        for col, label in (("clean_for_scoring_only", "Đường sạch (chỉ để chấm)"),
                           ("attacked_output", "Chưa xử lý"), ("recovered_output", "Sau xử lý theo thời gian")):
            fig.add_trace(go.Scatter(x=trace["timestamp"], y=trace[col], name=label))
        fig.update_layout(height=360, yaxis_title="Nhiệt độ mục tiêu (°C)", xaxis_title="UTC")
        st.plotly_chart(fig, width="stretch")
        trials = pd.read_csv(OUT / "tung_luot.csv")
        row = trials[(trials["seed"] == (1311 if use_v2 else 1000)) & (trials["case"] == kind) & (trials["mode"] == "full")].iloc[0]
        x, y = st.columns(2)
        x.metric("MAE trước xử lý", f"{row['mae_before_c']:.3f} °C")
        y.metric("MAE sau xử lý", f"{row['mae_after_c']:.3f} °C")
        st.caption("MAE tính cả thiệt hại trước khi phát hiện. Chọn đúng biện pháp và khôi phục đạt ngưỡng là hai chỉ số riêng.")

with tab_results:
    if v2_ready:
        st.subheader('Helper V2: so sánh trên cùng tập test')
        comparison=pd.read_csv(V2_OUT/'so_sanh_baseline_v2.csv')
        st.dataframe(comparison[comparison.split.eq('test')&comparison.case.isin(['A1','A2','A3'])][['case','trials','detected_pct_baseline','detected_pct_v2','recovered_pct_v2']],hide_index=True)
        st.image(str(V2_OUT/'so_sanh_test.png'))
        st.dataframe(pd.read_csv(V2_OUT/'bao_dong_gia.csv'),hide_index=True)
        st.caption('Cùng mô hình train, giá, seed và mức tấn công. V2 dùng log thao tác đã xuất hiện để giải thích thay đổi sở thích. Kết quả là mô phỏng.')
        st.subheader('Benchmark trước: 100 ngày')
    st.write(f"{len(manifest['held_out_days'])} ngày kiểm thử khác nhau từ tháng 2–12/2019; tạo sở thích từ giá tháng 1. Ngưỡng cố định trước đánh giá.")
    st.image(str(LEGACY_OUT / "ket_qua_ky_thuat.png"))
    primary = summary[(summary["mode"] == "full") & summary["case"].isin(["A1", "A2", "A3"])]
    st.dataframe(primary[["case", "trials", "detected_pct", "diagnosed_pct", "correct_action_pct", "recovered_pct", "latency_minutes"]],
                 hide_index=True, width="stretch")
    st.subheader("Báo động nhầm và trường hợp khó")
    st.dataframe(summary[(summary["mode"] == "full") & ~summary["case"].isin(["A1", "A2", "A3"])][
        ["case", "trials", "detected_pct", "false_alarm_pct", "uncertain_pct", "mae_before_c", "mae_after_c"]],
        hide_index=True, width="stretch")
    st.caption("N_CHANGE là thay đổi sở thích hợp lệ chưa được duyệt vào checkpoint; báo động ở đây là nhầm. MAE tăng sau xử lý thể hiện tác hại của khôi phục nhầm.")
    st.subheader("Bỏ từng thành phần để kiểm tra đóng góp")
    st.dataframe(summary[summary["case"].isin(["A1", "A2", "A3"])][
        ["case", "mode", "detected_pct", "diagnosed_pct", "recovered_pct"]], hide_index=True, width="stretch")
    st.warning("Các tỷ lệ ở đây là kiểm thử phần mềm trên dữ liệu mô phỏng. Hình 6 của bài gốc đo người thật: chưa thể kết luận vượt bài báo.")
    st.download_button("Tải bảng tổng hợp CSV", (LEGACY_OUT / "tong_hop.csv").read_bytes(), "tong_hop_helper_cai_tien.csv", "text/csv")

with tab_explain:
    st.markdown("""
**1. Chủ động kiểm tra A3.** So giá hệ thống nhận với giá lưu từ nguồn đối chiếu, thay vì đợi người dùng nhận ra biểu đồ giá lạ. Dùng chênh lệch tuyệt đối nên xử lý được cả giá âm và giá 0.

**2. Nhận ra mô hình lệch dù log bị che.** So dự đoán hiện tại với dự đoán của checkpoint từng profile tại cùng mức giá. Cần ít nhất hai mốc liên tiếp. Có chuỗi nhập thấp thì nghi A1; thiếu chuỗi đó thì nghi A2. Thay đổi sở thích hợp lệ cũng có thể gây lệch: đây là điểm yếu được đo riêng.

**3. Giữ sở thích đã học khi khôi phục.** Dùng checkpoint của đúng profile thay vì xóa hết dữ liệu học về prior mặc định. Cách ly các đầu vào học mới trong lượt mô phỏng để đầu độc tiếp không ghi đè bản khôi phục.

**4. Chấm tác dụng thực tế.** Tính lại dự đoán sau xử lý và đo MAE so với đường sạch chỉ dành cho bộ chấm. Không cấp đường sạch hoặc nhãn tấn công cho hàm chẩn đoán. Không sửa ngược các mốc trước lúc phát hiện.

**5. Công khai điểm yếu.** Có ngày bình thường, giá tăng thật, đổi sở thích hợp lệ, thiếu nguồn giá, checkpoint không hợp lệ và đầu độc mức nhẹ. Có kiểm tra bỏ từng thành phần, khoảng Wilson 95%, cấu hình và seed để chạy lại.

**Muốn so sánh với người thật:** cần thử hai giao diện trên các nhóm được phân ngẫu nhiên, có tình huống không tấn công, ghi riêng phát hiện, chẩn đoán, hành động thực chọn và thời gian. Khuyến nghị của phần mềm không được tự tính là người tham gia đã làm đúng.
""")
