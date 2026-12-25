"""Recorded scenario survey, independent Fig5 replay, and Figure 7."""
from pathlib import Path
import json
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

OUT = ROOT / "results/khao_sat/phan_tich_helper"
st.set_page_config(page_title="Kết quả khảo sát và Helper Tool", page_icon="📊", layout="wide")
import sys as _sys
if str(ROOT) not in _sys.path:
    _sys.path.insert(0, str(ROOT))
from src.ui_common import setup_mode, guard_study, writable_results
guard_study()
setup_mode()

st.title("Kết quả khảo sát và Helper Tool Fig5")
st.caption("Khảo sát tình huống của nhóm, S01–S08. Không phải thử nghiệm tương tác trực tiếp với Squid hay thực nghiệm hiện trường của bài báo gốc.")

required = ["kiem_tra_du_lieu.json", "tong_hop_hinh7.csv", "tong_hop_theo_tinh_huong.csv",
            "helper_ket_qua_tinh_huong.csv", "chi_so_danh_gia.csv", "phan_hoi_cham_diem.csv",
            "doi_chieu_nguon.csv", "hinh7_khao_sat_nhom.png", "so_sanh_user_helper.csv",
            "dau_hieu_can_bo_sung.csv", "BAO_CAO_KHAO_SAT_HELPER.md"]
if any(not (OUT/name).exists() for name in required):
    st.error("Chưa có đủ kết quả phân tích khảo sát.")
    st.code(".venv/Scripts/python.exe -m src.phan_tich_khao_sat", language="powershell")
    st.stop()


@st.cache_data
def load_outputs(signature):
    meta = json.loads((OUT/"kiem_tra_du_lieu.json").read_text(encoding="utf-8"))
    frames = {name: pd.read_csv(OUT/name, keep_default_na=False) for name in required if name.endswith(".csv")}
    return meta, frames


