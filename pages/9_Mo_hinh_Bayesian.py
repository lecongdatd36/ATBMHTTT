from pathlib import Path
import sys
import numpy as np
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.ui_common import setup_mode,guard_study
from src.bayesian_model import posterior,predict_distribution,uncenter,PRIOR_MEAN,PRIOR_COV,NOISE_VAR
from src.quan_ly_5_che_do_suoi import doc_gia_dien,doc_trang_thai,PROFILE_NAMES
st.set_page_config(page_title='Hồi quy Bayesian',layout='wide');guard_study();setup_mode()
st.title('Hồi quy tuyến tính Bayesian')
st.latex(r'T=\theta_0+\theta_1(P-P_{ref}),\quad \beta_0=\theta_0-\theta_1P_{ref},\quad\beta_1=\theta_1')
st.write('θ₀ là nhiệt độ tại giá tham chiếu. β₀ là nhiệt độ khi giá bằng 0. Khi đổi hệ tọa độ phải đổi cả mean và covariance của prior/posterior.')
df,ref=doc_gia_dien();_,profiles=doc_trang_thai();name=st.selectbox('Heating profile',PROFILE_NAMES)
obs=profiles[name]['observations'];m,s=posterior(obs,ref);beta,cov_beta=uncenter(m,s,ref)
price=st.number_input('Giá cần dự đoán (pence/kWh)',value=ref,step=.5)
pred=predict_distribution(m,s,[price],ref)
a,b,c=st.columns(3);a.metric('Nhiệt độ tại giá tham chiếu',f'{m[0]:.3f} °C');b.metric('Nhiệt độ khi giá = 0',f'{beta[0]:.3f} °C');c.metric('Nhiệt độ tại giá đã chọn',f'{pred["mean"][0]:.3f} °C')
st.write(f'Giá tham chiếu: {ref:.3f} pence/kWh, trung vị toàn năm cho mô hình minh họa. Bộ benchmark dùng trung vị tháng 1 riêng để tránh dùng giá kiểm thử khi tạo mô hình.')
st.dataframe(pd.DataFrame({'Khoảng':['Trung bình posterior 99%','Dự đoán quan sát mới 99%'],'Cận dưới °C':[pred['credible_low'][0],pred['predictive_low'][0]],'Cận trên °C':[pred['credible_high'][0],pred['predictive_high'][0]]}),hide_index=True)
st.info('22°C mặc định và năm profile theo mô tả bài báo. θ₁ = −0,1, prior covariance diag(4; 0,04), noise variance 0,25°C² và lịch cụ thể là giả định của nhóm. Bài báo không cung cấp đủ hệ số để tái lập nguyên bản.')
st.latex(r'S_N^{-1}=S_0^{-1}+X^TX/\sigma^2,\quad m_N=S_N(S_0^{-1}m_0+X^Ty/\sigma^2)')
st.dataframe(pd.DataFrame(s,index=['θ₀','θ₁'],columns=['θ₀','θ₁']))
st.caption('Mỗi lần cập nhật tính lại từ prior và toàn bộ quan sát một lần, tránh đếm dữ liệu cũ hai lần. Năm profile lưu quan sát độc lập.')
picture=ROOT/'results/figures/04_bayesian_regression.png'
if picture.exists():st.image(str(picture))
