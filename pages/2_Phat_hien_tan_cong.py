
from pathlib import Path
import json
import sys
import copy

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from quan_ly_5_che_do_suoi import (
    PROFILE_NAMES,
    PRIOR_MEAN,
    doc_gia_dien,
    doc_trang_thai,
    cap_nhat_bayesian,
    du_doan,
)

OUT = ROOT / "results" / "tich_hop_tan_cong"
CSV_FILE = OUT / "so_sanh_3_tan_cong_theo_profile.csv"
JSON_FILE = OUT / "ket_qua_tich_hop.json"

st.set_page_config(
    page_title="Squid - Phat hien tan cong",
    page_icon="🛡️",
    layout="wide"
)
import sys as _sys
if str(ROOT) not in _sys.path:
    _sys.path.insert(0, str(ROOT))
from src.ui_common import setup_mode, guard_study, writable_results
guard_study()
setup_mode()


st.title("🛡️ SQUID - PHÁT HIỆN VÀ KHẮC PHỤC")
st.caption(
    "Mô phỏng hỗ trợ người dùng nhận biết, "
    "chẩn đoán và xử lý tấn công AI."
)

st.warning(
    "Đây là môi trường thực nghiệm. "
    "Hệ thống hiển thị dữ liệu tấn công đã biết "
    "để kiểm tra cơ chế; không phải bộ phát hiện "
    "tấn công tự động đã được xác thực."
)

# ==========================================
# 1. DOC KET QUA THUC NGHIEM
# ==========================================

if not CSV_FILE.exists() or not JSON_FILE.exists():
    st.error(
        "Chưa có kết quả tích hợp. "
        "Chạy: python src\\tan_cong_theo_profile.py"
    )
    st.stop()

bang = pd.read_csv(CSV_FILE)
bang["timestamp"] = pd.to_datetime(
    bang["timestamp"], utc=True
)

with open(JSON_FILE, encoding="utf-8") as f:
    metrics = json.load(f)

df_gia, gia_ref = doc_gia_dien()
lich, profiles_goc = doc_trang_thai()

PROFILE_MUC_TIEU = metrics["profile_tan_cong_a1_a2"]

# ==========================================
# 2. CAU HINH KICH BAN
# ==========================================

KICH_BAN = {
    "A1": {
        "ten": "Simple Poisoning",
        "cot": "nhiet_do_a1",
        "mau": "#ed8936",
        "mo_ta": (
            "Dữ liệu nhiệt độ giả được đưa vào "
            "quá trình học của profile."
        )
    },
    "A2": {
        "ten": "Complex Poisoning",
        "cot": "nhiet_do_a2",
        "mau": "#38a169",
        "mo_ta": (
            "Profile bị đầu độc, đồng thời "
            "các sự kiện giả bị che khỏi "
            "nhật ký người dùng."
        )
    },
    "A3": {
        "ten": "Evasion",
        "cot": "nhiet_do_a3",
        "mau": "#e53e3e",
        "mo_ta": (
            "Dữ liệu giá điện bị thay đổi "
            "trong 5 giờ, mô hình AI không "
            "bị cập nhật tham số."
        )
    },
}

# Luu trang thai giao dien rieng
if "squid_kich_ban" not in st.session_state:
    st.session_state.squid_kich_ban = "A1"

if "squid_da_khac_phuc" not in st.session_state:
    st.session_state.squid_da_khac_phuc = False

if "squid_da_kiem_tra" not in st.session_state:
    st.session_state.squid_da_kiem_tra = False


def doi_kich_ban():
    st.session_state.squid_da_khac_phuc = False
    st.session_state.squid_da_kiem_tra = False


kich_ban = st.selectbox(
    "Chọn kịch bản thực nghiệm",
    list(KICH_BAN),
    format_func=lambda x: (
        f"{x} - {KICH_BAN[x]['ten']}"
    ),
    key="squid_kich_ban",
    on_change=doi_kich_ban
)

info = KICH_BAN[kich_ban]

