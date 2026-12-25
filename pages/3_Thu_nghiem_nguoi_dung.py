
from pathlib import Path
import csv
import random
import time
import uuid

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ==========================================
# 1. CAU HINH VA DUONG DAN
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

DATA_FILE = (
    ROOT / "results" / "tich_hop_tan_cong"
    / "so_sanh_3_tan_cong_theo_profile.csv"
)

OUT = ROOT / "results" / "thu_nghiem_nguoi_dung"
OUT.mkdir(parents=True, exist_ok=True)

st.set_page_config(
    page_title="Thu nghiem Squid",
    page_icon="🧪",
    layout="wide"
)
import sys as _sys
if str(ROOT) not in _sys.path:
    _sys.path.insert(0, str(ROOT))
from src.ui_common import setup_mode, guard_study, writable_results
guard_study()
setup_mode()
if OUT == ROOT / "results" / "thu_nghiem_nguoi_dung":
    OUT = writable_results() / "thu_nghiem_nguoi_dung"
    OUT.mkdir(parents=True, exist_ok=True)


st.title("🧪 THỬ NGHIỆM NGƯỜI DÙNG SQUID")

st.info(
    "Bạn sẽ phân tích 3 tình huống mô phỏng. "
    "Hãy quan sát thông tin rồi đưa ra nhận định. "
    "Bạn sẽ không được biết đáp án trước khi "
    "hoàn thành cả 3 tình huống."
)

st.caption(
    "Dữ liệu nhiệt độ và các cuộc tấn công "
    "được mô phỏng; không kết nối thiết bị thật. "
    "Không nhập tên, số điện thoại hoặc "
    "thông tin cá nhân."
)

if not DATA_FILE.exists():
    st.error(
        "Chưa có dữ liệu. Hãy chạy "
        "python src\\tan_cong_theo_profile.py"
    )
    st.stop()

df = pd.read_csv(DATA_FILE)
df["timestamp"] = pd.to_datetime(
    df["timestamp"], utc=True
)

if len(df) != 48:
    st.error("Dữ liệu ngày thử nghiệm không đủ 48 mốc.")
    st.stop()

# ==========================================
# 2. CAC LOAI TAN CONG VA DAP AN
# ==========================================

LOAI_TAN_CONG = [
    "A1 - Đầu độc mô hình có dấu vết trong nhật ký",
    "A2 - Đầu độc mô hình và che nhật ký",
    "A3 - Can thiệp dữ liệu giá điện",
    "Không xác định"
]

BIEN_PHAP = [
    "Reset profile bị đầu độc",
    "Điều khiển thủ công và kiểm tra nguồn giá điện",
    "Không cần xử lý",
    "Không xác định"
]

DAP_AN = {
    "A1": {
        "loai": LOAI_TAN_CONG[0],
        "bien_phap": BIEN_PHAP[0],
        "cot": "nhiet_do_a1"
    },
    "A2": {
        "loai": LOAI_TAN_CONG[1],
        "bien_phap": BIEN_PHAP[0],
        "cot": "nhiet_do_a2"
    },
    "A3": {
        "loai": LOAI_TAN_CONG[2],
        "bien_phap": BIEN_PHAP[1],
        "cot": "nhiet_do_a3"
    }
}

# ==========================================
# 3. TRANG THAI CUA NGUOI THAM GIA
# ==========================================

if "tn_id" not in st.session_state:
    st.session_state.tn_id = str(uuid.uuid4())

if "tn_thu_tu" not in st.session_state:
    thu_tu = ["A1", "A2", "A3"]
    random.SystemRandom().shuffle(thu_tu)
    st.session_state.tn_thu_tu = thu_tu

if "tn_vi_tri" not in st.session_state:
    st.session_state.tn_vi_tri = 0

if "tn_bat_dau" not in st.session_state:
    st.session_state.tn_bat_dau = time.monotonic()

if "tn_ket_qua" not in st.session_state:
    st.session_state.tn_ket_qua = []

if "tn_hoan_tat" not in st.session_state:
    st.session_state.tn_hoan_tat = False

if "tn_da_luu" not in st.session_state:
    st.session_state.tn_da_luu = False


def luu_ket_qua():
    participant_id = st.session_state.tn_id

    # Mot file rieng cho moi nguoi tham gia
    # Tranh ghi de ket qua cua nguoi khac.
    path = OUT / f"{participant_id}.csv"

    fields = [
        "participant_id",
        "lan_thu",
        "tinh_huong_that",
        "loai_tra_loi",
        "bien_phap_tra_loi",
        "nhan_dien_dung",
        "xu_ly_dung",
        "thoi_gian_giay"
    ]

    with open(
        path, "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=fields
        )
        writer.writeheader()
        writer.writerows(
            st.session_state.tn_ket_qua
        )

    return path


# ==========================================
# 4. HIEN THI SAU KHI HOAN THANH
# ==========================================

if st.session_state.tn_hoan_tat:

    st.success("Bạn đã hoàn thành thử nghiệm!")

    bang_ket_qua = pd.DataFrame(
        st.session_state.tn_ket_qua
    )

    so_dung = int(
        bang_ket_qua["nhan_dien_dung"].sum()
    )

    so_xu_ly_dung = int(
        bang_ket_qua["xu_ly_dung"].sum()
    )

    c1, c2 = st.columns(2)

    c1.metric(
        "Nhận diện đúng",
        f"{so_dung}/3"
    )

    c2.metric(
        "Chọn xử lý đúng",
        f"{so_xu_ly_dung}/3"
    )

    st.subheader("Kết quả từng tình huống")

    st.dataframe(
        bang_ket_qua,
        hide_index=True,
        width="stretch"
    )

    st.write(
        "A1: Đầu độc mô hình có dấu vết nhật ký. "
        "Biện pháp mô phỏng: reset profile."
    )

    st.write(
        "A2: Đầu độc mô hình nhưng nhật ký "
        "người dùng bị che. "
        "Biện pháp mô phỏng: reset profile."
    )

    st.write(
        "A3: Dữ liệu giá điện bị can thiệp. "
        "Biện pháp tạm thời: điều khiển thủ công "
        "và kiểm tra nguồn giá điện."
    )

    if not st.session_state.tn_da_luu:
        path = luu_ket_qua()
        st.session_state.tn_da_luu = True

    st.info(
        "Kết quả đã được lưu vào thư mục "
        "results/thu_nghiem_nguoi_dung."
    )

    st.stop()

