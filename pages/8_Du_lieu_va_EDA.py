from pathlib import Path
import sys
import json
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.ui_common import setup_mode,guard_study
st.set_page_config(page_title='Dữ liệu và EDA',layout='wide')
guard_study();setup_mode()
st.title('Dữ liệu và phân tích khám phá')
split_dir=ROOT/'data/splits'
manifest_path=split_dir/'manifest.json'
if manifest_path.exists():
    manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
    st.subheader('Chia dữ liệu train / validation / test')
    st.caption('Tỷ lệ mục tiêu 70% / 15% / 15% theo thời gian, giữ nguyên ngày UTC. Do làm tròn theo ngày, tỷ lệ số dòng có thể lệch nhẹ.')
    rows=[]
    for name,record in manifest['splits'].items():
        rows.append({'Tập':name,'Số dòng':record['rows'],'Số ngày':record['days'],
                     'Tỷ lệ (%)':round(record['row_fraction']*100,2),
                     'Bắt đầu UTC':record['start'],'Kết thúc UTC':record['end']})
    st.dataframe(pd.DataFrame(rows),hide_index=True)
    for column,(name,record) in zip(st.columns(3),manifest['splits'].items()):
        file=split_dir/record['file']
        column.download_button(f'Tải {name}.csv',file.read_bytes(),file.name,'text/csv')
    st.info('Train để học và tính giá tham chiếu; validation để chọn tham số; test để đánh giá cuối cùng. Đây là dữ liệu giá điện, chưa có nhãn nhiệt độ thực. Kết quả benchmark đang lưu vẫn dùng cách chia cũ: tháng 1 / tháng 2–12.')
else:
    st.info('Chạy python -m src.chia_du_lieu để tạo ba tập dữ liệu.')
path=ROOT/'results/statistics/data_audit.json'
if not path.exists():
    st.info('Chạy run_evaluation.bat để tạo kết quả.');st.stop()
audit=json.loads(path.read_text(encoding='utf-8'))
df=pd.DataFrame(audit['datasets']);st.dataframe(df,hide_index=True)
st.caption('Đơn vị pence/kWh, mốc thời gian UTC. Giá âm và ngoại lai được giữ nguyên. Tệp gốc chưa có biên nhận URL/ngày tải nên nguồn gốc tải chỉ được xác nhận một phần.')
st.download_button('Tải thống kê CSV',df.to_csv(index=False).encode('utf-8-sig'),'dataset_audit.csv','text/csv')
names={'Phân phối giá':'02_price_distribution.png','Chuỗi thời gian':'03_price_time.png','Giá theo tháng':'eda_month.png','Giá theo giờ':'eda_hour.png','Boxplot':'eda_boxplot_month.png','Heatmap':'eda_heatmap.png','Giá và nhiệt độ dự đoán':'eda_price_temperature.png'}
choice=st.selectbox('Chọn biểu đồ',list(names));picture=ROOT/'results/figures'/names[choice]
st.image(str(picture));st.download_button('Tải PNG 300 DPI',picture.read_bytes(),picture.name,'image/png')
