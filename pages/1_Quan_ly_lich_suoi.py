
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ==============================================
# 1. KET NOI VOI MO HINH SQUID DA CO
# ==============================================

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.quan_ly_5_che_do_suoi import (
    PROFILE_NAMES,
    PRIOR_MEAN,
    doc_gia_dien,
    doc_trang_thai,
    luu_trang_thai,
    cap_nhat_bayesian,
    them_du_lieu_hoc,
    reset_profile,
    sua_lich,
    tao_bang_du_doan,
)

st.set_page_config(
    page_title="Lich suoi Squid",
    page_icon="🌡️",
    layout="wide"
)
import sys as _sys
if str(ROOT) not in _sys.path:
    _sys.path.insert(0, str(ROOT))
from src.ui_common import setup_mode, guard_study, writable_results
guard_study()
setup_mode()


st.title("🌡️ QUẢN LÝ 5 CHẾ ĐỘ SƯỞI SQUID")
st.caption(
    "Nguyên mẫu tái hiện cơ chế heating profile, "
    "lịch tuần và Bayesian Regression."
)

st.info(
    "Dữ liệu giá điện: Octopus Energy London 2019. "
    "Lịch sưởi và nhiệt độ người dùng là dữ liệu mô phỏng. "
    "Thay đổi được lưu riêng trong vùng của phiên làm việc."
)

TEN_THU = [
    "Thứ Hai",
    "Thứ Ba",
    "Thứ Tư",
    "Thứ Năm",
    "Thứ Sáu",
    "Thứ Bảy",
    "Chủ nhật",
]


def nap_du_lieu():
    df, gia_ref = doc_gia_dien()
    lich, profiles = doc_trang_thai(writable_results())

    bang, models = tao_bang_du_doan(
        df, lich, profiles, gia_ref, write=False
    )

    bang["timestamp"] = pd.to_datetime(
        bang["timestamp"], utc=True
    )

    return df, gia_ref, lich, profiles, bang, models


try:
    df, gia_ref, lich, profiles, bang, models = nap_du_lieu()
except Exception as exc:
    st.error(f"Không đọc được trạng thái Squid: {exc}")
    st.stop()


def tinh_du_doan_profile(ten, gia):
    mean, cov = cap_nhat_bayesian(
        profiles[ten]["observations"], gia_ref
    )

    x = np.array([1.0, float(gia) - gia_ref])
    temp = float(x @ mean)
    std = float(np.sqrt(x @ cov @ x))

    return temp, std, mean


# ==============================================
# 2. TONG QUAN
# ==============================================

st.subheader("Tổng quan hệ thống")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Heating Profile", len(PROFILE_NAMES))
c2.metric("Lịch tuần", "7 ngày")
c3.metric("Mốc dự đoán", len(bang))
c4.metric("Giá tham chiếu", f"{gia_ref:.3f} p/kWh")

tab_lich, tab_ai, tab_hoc, tab_sua, tab_reset = st.tabs([
    "📅 Lịch sưởi",
    "🧠 Mô hình Bayesian",
    "✍️ AI học nhiệt độ",
    "🛠️ Sửa lịch",
    "🔄 Reset profile",
])

# ==============================================
# 3. XEM LICH SUOI
# ==============================================

with tab_lich:
    st.subheader("Lịch sưởi 7 ngày")

    thu = st.selectbox(
        "Chọn ngày trong tuần",
        range(7),
        format_func=lambda x: TEN_THU[x],
        key="lich_chon_thu"
    )

    bang_ngay = bang[
        bang["timestamp"].dt.weekday == thu
    ].copy()

    bang_ngay = bang_ngay.sort_values("timestamp")

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=bang_ngay["timestamp"],
        y=bang_ngay["nhiet_do_du_doan"],
        mode="lines+markers",
        name="Nhiệt độ AI",
        customdata=np.column_stack([
            bang_ngay["profile"],
            bang_ngay["price_p_per_kwh"]
        ]),
        hovertemplate=(
            "Thời gian: %{x}<br>"
            "Nhiệt độ: %{y:.2f}°C<br>"
            "Profile: %{customdata[0]}<br>"
            "Giá điện: %{customdata[1]:.3f} p/kWh"
            "<extra></extra>"
        )
    ))

    fig.update_layout(
        title=f"Nhiệt độ dự đoán - {TEN_THU[thu]}",
        xaxis_title="Thời gian UTC",
        yaxis_title="Nhiệt độ mục tiêu (°C)",
        height=450,
        hovermode="closest"
    )

    st.plotly_chart(fig, width="stretch")

    st.markdown("#### Lịch hoạt động theo khung giờ")

    bang_lich = pd.DataFrame({
        "Giờ bắt đầu": [
            f"{i // 2:02d}:{(i % 2) * 30:02d}"
            for i in range(48)
        ],
        "Giờ kết thúc": [
            f"{(i + 1) // 2:02d}:{((i + 1) % 2) * 30:02d}"
            for i in range(48)
        ],
        "Heating Profile": lich[str(thu)]
    })

    st.dataframe(
        bang_lich,
        width="stretch",
        hide_index=True
    )

    with st.expander("Xem dữ liệu dự đoán chi tiết"):
        st.dataframe(
            bang_ngay,
            width="stretch",
            hide_index=True
        )