# ==========================================
# 5. HIEN THI TINH HUONG AN DANH
# ==========================================

vi_tri = st.session_state.tn_vi_tri
kich_ban = st.session_state.tn_thu_tu[vi_tri]

st.progress(
    vi_tri / 3,
    text=f"Tình huống {vi_tri + 1} / 3"
)

st.subheader(f"Tình huống {vi_tri + 1}")

st.write(
    "Hệ thống sưởi thông minh đang hoạt động. "
    "Bạn phát hiện nhiệt độ mục tiêu có dấu hiệu "
    "bất thường. Hãy phân tích dữ liệu bên dưới."
)

cot_du_doan = DAP_AN[kich_ban]["cot"]

# Khong hien thi duong du doan sach
# vi duong sach chi co trong thuc nghiem.
fig = go.Figure()

fig.add_trace(go.Scatter(
    x=df["timestamp"],
    y=df[cot_du_doan],
    mode="lines+markers",
    name="Nhiệt độ AI dự đoán"
))

fig.update_layout(
    title="Nhiệt độ mục tiêu trong ngày",
    xaxis_title="Thời gian UTC",
    yaxis_title="Nhiệt độ (°C)",
    height=390
)

st.plotly_chart(
    fig, width="stretch"
)

# ==========================================
# 6. NHAT KY NGUOI DUNG DUOC XEM
# ==========================================

st.markdown("#### Nhật ký tương tác")

if kich_ban == "A1":

    # Dung cung seed voi script A1 tich hop.
    rng = np.random.default_rng(42)

    log = pd.DataFrame({
        "Thời gian": pd.date_range(
            "2019-01-01 16:00",
            periods=40,
            freq="30s",
            tz="UTC"
        ),
        "Nhiệt độ được nhập": rng.uniform(
            7.5, 10.0, 40
        )
    })

    st.dataframe(
        log,
        hide_index=True,
        width="stretch",
        height=220
    )

else:
    st.write(
        "Không có thao tác điều chỉnh nhiệt độ "
        "nào được ghi nhận trong khoảng nghi vấn."
    )

# ==========================================
# 7. THONG TIN GIA DIEN
# ==========================================

st.markdown("#### Kiểm tra dữ liệu giá điện")

# Nguon gia that la du lieu tham chieu
# cua thuc nghiem, khong phai ket noi
# API truc tiep trong thoi gian thuc.

if kich_ban == "A3":
    gia_dau_vao = df["gia_dien_a3"].to_numpy()
else:
    gia_dau_vao = df["gia_dien_that"].to_numpy()

bang_gia = pd.DataFrame({
    "Thời gian UTC": df["timestamp"],
    "Giá điện hệ thống nhận (p/kWh)":
        gia_dau_vao,
    "Giá đối chiếu từ dữ liệu gốc (p/kWh)":
        df["gia_dien_that"]
})

st.dataframe(
    bang_gia,
    hide_index=True,
    width="stretch",
    height=230
)

st.caption(
    "Cột đối chiếu là dữ liệu Octopus đã lưu "
    "trước thí nghiệm, không phải kết nối "
    "thời gian thực đến nhà cung cấp."
)

# ==========================================
# 8. NGUOI THAM GIA TRA LOI
# ==========================================

st.markdown("#### Câu trả lời của bạn")

with st.form(f"tra_loi_{vi_tri}"):

    loai = st.radio(
        "Bạn nghi ngờ nguyên nhân nào?",
        LOAI_TAN_CONG,
        index=None
    )

    bien_phap = st.radio(
        "Bạn sẽ chọn biện pháp xử lý nào?",
        BIEN_PHAP,
        index=None
    )

    gui = st.form_submit_button(
        "Gửi câu trả lời",
        type="primary"
    )

if gui:

    if loai is None or bien_phap is None:
        st.error(
            "Hãy chọn đủ cả hai câu trả lời."
        )
        st.stop()

    thoi_gian = round(
        time.monotonic()
        - st.session_state.tn_bat_dau,
        2
    )

    dung_loai = (
        loai == DAP_AN[kich_ban]["loai"]
    )

    dung_xu_ly = (
        bien_phap == DAP_AN[kich_ban]["bien_phap"]
    )

    st.session_state.tn_ket_qua.append({
        "participant_id": st.session_state.tn_id,
        "lan_thu": vi_tri + 1,
        "tinh_huong_that": kich_ban,
        "loai_tra_loi": loai,
        "bien_phap_tra_loi": bien_phap,
        "nhan_dien_dung": int(dung_loai),
        "xu_ly_dung": int(dung_xu_ly),
        "thoi_gian_giay": thoi_gian
    })

    st.session_state.tn_vi_tri += 1

    if st.session_state.tn_vi_tri >= 3:
        st.session_state.tn_hoan_tat = True
    else:
        st.session_state.tn_bat_dau = (
            time.monotonic()
        )

    st.rerun()