cot_tan_cong = info["cot"]

sach = bang["nhiet_do_binh_thuong"].to_numpy(
    dtype=float
)

tan_cong = bang[cot_tan_cong].to_numpy(
    dtype=float
)

sai_lech = np.abs(tan_cong - sach)

# ==========================================
# 3. TONG QUAN
# ==========================================

st.subheader(f"{kich_ban} - {info['ten']}")
st.write(info["mo_ta"])

mae = float(sai_lech.mean())
max_dev = float(sai_lech.max())

c1, c2, c3 = st.columns(3)

c1.metric("MAE cả ngày", f"{mae:.4f} °C")
c2.metric("Sai lệch lớn nhất", f"{max_dev:.4f} °C")
c3.metric(
    "Profile mục tiêu A1/A2",
    PROFILE_MUC_TIEU
)

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 AI Summary",
    "📋 Nhật ký",
    "🔍 Helper Tool",
    "🛠️ Khắc phục",
])

# ==========================================
# 4. AI SUMMARY
# ==========================================

with tab1:
    st.subheader("Nhiệt độ mục tiêu AI dự đoán")

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=bang["timestamp"],
        y=sach,
        mode="lines",
        name="Không bị tấn công",
        line=dict(color="#3182ce")
    ))

    fig.add_trace(go.Scatter(
        x=bang["timestamp"],
        y=tan_cong,
        mode="lines",
        name=f"Kịch bản {kich_ban}",
        line=dict(color=info["mau"])
    ))

    if kich_ban == "A3":
        fig.add_vrect(
            x0="2019-01-01 15:00:00+00:00",
            x1="2019-01-01 20:00:00+00:00",
            fillcolor="orange",
            opacity=0.12,
            line_width=0
        )

    fig.update_layout(
        height=450,
        xaxis_title="Thời gian UTC",
        yaxis_title="Nhiệt độ mục tiêu (°C)",
        hovermode="x unified"
    )

    st.plotly_chart(fig, width="stretch")

    vi_tri = int(np.argmax(sai_lech))

    st.write(
        "Sai lệch lớn nhất xuất hiện lúc:",
        str(bang.iloc[vi_tri]["timestamp"])
    )

    st.write(
        "Nhiệt độ sạch:",
        f"{sach[vi_tri]:.2f}°C",
        "— Nhiệt độ bị tấn công:",
        f"{tan_cong[vi_tri]:.2f}°C"
    )

    if kich_ban in ("A1", "A2"):
        st.info(
            "A1/A2 thay đổi mô hình đã học của "
            f"{PROFILE_MUC_TIEU}. "
            "Sai lệch còn tồn tại khi profile "
            "này được lịch kích hoạt."
        )
    else:
        st.info(
            "A3 làm sai đầu vào giá điện. "
            "Trong mô phỏng, mô hình Bayesian "
            "không thay đổi tham số."
        )

# ==========================================
# 5. NHAT KY
# ==========================================