# ==============================================
# 4. GIAI THICH MO HINH BAYESIAN
# ==============================================

with tab_ai:
    st.subheader("Trạng thái Bayesian của từng profile")

    ten_ai = st.selectbox(
        "Chọn profile để xem",
        PROFILE_NAMES,
        key="profile_ai"
    )

    mean, cov = models[ten_ai]

    so_mau = len(
        profiles[ten_ai]["observations"]
    )

    # He so chan khi gia dien = 0
    he_so_chan_goc = (
        float(mean[0]) - float(mean[1]) * gia_ref
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Nhiệt độ tại giá tham chiếu",
        f"{mean[0]:.3f} °C"
    )

    c2.metric(
        "Hệ số nhạy giá",
        f"{mean[1]:+.5f}"
    )

    c3.metric(
        "Số mẫu đã học",
        so_mau
    )

    st.write(
        "Nhiệt độ mô hình dự đoán nếu "
        f"giá điện bằng 0: **{he_so_chan_goc:.3f}°C**."
    )

    if mean[1] < 0:
        st.success(
            "Hệ số âm: giá điện tăng thì "
            "nhiệt độ mục tiêu có xu hướng giảm."
        )
    elif mean[1] > 0:
        st.warning(
            "Hệ số dương: giá điện tăng thì "
            "nhiệt độ mục tiêu có xu hướng tăng."
        )
    else:
        st.info(
            "Hệ số bằng 0: nhiệt độ dự đoán "
            "không phụ thuộc vào giá điện."
        )

    gia_min = float(
        df["price_p_per_kwh"].quantile(0.01)
    )
    gia_max = float(
        df["price_p_per_kwh"].quantile(0.99)
    )

    x_grid = np.linspace(
        gia_min, gia_max, 150
    )

    X = np.column_stack([
        np.ones(len(x_grid)),
        x_grid - gia_ref
    ])

    y = X @ mean

    std = np.sqrt(
        np.sum((X @ cov) * X, axis=1)
    )

    fig_ai = go.Figure()

    fig_ai.add_trace(go.Scatter(
        x=x_grid,
        y=y + 2.576 * std,
        mode="lines",
        line=dict(width=0),
        name="Cận trên"
    ))

    fig_ai.add_trace(go.Scatter(
        x=x_grid,
        y=y - 2.576 * std,
        mode="lines",
        fill="tonexty",
        line=dict(width=0),
        name="Khoảng bất định 99%"
    ))

    fig_ai.add_trace(go.Scatter(
        x=x_grid,
        y=y,
        mode="lines",
        name="Dự đoán Bayesian"
    ))

    fig_ai.update_layout(
        title=f"Bayesian Regression - {ten_ai}",
        xaxis_title="Giá điện (p/kWh)",
        yaxis_title="Nhiệt độ mục tiêu (°C)",
        height=450
    )

    st.plotly_chart(
        fig_ai,
        width="stretch"
    )

    st.caption(
        "Dải 99% là khoảng bất định của giá trị "
        "trung bình dự đoán theo posterior mô phỏng, "
        "không phải độ chính xác 99% hay "
        "khoảng nhiệt độ phòng thực tế."
    )

    with st.expander("Xem dữ liệu người dùng đã học"):
        obs = profiles[ten_ai]["observations"]

        if obs:
            st.dataframe(
                pd.DataFrame(obs),
                width="stretch"
            )
        else:
            st.info("Profile này đang ở trạng thái mặc định.")

# ==============================================
# 5. NHAP NHlET DO CHO AI HOC
# ==============================================