signature = tuple((name, (OUT/name).stat().st_mtime_ns) for name in required)
meta, frames = load_outputs(signature)
summary = frames["tong_hop_hinh7.csv"]
helper = frames["helper_ket_qua_tinh_huong.csv"]
metrics = frames["chi_so_danh_gia.csv"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Người khảo sát", meta["participants"])
c2.metric("Phản hồi đã ghi nhận", meta["recorded_responses"])
c3.metric("Helper có kết luận", f"{meta['helper_evaluated_scenarios']}/8 tình huống")
c4.metric("Helper chưa đánh giá được", f"{meta['helper_not_evaluable_scenarios']}/8 tình huống")
st.info("C1 = nhận diện, C2 = chẩn đoán của người khảo sát, C3 = hành động được chọn. C2 không phải đầu ra Helper. Chưa có dữ liệu sau hỗ trợ để đo mức cải thiện.")

tab_figure, tab_cases, tab_helper, tab_audit = st.tabs(["Hình 7 và tổng hợp", "Từng tình huống", "Kết quả Helper", "Chấm điểm và nguồn"])
with tab_figure:
    st.image(str(OUT/"hinh7_khao_sat_nhom.png"), width="stretch")
    st.caption("Ba phần là phản hồi C1/C2/C3 của người tham gia; mẫu số từng nhóm nằm trong bảng tổng hợp. NONE được trình bày riêng bên dưới. C3 là lựa chọn xử lý, chưa phải hành động đã thực hiện. Nhờ chuyên môn hỗ trợ được giữ thành nhóm riêng.")
    cols = ["attack_type", "n", "recognition_correct_n", "recognition_valid_n", "recognition_correct_pct",
            "diagnosis_correct_n", "diagnosis_valid_n", "diagnosis_correct_pct", "action_correct_n", "action_valid_n", "action_correct_pct"]
    st.dataframe(summary[cols], hide_index=True, width="stretch")
    st.caption("Accuracy = số đúng / số phản hồi hợp lệ, gồm cả câu không chắc chắn/không kết luận trong mẫu số. Hành động đúng là chọn đúng đáp án, chưa đo khắc phục thiết bị thực tế.")
    a, b = st.columns(2)
    a.download_button("Tải Hình 7 PNG 300 DPI", (OUT/"hinh7_khao_sat_nhom.png").read_bytes(), "hinh7_khao_sat_nhom.png", "image/png")
    b.download_button("Tải CSV tổng hợp Hình 7", (OUT/"tong_hop_hinh7.csv").read_bytes(), "tong_hop_hinh7_khao_sat.csv", "text/csv")

with tab_cases:
    cases = frames["tong_hop_theo_tinh_huong.csv"]
    st.dataframe(cases[["scenario", "true_label", "correct_action", "n", "recognition_correct_n", "diagnosis_correct_n", "action_correct_n", "helper_run_status"]], hide_index=True, width="stretch")
    scenario = st.selectbox("Xem tình huống", cases.scenario.tolist())
    row = cases[cases.scenario == scenario].iloc[0]
    st.write(f"Đáp án chuẩn {scenario}: {row['true_label']}, hành động {row['correct_action']}.")
    a, b, c = st.columns(3)
    for col, key, label in ((a, "recognition", "C1 đúng / hợp lệ"), (b, "diagnosis", "C2 đúng / hợp lệ"), (c, "action", "C3 đúng / hợp lệ")):
        col.metric(label, f"{row[key+'_correct_n']}/{row[key+'_valid_n']}")
    public = frames["phan_hoi_cham_diem.csv"]
    st.dataframe(public[public.scenario == scenario][["participant_id", "C1", "C2", "C3", "recognition_correct", "diagnosis_correct", "action_correct"]], hide_index=True, width="stretch")
    if row["helper_run_status"] == "NOT_EVALUABLE":
        st.warning(f"Helper: NOT_EVALUABLE. Thiếu câu trả lời cho {row['missing_next_question']}: {row['missing_next_question_text']}")
    else:
        st.write("Helper:", row["helper_status"], row["helper_diagnosis"])
        st.write(row["helper_action_text"])

with tab_helper:
    if meta["helper_evaluated_scenarios"] == 0:
        st.warning("0/8 tình huống đủ đầu vào để Helper kết luận. Cả 8 là NOT_EVALUABLE. Accuracy và đồng thuận không có mẫu số hợp lệ, nên hiển thị N/A; không tính là 0%.")
    st.write("Helper dùng đúng src/helper_tool_fig5.py. Chỉ các câu trả lời dấu hiệu tình huống có nguồn mới được đưa vào cây; không suy từ C1/C2/C3 hoặc nhãn đáp án.")
    st.dataframe(helper[["scenario", "helper_run_status", "helper_status", "helper_diagnosis", "helper_action_code", "missing_next_question", "missing_next_question_text", "missing_data", "missing_questions_any_branch"]], hide_index=True, width="stretch")
    compare = metrics[(metrics.group == "ALL") & (metrics.population != "SURVEY_USER")].copy()
    compare["pct"] = compare["pct"].map(lambda v: "N/A (mẫu số 0)" if v == "" else f"{float(v):.2f}%")
    st.dataframe(compare, hide_index=True, width="stretch")
    st.caption("Accuracy Helper có đơn vị tình huống; đồng thuận có đơn vị phản hồi có thể ghép. Một kết luận cho một tình huống không phải 19 lần chạy Helper độc lập. Terminal false_positive được mã hóa NONE để đối chiếu, vẫn mang nghĩa chưa đủ dấu hiệu kết luận tấn công.")
    if (OUT/"so_sanh_user_helper.png").exists() and meta["helper_diagnosis_eligible_scenarios"]:
        st.image(str(OUT/"so_sanh_user_helper.png"), width="stretch")
    st.download_button("Tải mẫu dấu hiệu còn thiếu (chưa có câu trả lời)", (OUT/"dau_hieu_can_bo_sung.csv").read_bytes(), "dau_hieu_can_bo_sung.csv", "text/csv")
    st.download_button("Tải bảng User–Helper", (OUT/"so_sanh_user_helper.csv").read_bytes(), "so_sanh_user_helper.csv", "text/csv")

with tab_audit:
    st.write("Đáp án chuẩn: S01 A2/reset; S02 NONE/monitor; S03 A3/manual; S04 A1/reset; S05 A3/manual; S06 A2/reset; S07 NONE/monitor; S08 A1/reset.")
    st.write("Mỗi câu được chấm độc lập. Không chắc chắn/chưa kết luận là phản hồi hợp lệ nhưng không đúng; C3 nhờ hỗ trợ là nhóm riêng và không đạt hành động chuẩn. Câu trống (nếu có) giữ MISSING và bị loại khỏi mẫu số accuracy.")
    st.write("Nguồn được giữ nguyên:", "PASS" if meta["source_data_unchanged"] else "FAIL")
    st.write("Đối chiếu bảng điểm/tổng hợp cũ:", "PASS" if meta["audit_all_pass"] else "Có sai lệch cần xem")
    st.dataframe(frames["doi_chieu_nguon.csv"], hide_index=True, width="stretch")
    st.caption("Các phản hồi lặp trong cùng người không độc lập; đây là thống kê mô tả theo người tham gia. Chỉ xuất mã ẩn danh, không xuất họ tên, email hoặc mã nguồn.")
    st.download_button("Tải phản hồi đã chấm với mã ẩn danh", (OUT/"phan_hoi_cham_diem.csv").read_bytes(), "phan_hoi_cham_diem_an_danh.csv", "text/csv")
    st.download_button("Tải báo cáo phương pháp và giới hạn", (OUT/"BAO_CAO_KHAO_SAT_HELPER.md").read_bytes(), "BAO_CAO_KHAO_SAT_HELPER.md", "text/markdown")