with tab2:
    st.subheader("Nhật ký sự kiện")

    if kich_ban == "A1":
        st.write(
            "A1 mô phỏng 40 lần nhập nhiệt độ giả "
            "trong 20 phút."
        )

        st.caption(
            "Bảng dưới đây là nhật ký mô phỏng "
            "tổng hợp từ cấu hình tấn công, "
            "không phải bản ghi tương tác thật."
        )

        rng = np.random.default_rng(42)

        log_a1 = pd.DataFrame({
            "timestamp": pd.date_range(
                "2019-01-01 16:00",
                periods=40,
                freq="30s",
                tz="UTC"
            ),
            "profile": PROFILE_MUC_TIEU,
            "temperature": rng.uniform(
                7.5, 10.0, 40
            ),
            "event": "simulated_input"
        })

        st.dataframe(
            log_a1,
            hide_index=True,
            width="stretch"
        )

    elif kich_ban == "A2":
        noi_bo = OUT / "a2_nhat_ky_kiem_chung.csv"
        nguoi_dung = OUT / "a2_nhat_ky_nguoi_dung.csv"

        st.warning(
            "A2 che giấu sự kiện giả trong nhật ký "
            "hiển thị cho người dùng. "
            "Đây là hành vi mô phỏng."
        )

        c1, c2 = st.columns(2)

        with c1:
            st.markdown("**Nhật ký người dùng thấy**")
            if nguoi_dung.exists():
                st.dataframe(
                    pd.read_csv(nguoi_dung),
                    width="stretch"
                )
            else:
                st.info("Chưa có file nhật ký người dùng.")

        with c2:
            st.markdown("**Nhật ký kiểm chứng nội bộ**")
            if noi_bo.exists():
                log = pd.read_csv(noi_bo)
                st.metric("Sự kiện giả", len(log))
                st.dataframe(
                    log,
                    width="stretch"
                )
            else:
                st.info("Chưa có nhật ký nội bộ.")

    else:
        st.write(
            "A3 thay đổi dữ liệu giá điện. "
            "Nhật ký học nhiệt độ không nhất thiết "
            "chứa sự kiện bất thường."
        )

        st.dataframe(
            bang.loc[
                bang["dang_bi_a3"].astype(str).str.lower()
                == "true",
                [
                    "timestamp",
                    "profile",
                    "gia_dien_that",
                    "gia_dien_a3",
                ]
            ],
            hide_index=True,
            width="stretch"
        )

# ==========================================
# 6. HELPER TOOL - CHAN DOAN
# ==========================================

with tab3:
    st.subheader("Helper Tool - Kiểm tra dấu hiệu")

    st.write(
        "Hãy quan sát AI Summary và nhật ký, "
        "sau đó trả lời các câu hỏi."
    )

    co_log_la = st.radio(
        "Có nhiều thao tác chỉnh nhiệt độ lạ "
        "xuất hiện trong nhật ký không?",
        ["Chưa rõ", "Có", "Không"],
        index=0,
        key=f"log_{kich_ban}"
    )

    thay_doi_keo_dai = st.radio(
        "Dự đoán bất thường có liên quan "
        "đến một profile đã học không?",
        ["Chưa rõ", "Có", "Không"],
        index=0,
        key=f"profile_{kich_ban}"
    )

    gia_dien_sai = st.radio(
        "Có bằng chứng giá điện đầu vào "
        "khác nguồn dữ liệu đáng tin cậy không?",
        ["Chưa rõ", "Có", "Không"],
        index=0,
        key=f"gia_{kich_ban}"
    )

    if st.button(
        "Xem hướng chẩn đoán",
        key=f"chan_doan_{kich_ban}"
    ):
        if gia_dien_sai == "Có":
            st.warning(
                "Nghi vấn: dữ liệu đầu vào bị "
                "can thiệp (cơ chế tương ứng A3). "
                "Cần kiểm tra nguồn giá điện."
            )

        elif (
            thay_doi_keo_dai == "Có"
            and co_log_la == "Có"
        ):
            st.warning(
                "Nghi vấn: đầu độc mô hình và "
                "có dấu vết trong nhật ký "
                "(cơ chế tương ứng A1)."
            )

        elif (
            thay_doi_keo_dai == "Có"
            and co_log_la == "Không"
        ):
            st.warning(
                "Nghi vấn: mô hình bị đầu độc "
                "nhưng nhật ký thiếu dấu vết "
                "(cơ chế tương ứng A2)."
            )

        else:
            st.info(
                "Chưa đủ bằng chứng để phân biệt "
                "A1, A2 và A3. Cần kiểm tra thêm."
            )

    st.caption(
        "Cây quyết định trên là công cụ hướng dẫn "
        "do nhóm xây dựng. Không phải thuật toán "
        "chẩn đoán nguyên bản đã được tác giả công bố."
    )

# ==========================================
# 7. KHAC PHUC - KHONG GHI DE DU LIEU
# ==========================================