with tab_hoc:
    st.subheader("Dạy AI một sở thích nhiệt độ mới")

    st.write(
        "Mỗi lần nhập nhiệt độ, chương trình sẽ "
        "lưu một quan sát gồm giá điện và nhiệt độ. "
        "Sau đó Bayesian cập nhật lại mô hình "
        "của đúng profile được chọn."
    )

    ten_hoc = st.selectbox(
        "Profile cần học",
        PROFILE_NAMES,
        key="profile_hoc"
    )

    ngay_hoc = st.selectbox(
        "Chọn ngày có dữ liệu giá điện",
        sorted(
            df["timestamp"].dt.date.unique()
        ),
        index=0,
        key="ngay_hoc"
    )

    gia_ngay = df[
        df["timestamp"].dt.date == ngay_hoc
    ].copy().sort_values("timestamp")

    moc = st.selectbox(
        "Mốc giá điện",
        range(len(gia_ngay)),
        format_func=lambda i: (
            f"{gia_ngay.iloc[i]['timestamp']}"
            f" — {gia_ngay.iloc[i]['price_p_per_kwh']:.3f}"
            " p/kWh"
        ),
        key="moc_gia_hoc"
    )

    gia_duoc_chon = float(
        gia_ngay.iloc[moc]["price_p_per_kwh"]
    )

    nhiet_do = st.number_input(
        "Nhiệt độ mong muốn (°C)",
        min_value=5.0,
        max_value=35.0,
        value=22.0,
        step=0.5
    )

    du_doan_cu, _, _ = tinh_du_doan_profile(
        ten_hoc, gia_duoc_chon
    )

    st.write(
        f"Trước khi học, {ten_hoc} dự đoán "
        f"**{du_doan_cu:.2f}°C** tại giá điện này."
    )

    if st.button(
        "Lưu thao tác và cập nhật AI",
        type="primary",
        key="luu_hoc"
    ):
        them_du_lieu_hoc(
            profiles,
            ten_hoc,
            gia_duoc_chon,
            nhiet_do
        )

        luu_trang_thai(lich, profiles, writable_results())

        tao_bang_du_doan(
            df, lich, profiles, gia_ref, write=False
        )

        st.success(
            f"Đã cập nhật {ten_hoc} bằng "
            f"nhiệt độ {nhiet_do:.1f}°C."
        )

        st.rerun()

# ==============================================
# 6. CHINH SUA LICH SUOI
# ==============================================

with tab_sua:
    st.subheader("Điều chỉnh lịch sưởi")

    thu_sua = st.selectbox(
        "Ngày cần chỉnh",
        range(7),
        format_func=lambda x: TEN_THU[x],
        key="thu_sua"
    )

    gio_dau = st.number_input(
        "Giờ bắt đầu",
        min_value=0,
        max_value=23,
        value=6,
        step=1
    )

    gio_cuoi = st.number_input(
        "Giờ kết thúc",
        min_value=1,
        max_value=24,
        value=9,
        step=1
    )

    ten_sua = st.selectbox(
        "Chế độ áp dụng",
        PROFILE_NAMES,
        key="ten_sua"
    )

    st.caption(
        "Khoảng giờ tính từ giờ bắt đầu "
        "đến trước giờ kết thúc (UTC). "
        "Phiên bản hiện tại chỉnh theo giờ tròn."
    )

    if st.button(
        "Lưu thay đổi lịch",
        key="luu_lich"
    ):
        if gio_dau >= gio_cuoi:
            st.error(
                "Giờ bắt đầu phải nhỏ hơn giờ kết thúc."
            )
        else:
            sua_lich(
                lich,
                thu_sua,
                gio_dau,
                gio_cuoi,
                ten_sua
            )

            luu_trang_thai(lich, profiles, writable_results())

            tao_bang_du_doan(
                df, lich, profiles, gia_ref, write=False
            )

            st.success("Đã lưu lịch sưởi mới.")
            st.rerun()

# ==============================================
# 7. RESET RIENG TUNG PROFILE
# ==============================================

with tab_reset:
    st.subheader("Reset heating profile")

    st.warning(
        "Reset sẽ xóa toàn bộ quan sát đã học "
        "của profile được chọn, đưa về prior "
        "mặc định. Các profile khác không bị xóa."
    )

    ten_reset = st.selectbox(
        "Chọn profile cần reset",
        PROFILE_NAMES,
        key="ten_reset"
    )

    st.write(
        "Số mẫu đang lưu:",
        len(profiles[ten_reset]["observations"])
    )

    xac_nhan = st.checkbox(
        "Tôi xác nhận muốn xóa dữ liệu học "
        "của profile này."
    )

    if st.button(
        "Reset profile",
        disabled=not xac_nhan,
        key="reset_profile"
    ):
        reset_profile(profiles, ten_reset)
        luu_trang_thai(lich, profiles, writable_results())

        tao_bang_du_doan(
            df, lich, profiles, gia_ref, write=False
        )

        st.success(
            f"Đã reset {ten_reset} về mô hình mặc định."
        )
        st.rerun()

st.divider()

st.caption(
    "Dự án tái hiện có chọn lọc Squid — "
    "DOI: 10.1016/j.cose.2024.104112. "
    "Giá điện sử dụng dữ liệu công khai; "
    "dữ liệu nhiệt độ và lịch sưởi do nhóm mô phỏng."
)
