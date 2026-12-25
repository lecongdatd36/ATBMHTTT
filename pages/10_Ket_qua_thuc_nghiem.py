from pathlib import Path
import json
import sys
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.ui_common import setup_mode,guard_study
st.set_page_config(page_title='Kết quả thực nghiệm',layout='wide');guard_study();setup_mode()
st.title('Kết quả thực nghiệm đã kiểm tra')
v2=ROOT/'results/helper_v2_final'
if (v2/'protocol.json').exists() and json.loads((v2/'protocol.json').read_text(encoding='utf-8')).get('status')=='COMPLETED':
    st.subheader('Helper V2: cải thiện so với baseline')
    compare=pd.read_csv(v2/'so_sanh_baseline_v2.csv')
    st.dataframe(compare[compare.case.isin(['A1','A2','A3'])][['split','case','trials','detected_pct_baseline','detected_pct_v2','recovered_pct_v2']],hide_index=True)
    st.image(str(v2/'so_sanh_test.png'))
    st.write('Báo động giả trên ba tình huống không tấn công')
    st.dataframe(pd.read_csv(v2/'bao_dong_gia.csv'),hide_index=True)
    with st.expander('Đủ chín tình huống và tải kết quả V2'):
        st.dataframe(pd.read_csv(v2/'tong_hop.csv'),hide_index=True)
        st.download_button('Tải kết quả Helper V2',(v2/'so_sanh_baseline_v2.csv').read_bytes(),'so_sanh_baseline_v2.csv','text/csv')
    st.caption('Các tỷ lệ mô tả mô phỏng với cấu hình chọn từ validation. So sánh trực tiếp với baseline cùng điều kiện. Các chỉ số người dùng trong bài báo có giao thức khác.')
split_results=ROOT/'results/chia_tap'
split_config=split_results/'cau_hinh.json'
if split_config.exists():
    split_status=json.loads(split_config.read_text(encoding='utf-8'))
    st.subheader('Kết quả train / validation / test')
    st.caption('Mô hình học trên train và giữ cố định khi đánh giá validation/test. Nhiệt độ và tấn công là mô phỏng. Train là kết quả trong mẫu; validation/test là ngoài mẫu.')
    if split_status.get('status')=='COMPLETED':
        regression=pd.read_csv(split_results/'hoi_quy_cac_tap.csv')
        st.write('Dự đoán nhiệt độ mô phỏng')
        st.dataframe(regression.rename(columns={'split':'Tập','rows':'Số dòng',
                     'mae_c':'MAE (°C)','rmse_c':'RMSE (°C)','r2':'R²',
                     'predictive_coverage_95_pct':'Độ bao phủ khoảng dự đoán 95% (%)'}),hide_index=True)
        overview=pd.read_csv(split_results/'tong_quan_cac_tap.csv')
        st.write('Phát hiện và khôi phục tấn công')
        st.dataframe(overview[['split','days','trials','detected_attack_pct','recovered_attack_pct',
                              'healthy_false_alarm_pct']].rename(columns={
                     'split':'Tập','days':'Ngày','trials':'Tổng lượt (9 tình huống)',
                     'detected_attack_pct':'Phát hiện A1–A3 (%)',
                     'recovered_attack_pct':'Khôi phục A1–A3 (%)',
                     'healthy_false_alarm_pct':'Báo động giả A0 (%)'}),hide_index=True)
        st.caption('Tỷ lệ phát hiện/khôi phục gộp đều ba loại A1, A2, A3. Báo động giả chỉ tính trên tình huống bình thường A0.')
        st.image(str(split_results/'so_sanh_cac_tap.png'))
        with st.expander('Chi tiết từng kịch bản và tải kết quả'):
            summary=pd.read_csv(split_results/'tong_hop_tan_cong.csv')
            st.dataframe(summary,hide_index=True)
            for filename,label in [('hoi_quy_cac_tap.csv','Tải kết quả hồi quy'),
                                   ('tong_hop_tan_cong.csv','Tải tổng hợp tấn công'),
                                   ('KET_QUA.md','Tải báo cáo kết quả')]:
                file=split_results/filename
                st.download_button(label,file.read_bytes(),filename)
    else:
        st.info('Đang chạy đánh giá ba tập. Kết quả sẽ hiện ở đây khi hoàn tất; tải lại trang để cập nhật.')
st.info('Phân tích khảo sát người thật và benchmark kỹ thuật được trình bày riêng. Thay đổi sở thích hợp lệ vẫn có thể gây báo động nhầm. Chưa có bằng chứng hiệu quả người dùng của giao diện B.')
files=sorted((ROOT/'results/tables').glob('*.csv'))
if not files:st.info('Chạy run_evaluation.bat.');st.stop()
selected=st.selectbox('Bảng kết quả',files,format_func=lambda p:p.stem.replace('_',' '))
df=pd.read_csv(selected);st.dataframe(df,hide_index=True);st.download_button('Tải bảng CSV',selected.read_bytes(),selected.name,'text/csv')
book=ROOT/'results/tables/research_results.xlsx'
if book.exists():st.download_button('Tải toàn bộ bảng Excel',book.read_bytes(),book.name,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
figures=sorted((ROOT/'results/figures').glob('*.png'))
picture=st.selectbox('Biểu đồ',figures,format_func=lambda p:p.stem.replace('_',' '));st.image(str(picture));st.download_button('Tải biểu đồ PNG 300 DPI',picture.read_bytes(),picture.name,'image/png')
st.subheader('Thu thập A/B')
st.write('Trang Thử nghiệm A/B phân ngẫu nhiên hai giao diện, xáo thứ tự, ghi hành động đề xuất và lựa chọn thực tế riêng. Demo lưu ở vùng nội bộ. Chưa có phiên nghiên cứu hợp lệ thì không tạo tỷ lệ.')
from src.ab_study import FIELDS,load_sessions
st.download_button('Tải mẫu cấu trúc A/B',pd.DataFrame(columns=FIELDS).to_csv(index=False).encode('utf-8-sig'),'mau_ab.csv','text/csv')
data=load_sessions(ROOT/'results/thu_nghiem_ab_v2')
if data.empty:st.info('Chưa có dữ liệu A/B Research hoàn chỉnh.')
else:st.dataframe(data.groupby('arm').agg(nguoi=('participant_id','nunique'),luot=('scenario_id','count')))