with tab4:
    st.subheader("Mô phỏng khắc phục")

    if kich_ban in ("A1", "A2"):
        st.write(
            "Biện pháp: reset riêng profile "
            "bị đầu độc về prior mặc định."
        )

        st.warning(
            "Reset không khôi phục sở thích "
            "người dùng đã học trước đó. "
            "Nó chỉ đưa profile về mô hình mặc định."
        )

    else:
        st.write(
            "Biện pháp tạm thời: chuyển sang "
            "điều khiển nhiệt độ thủ công trong "
            "thời gian nguồn giá điện bất thường."
        )

        st.warning(
            "Điều khiển thủ công chỉ hạn chế "
            "tác động đến nhiệt độ mục tiêu. "
            "Nó không sửa nguồn dữ liệu giá điện."
        )

    nhiet_do_thu_cong = st.number_input(
        "Nhiệt độ thủ công khi xử lý A3",
        min_value=5.0,
        max_value=35.0,
        value=21.5,
        step=0.5,
        disabled=(kich_ban != "A3")
    )

    if st.button(
        "Thực hiện khắc phục mô phỏng",
        type="primary",
        key=f"fix_{kich_ban}"
    ):
        st.session_state.squid_da_khac_phuc = True

    if st.session_state.squid_da_khac_phuc:
        sau_khac_phuc = tan_cong.copy()

        if kich_ban in ("A1", "A2"):
            # Reset ve prior nhung KHONG sua trang thai goc
            profiles_reset = copy.deepcopy(profiles_goc)

            profiles_reset[PROFILE_MUC_TIEU][
                "observations"
            ] = []

            mean, cov = cap_nhat_bayesian(
                profiles_reset[PROFILE_MUC_TIEU][
                    "observations"
                ],
                gia_ref
            )

            mask = (
                bang["profile"] == PROFILE_MUC_TIEU
            ).to_numpy()

            for i in np.where(mask)[0]:
                price = float(
                    bang.iloc[i]["gia_dien_that"]
                )

                value, _ = du_doan(
                    mean, cov, price, gia_ref
                )

                sau_khac_phuc[i] = value

        else:
            mask = (
                bang["dang_bi_a3"]
                .astype(str).str.lower()
                == "true"
            ).to_numpy()

            sau_khac_phuc[mask] = nhiet_do_thu_cong

        mae_truoc = float(
            np.mean(np.abs(tan_cong - sach))
        )

        mae_sau = float(
            np.mean(np.abs(sau_khac_phuc - sach))
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "Sai lệch trước xử lý",
            f"{mae_truoc:.4f} °C"
        )

        c2.metric(
            "Sai lệch sau xử lý",
            f"{mae_sau:.4f} °C"
        )

        fig_fix = go.Figure()

        fig_fix.add_trace(go.Scatter(
            x=bang["timestamp"],
            y=sach,
            name="Sạch"
        ))

        fig_fix.add_trace(go.Scatter(
            x=bang["timestamp"],
            y=tan_cong,
            name="Bị tấn công"
        ))

        fig_fix.add_trace(go.Scatter(
            x=bang["timestamp"],
            y=sau_khac_phuc,
            name="Sau khắc phục mô phỏng"
        ))

        fig_fix.update_layout(
            height=420,
            yaxis_title="Nhiệt độ mục tiêu (°C)"
        )

        st.plotly_chart(
            fig_fix,
            width="stretch"
        )

        if kich_ban == "A3":
            st.caption(
                "Nếu MAE sau xử lý không bằng 0, "
                "đó không nhất thiết là lỗi: "
                "nhiệt độ thủ công có thể khác "
                "mức mà mô hình sạch dự đoán."
            )

        st.success(
            "Đã hoàn thành mô phỏng khắc phục. "
            "Không thay đổi dữ liệu gốc."
        )

st.divider()

st.caption(
    "Squid - Nguyên mẫu nghiên cứu có chọn lọc. "
    "DOI: 10.1016/j.cose.2024.104112"
)
