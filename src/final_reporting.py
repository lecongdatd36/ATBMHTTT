"""Generate research reports and exhibit provenance from verified local outputs."""
from pathlib import Path
import ast
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from .evaluation_metrics import error_metrics

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs';TAB=ROOT/'results/tables';STAT=ROOT/'results/statistics';FIG=ROOT/'results/figures'


def md_table(frame):
    cols=list(frame.columns)
    def value(v):
        return 'N/A' if pd.isna(v) else str(v).replace('|','/').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(cols)+' |','|'+'---|'*len(cols)]+['| '+' | '.join(value(v) for v in row)+' |' for row in frame.itertuples(index=False,name=None)])


def write(name,text):
    (DOC/name).write_text(text.strip()+'\n',encoding='utf-8')


def mapping():
    rows=[
    ('Table 1',3,'Năm nguyên tắc thiết kế an ninh: chỉ dẫn, quan sát hành vi, dấu hiệu, hỗ trợ xử lý, phản hồi sau xử lý','app.py; pages/4_Helper_Tool_Fig5.py; src/helper_tool_cai_tien.py','Partially reproduced','Bổ sung checkpoint và đối chiếu giá','Chưa đo trải nghiệm/cảm giác trong nhà'),
    ('Table 2',6,'A1 20 phút, A2 một giờ và ẩn đầu vào, A3 năm giờ; reset hoặc Manual','src/tan_cong_a1.py; src/tan_cong_a2.py; src/tan_cong_a3.py; src/tan_cong_theo_profile.py','Partially reproduced','Nhiệt độ, cường độ và hệ số giá là mô phỏng','Không có thiết bị hoặc dữ liệu hộ gốc'),
    ('Table 3',8,'Đặc điểm 10 hộ, 18 người','docs/PAPER_MAPPING.md','Not reproducible','Khảo sát nhóm là tập độc lập','Không có dữ liệu cá nhân nghiên cứu gốc để tái lập'),
    ('Table 4',9,'Ba tuần làm quen và bốn tuần can thiệp','pages/6_Thu_Nghiem_AB.py; docs/AB_PROTOCOL.md','Partially reproduced','Pilot sáu tình huống ngắn với phân nhóm giao diện','Không tái lập nghiên cứu thực địa bảy tuần'),
    ('Table 5',9,'Sáu mục tiêu huấn luyện từ mở Helper đến retrain profile','pages/1_Quan_ly_lich_suoi.py; pages/4_Helper_Tool_Fig5.py','Partially reproduced','Hướng dẫn bằng văn bản và demo','Thiếu video một phút và trải nghiệm thiết bị'),
    ('Figure 1',4,'Van, relay, cube, ứng dụng','app.py; results/figures/01_architecture.png','Partially reproduced','Chỉ kiến trúc phần mềm offline','Không giao tiếp Netatmo, không đo nhiệt phòng'),
    ('Figure 2',5,'Lịch tuần và năm heating profile','src/quan_ly_5_che_do_suoi.py; pages/1_Quan_ly_lich_suoi.py','Partially reproduced','Lịch mặc định của nhóm, UTC','Không khẳng định trùng khung giờ ảnh bài gốc'),
    ('Figure 3',5,'XAI: lịch nhiệt độ, gauge, posterior 99%, lịch sử nhập, nhật ký','app.py; pages/9_Mo_hinh_Bayesian.py; pages/1_Quan_ly_lich_suoi.py','Partially reproduced','Tách credible và predictive interval; gauge ngưỡng nhóm','Chưa có tua toàn bộ lịch sử posterior và chuẩn hóa gauge gốc'),
    ('Figure 4',7,'Dấu hiệu thừa log, gauge bất thường, giá khác ngày','pages/2_Phat_hien_tan_cong.py; pages/5_Helper_Cai_Tien.py','Partially reproduced','Dữ liệu trace đã lưu và thước đo số','Thiếu dấu hiệu âm thanh và cảm giác lạnh'),
    ('Figure 5',7,'Cây kiểm tra theo câu trả lời người dùng','src/helper_tool_fig5.py; pages/4_Helper_Tool_Fig5.py','Partially reproduced','Tái dựng logic, không phải mã/ảnh/video gốc','Thiếu bằng chứng tình huống S01–S08 để chạy replay'),
    ('Figure 6',10,'Nhận biết, chẩn đoán Helper và hành động thực tế theo hộ','src/phan_tich_khao_sat.py; src/final_evaluation.py','Partially reproduced','Biểu đồ C1/C2/C3 độc lập, C2 là người trả lời','Không có khảo sát sau hỗ trợ; C3 chỉ là lựa chọn'),
    ('Figure 7',12,'Timeline timestamp tấn công, reset, nhập nhiệt, Helper','results/statistics/survey_audit.json','Not reproducible','Chỉ xuất bản đồ đáp án theo S01–S08','Không có timestamp hoặc chuỗi tương tác gắn với khảo sát'),
    ('Checkpoint + giá đối chiếu','N/A','Công cụ dựa trên bằng chứng và khôi phục có kiểm chứng','src/helper_tool_cai_tien.py; src/danh_gia_helper_cai_tien.py','Proposed improvement','Tự động hóa kiểm tra, giữ sở thích qua checkpoint','Nguồn tin cậy giả định, chưa có bằng chứng hiệu quả người dùng'),
    ('Hiệu quả người dùng A/B','N/A','Hai giao diện trên cùng dữ liệu, phân ngẫu nhiên','src/ab_study.py; pages/6_Thu_Nghiem_AB.py','Not implemented','Đã có hệ thống thu thập, chưa có dữ liệu nghiên cứu','Không ước lượng hiệu ứng khi chưa có phiên Research'),
    ]
    frame=pd.DataFrame(rows,columns=['Thành phần bài báo','Trang','Nội dung','File code tương ứng','Mức độ tái hiện','Điểm khác biệt','Hạn chế'])
    write('PAPER_MAPPING.md','# Đối chiếu bài báo gốc\n\nĐã đọc 19 trang của baibaogoc.pdf, năm bảng và bảy hình. Trang bên dưới là số trang in trong PDF người dùng cung cấp.\n\n'+md_table(frame)+'\n\nReproduced = tái hiện đầy đủ phạm vi định nghĩa. Không gán mức này cho nghiên cứu hộ gia đình vì thiếu mã, dữ liệu và thiết bị gốc. Partially reproduced = một phần cơ chế/giao diện. Proposed improvement = đóng góp đề xuất của nhóm. Not reproducible = thiếu dữ liệu. Not implemented = chưa thực hiện phép nghiên cứu/đo lường.\n\nBài báo không công bố prior covariance, noise variance, hệ số slope hoặc các ngưỡng chuẩn hóa gauge đủ để lấy nguyên xi. Nhiệt độ mặc định 22°C có trong mục 3.1, nhưng code đặt 22°C tại giá tham chiếu là quy ước của nhóm, khác y-intercept khi giá bằng 0.\n\nDOI: https://doi.org/10.1016/j.cose.2024.104112. Mục Data availability (tr.17) nêu tác giả không được phép chia sẻ dữ liệu.')
    frame.to_csv(TAB/'12_paper_comparison.csv',index=False,encoding='utf-8-sig')
    return frame


def review():
    descriptions={
    'mo_hinh_bayesian_squid.py':'Thí nghiệm minh họa BLR một ngày và bốn thao tác mô phỏng; xuất CSV/PNG qua main.',
    'bayesian_model.py':'Hạt nhân toán học thuần: posterior liên hợp, predictive/credible intervals, đổi hệ tọa độ mean và covariance.',
    'quan_ly_5_che_do_suoi.py':'Năm tập quan sát độc lập, lịch 7×48 UTC, cập nhật/reset riêng profile và vùng lưu tùy chọn.',
    'helper_tool_fig5.py':'Cây câu hỏi Fig5, chỉ nhận câu trả lời boolean, không dùng nhãn đáp án.',
    'helper_tool_cai_tien.py':'Đối chiếu giá, checkpoint, log và điều kiện liên tiếp để đưa nghi vấn, hướng xử lý.',
    'danh_gia_helper_cai_tien.py':'Bộ benchmark đã có: nhiệt độ tổng hợp, kiểm tra causal recovery và ablation trên cùng seed/ngày.',
    'phan_tich_khao_sat.py':'Kiểm tra schema, chấm C1/C2/C3, đối soát bảng cũ, replay Helper khi có bằng chứng có nguồn.',
    'evaluation_metrics.py':'Chỉ số với mẫu số rõ, Wilson, bootstrap người tham gia, so sánh ablation theo cặp seed.',
    'final_evaluation.py':'Đọc kết quả lưu, EDA, khảo sát, CI, confusion matrices, tái chạy kiểm chứng các cấu hình cũ.',
    'eda.py':'Audit raw/processed, kiểm tra lưới UTC, giá âm/ngoại lai, xuất mười hình 300 DPI.',
    'ab_study.py':'Phân nhóm, schema v2, chấm độc lập, xác thực phiên và ghi độc quyền vào vùng Demo/Research.',
    'tong_hop_thu_nghiem_ab.py':'Tách v1/v2, chỉ tổng hợp phiên người thật hoàn chỉnh; v2 dùng bootstrap theo người.',
    'ui_common.py':'Chế độ làm việc, vùng ghi theo phiên và chặn trang có đáp án khi A/B đang diễn ra.',
    'mo_phong_nguoi_dung_squid.py':'Tác nhân với xác suất hành vi giả định; không phải khảo sát hoặc bằng chứng cải thiện con người.',
    'tan_cong_a1.py':'Mô phỏng offline A1 có dấu vết, giữ nguyên cơ chế cũ.',
    'tan_cong_a2.py':'Mô phỏng offline A2 ẩn đầu vào giả, giữ quyết định AI.',
    'tan_cong_a3.py':'Mô phỏng sai giá năm giờ, không cập nhật tham số AI.',
    'tan_cong_theo_profile.py':'Tích hợp ba tình huống đã có với lịch năm profile; không mở rộng khả năng tấn công.',
    'kiem_tra_khoi_phuc.py':'Reset về prior hoặc Manual, có thể khác mô hình sạch đã học.',
    'kiem_thu_tich_hop.py':'Assertions trên tệp kết quả tích hợp đã lưu.',
    've_bieu_do_ket_qua.py':'Đọc per-step CSV để tính MAE và vẽ, đã bỏ số MAE viết cố định.',
    've_hinh7_khao_sat.py':'Biểu đồ đáp án chồng của nhóm; tên lịch sử Hình 7 không đồng nghĩa timeline Figure 7 bài gốc.',
    'xu_ly_du_lieu_gia_dien.py':'Script xử lý legacy lọc năm UTC, loại thiếu/trùng, in checksum. Không tự chạy khi import sau chỉnh sửa.',
    'research_sources.py':'Chụp metadata Crossref 12 DOI và xuất Markdown/BibTeX/CSV. Chỉ --refresh truy cập mạng thư mục tham khảo.',
    'final_reporting.py':'Sinh báo cáo, mapping và danh mục xuất bản từ kết quả đã xác minh.'}
    inventory=[]
    for p in sorted((ROOT/'src').glob('*.py')):
        tree=ast.parse(p.read_text(encoding='utf-8'))
        names=[n.name for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))]
        inventory.append({'Module':p.name,'Chức năng':descriptions.get(p.name,'Đóng gói và xuất sản phẩm cuối kỳ.'),'API chính':', '.join(names)})
    text='''# Kiểm tra mã nguồn

## Phạm vi đã đọc và sao lưu

Đã đọc toàn bộ app.py, các module src, bảy trang Streamlit gốc, tám tệp kiểm thử gốc, script tạo hình trong results và tài liệu hiện có trước khi sửa. Bản gốc nằm ở backups/GK_ATBMHT_ORIGINAL_20261214.zip với manifest SHA-256. Đã đọc toàn bộ PDF 19 trang và 19 slide CK_Squid_DOI.pptx. Các CSV lưu được đọc toàn bộ để kiểm kê schema, missing và đơn vị phân tích.

## Kiến trúc

Streamlit gọi các module Bayesian, profile, Helper và thu thập khảo sát. Giá điện từ data/raw được lọc thành data/processed. Kết quả mô phỏng cũ trong results được giữ nguyên làm đầu vào phân tích. final_evaluation ghi bảng/hình/thống kê mới; final_reporting ghi tài liệu có nguồn. Mỗi giao diện ghi thử vào results/demo hoặc vùng research mới, không sửa CSV khảo sát gốc. Bộ A/B v2 có thư mục riêng và schema thống nhất.

## Module

'''+md_table(pd.DataFrame(inventory))+'''

## Phân biệt phần tái hiện và đóng góp nhóm

Năm profile, học BLR theo giá/nhiệt độ, XAI tuyến tính, reset, Manual và cây Fig5 là tái hiện một phần. Checkpoint, giá đối chiếu, giải thích bằng chứng và kiểm tra phục hồi theo thời gian là đề xuất của nhóm. Khảo sát 19 người của nhóm khác 10 hộ/18 người trong bài. Benchmark kỹ thuật và tác nhân giả lập là hai loại mô phỏng riêng, không phải kết quả người dùng.

## Lỗi và sửa chữa

| Ưu tiên | Phát hiện | Cách xử lý và phạm vi |
|---|---|---|
| P0 | ve_bieu_do_ket_qua.py hardcode ba MAE | Đọc lại per-timestep CSV để tính và vẽ |
| P0 | Khảo sát ép 19 người | Mặc định suy số người từ dữ liệu; vẫn yêu cầu mỗi người đủ S01–S08; test thêm người thứ 20 |
| P0 | Demo sửa trạng thái/kết quả chung | Vùng ghi riêng theo phiên; trang profile không xuất dự đoán chỉ vì rerun |
| P0 | A/B có recommendation nhưng B thiếu mô tả hành động rõ | Hiển thị hành động, lưu diagnosis/action và lựa chọn người dùng thành các cột riêng |
| P0 | Người tham gia có thể chuyển trang thấy đáp án | Guard trên các trang kết quả khi ab_active và ẩn navigation tại A/B. Đây là kiểm soát trong cùng phiên, không phải ranh giới xác thực server |
| P1 | Không có CI phù hợp dữ liệu lặp | Bootstrap cụm người 10.000 lần; ablation resample theo seed giữ các case trong cùng seed |
| P1 | Các mốc bất thường cách xa nhau vẫn có thể được coi liên tiếp | Yêu cầu khoảng cách 30 phút trong helper cải tiến |
| P1 | prior/observations không kiểm tra NaN/Infinity | Hạt nhân BLR kiểm tra giá trị hữu hạn và covariance SPD |
| P1 | Import script mô hình/tiền xử lý có thể ghi tệp | Đưa phần xuất vào main, import không tái tạo kết quả |
| P1 | Chỉnh lịch 6.1h bị làm tròn lặng lẽ | Từ chối giờ không nằm trên lưới 30 phút |
| P1 | Phiên A/B chưa kiểm tra thời gian âm, điểm bị sửa | Schema v2 kiểm tra provenance, tính lại điểm, timestamp và ghi exclusive |
| P2 | API use_container_width đã cũ | Chuyển các trang đã sửa sang width='stretch' |

## Nguy cơ sai lệch và phần còn thiếu

1. Bộ 5 seed legacy dùng mô hình sau đầu độc để suy ngược cả ngày. Giữ dữ liệu lịch sử, chỉ báo như thí nghiệm trạng thái cuối, không dùng làm ước lượng causal theo thời gian. A3 là cùng một điều kiện lặp năm lần, SD=0 không chứng minh ổn định ngoài mẫu.
2. Tác nhân mô phỏng có xác suất chú ý/chẩn đoán/hành động giả định, không được tinh chỉnh để khớp tỷ lệ bài. Bản cũ ở mo_phong_nguoi_dung không có đầy đủ mã sinh tương ứng, chỉ kiểm tra lại tổng hợp.
3. N_CHANGE là đổi sở thích hợp lệ và có báo nhầm. Thiếu checkpoint/nguồn giá và đầu độc nhẹ chưa được phát hiện; cần báo cả các trường hợp này.
4. Bộ benchmark dùng checkpoint/giá đối chiếu được giả định tin cậy. Chưa có chữ ký hoặc kho chống sửa. Seed/ngày là đơn vị sinh mẫu, vẫn chia sẻ một chuỗi giá lịch sử và cơ chế sinh.
5. 'uncertain' trong CSV benchmark nghĩa là có ít nhất một mốc chưa rõ trong ngày, không phải tỷ lệ bỏ phiếu cuối. Không lấy 1−uncertain làm coverage. Coverage binary báo cáo theo sự kiện có/không có cờ, không có nghĩa hệ thống chắc chắn kết luận bình thường.
6. Không có dữ liệu người tham gia A/B Research được xác minh. Các CSV thử giao diện cũ không tự được coi là khảo sát chính thức.
7. S01–S08 thiếu bằng chứng relay/app/log/giá có nguồn để chạy cây Fig5; giữ NOT_EVALUABLE. Các trace khác không có khóa liên kết nguồn nên không thay thế.
8. Khảo sát gốc không chứa timestamp tương tác, reset hoặc thực thi hành động; không dựng timeline giả. Bản đồ đáp án theo tình huống được ghi nhãn riêng.
9. Nguồn tải CSV giá chưa có URL/ngày tải trong dự án. Đã xác nhận raw→processed khớp và hash; không tuyên bố đã chứng thực chuỗi cung cấp dữ liệu.

## Công việc còn lại theo ưu tiên nghiên cứu

P0: điền bằng chứng tình huống với nguồn độc lập; thu phiên A/B thật sau khi đóng băng protocol và tuyển người. P1: thiết kế cỡ mẫu, cân bằng thứ tự, đánh giá chi phí báo nhầm và hành động thực thi. P2: nghiên cứu calibration 99% trên dữ liệu tương lai độc lập, giao diện phổ thông ít thuật ngữ hơn, xác thực kho checkpoint. Những việc này cần dữ liệu mới, không được suy ra từ benchmark hiện có.
'''
    write('CODE_REVIEW.md',text)


def diagrams():
    fig,ax=plt.subplots(figsize=(13,6));ax.set(xlim=(0,13),ylim=(0,6));ax.axis('off')
    boxes=[(.3,3.8,3,1.2,'Giá điện lưu trữ\nRaw → processed, UTC'),(4.6,3.8,3,1.2,'BLR năm profile\nLịch và sở thích mô phỏng'),(8.9,3.8,3,1.2,'Streamlit và XAI\nĐồ thị, hệ số, bất định'),(2.4,1,3.5,1.3,'Helper Fig5\nCâu trả lời có nguồn'),(7.1,1,3.5,1.3,'Helper cải tiến\nCheckpoint + đối chiếu giá')]
    for x,y,w,h,text in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.1',facecolor='#e7f1f5',edgecolor='#177d8d'));ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=13)
    for a,b in [((3.4,4.4),(4.5,4.4)),((7.7,4.4),(8.8,4.4)),((10.4,3.7),(8.8,2.4)),((5.9,3.7),(4.2,2.4))]:ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'->','color':'#174660','lw':2})
    ax.set_title('Kiến trúc phần mềm theo code hiện có, toàn bộ thử nghiệm offline',fontsize=16)
    fig.tight_layout();fig.savefig(FIG/'01_architecture.png',dpi=300);plt.close(fig)
    params=pd.read_csv(TAB/'03_bayesian_parameters.csv').iloc[0]
    x=np.array([0,params.price_ref,30]);y=params.theta0+params.theta1*(x-params.price_ref)
    fig,ax=plt.subplots(figsize=(11,6));ax.plot(x,y,lw=2,color='#177d8d');ax.scatter(x[:2],y[:2],s=60,color='#cd7048')
    for xx,yy,label in [(0,y[0],f'Giá = 0: β₀ = {y[0]:.2f}°C'),(x[1],y[1],f'Giá tham chiếu: θ₀ = {y[1]:.2f}°C')]:ax.annotate(label,(xx,yy),xytext=(12,20 if xx==0 else -35),textcoords='offset points',fontsize=12)
    ax.set(xlabel='Giá (pence/kWh)',ylabel='Nhiệt độ mục tiêu AI (°C)',title='XAI: phân biệt hệ số chặn và nhiệt độ tại giá tham chiếu')
    ax.text(.03,.05,f'Độ dốc θ₁ = {params.theta1:+.4f} °C/(pence/kWh). Trạng thái mô phỏng Profile_1.',transform=ax.transAxes)
    fig.tight_layout();fig.savefig(FIG/'07_xai.png',dpi=300);plt.close(fig)


def exhibit_catalog():
    rows=[]
    for p in sorted(FIG.glob('*.png'))+sorted(TAB.glob('*.csv')):
        name=p.name
        is_survey='survey' in name or name.startswith('06_survey')
        is_eda=any(k in name for k in ['price','eda','bayesian','uncertainty','five_profiles','03_bayesian','02_dataset','07_xai'])
        source='results/khao_sat/khao_sat_goc_an_danh.csv' if is_survey else 'data/processed/octopus_london_2019.csv; results/trang_thai_5_profile.json' if is_eda else 'results/helper_cai_tien/tung_luot.csv'
        n=152 if is_survey else 17520 if is_eda else 1700
        generator='src/final_evaluation.py' if not is_eda else 'src/eda.py'
        if name.startswith(('01_related','12_paper')):source='docs/sources/crossref_metadata.json; baibaogoc.pdf';n=12;generator='src/research_sources.py' if name.startswith('01') else 'src/final_reporting.py'
        if name.startswith(('01_arch','07_xai')):generator='src/final_reporting.py'
        rows.append(dict(file=p.relative_to(ROOT).as_posix(),title=p.stem.replace('_',' '),unit='Xem tiêu đề trục/cột: %, °C, pence/kWh hoặc số lượt',source=source,generator=generator,n=n,n_note='n là quy mô nguồn; mẫu số cụ thể ghi trong bảng/chú thích từng hình',note='Tính từ dữ liệu lưu, không hardcode tỷ lệ.',interpretation='Chỉ mô tả phạm vi dữ liệu này; chưa chứng minh hiệu quả người dùng của Helper cải tiến.',limitations='Phản hồi lặp theo người hoặc các cấu hình ghép seed, không xem mọi dòng là độc lập.'))
    pd.DataFrame(rows).to_csv(STAT/'exhibit_catalog.csv',index=False,encoding='utf-8-sig')
    for row in rows:
        (ROOT/row['file']).with_suffix('.metadata.json').write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf-8')
    write('EXHIBITS.md','# Danh mục bảng và hình\n\n'+md_table(pd.DataFrame(rows)))


def protocols():
    write('RESEARCH_GAP.md','''# Khoảng trống và đóng góp

Nghiên cứu gốc (mục 7.2–7.4) chỉ ra khó khăn khi hiểu hành vi AI bình thường, thiếu mốc giá và xu hướng áp dụng reset cho nhiều nguyên nhân. Cải tiến của nhóm là đối chiếu dự đoán checkpoint và nguồn giá lưu riêng, giải thích bằng chứng và tính lại nhiệt độ sau xử lý theo thời gian.

Đây là đề xuất kỹ thuật đã đánh giá trong mô phỏng. Hai câu hỏi nghiên cứu còn mở: (1) giải thích bằng chứng có giúp người dùng chọn hành động phù hợp hơn cây Fig5 không, (2) cảnh báo nhầm có làm tăng reset sai, thời gian và mất sở thích không. Bộ A/B thu thập câu trả lời để kiểm tra chúng, chưa có kết quả nghiên cứu thật.

Đánh giá hiện có bổ sung chín kịch bản và ablation giữ cặp seed. Mức 100% trên A1/A2 chỉ phản ánh điều kiện sinh mẫu. 25% báo nhầm N_CHANGE và 0% phát hiện S_SUBTLE là giới hạn đáng chú ý. Không so sánh trực tiếp 100% thuật toán với 45% chẩn đoán Helper trong nghiên cứu hộ gia đình.

Các điểm mở trong RELATED_WORK.md chủ yếu là nhận xét của nhóm về phạm vi áp dụng. Không đồng nhất chúng với hạn chế mà tác giả các công trình tự công bố. Không gán xếp hạng tạp chí khi chưa xác minh nguồn/năm/ngành.
''')
    write('AB_PROTOCOL.md','''# Protocol pilot A/B v2

Mục tiêu: so sánh hai giao diện hỗ trợ trên cùng sáu tình huống đã lưu ở asset_seed=1000. A (standard) dùng cây Fig5; B (assisted) dùng kiểm tra bằng chứng tự động. Đây là phép so sánh một gói giao diện/thông tin hỗ trợ, không tách riêng tác động của màu sắc hoặc một câu giải thích.

Phân ngẫu nhiên ở cấp người bằng SystemRandom/secrets, không dựa vào đáp án. Trật tự sáu tình huống được xáo trong từng phiên. Cùng mã người chỉ có một phiên hoàn chỉnh trong phân tích. Cỡ mẫu chưa được xác định bằng power analysis, vì vậy kết quả tương lai phải được xem là pilot cho đến khi có protocol/cỡ mẫu phù hợp.

Trước tham gia, đọc mô tả lưu câu trả lời, mã ngẫu nhiên và thời gian, không nhập thông tin cá nhân. Đóng băng phiên bản nghiên cứu trước tuyển người. Chọn Research để ghi results/thu_nghiem_ab_v2; Demo ghi results/demo/thu_nghiem_ab_v2. Không chuyển phiên Demo thành Research. Trang Demo và Research dùng cùng asset, khác vùng lưu và provenance.

Trong phiên ẩn mã tình huống/nhãn chuẩn và các cột chấm, giữ recommendation là nhận định có thể sai của công cụ. Người dùng có thể gửi khi chưa hoàn tất cây; helper_completed ghi riêng để không đánh đồng chưa dùng với dùng sai. Ghi recommended_diagnosis, recommended_action, user_detection, user_diagnosis và user_action riêng. Chỉ lưu CSV nghiên cứu khi đủ sáu lượt, ghi exclusive không ghi đè. Rerun giữ bộ phân nhóm, thứ tự, câu trả lời và đồng hồ trong session_state.

Guard chặn xem đáp án ở các trang khác trong cùng phiên trình duyệt. Không có xác thực hay cơ chế ngăn người dùng mở trình duyệt mới để xem kết quả. Khi khảo sát chính thức cần điều phối ở một phiên riêng hoặc tách triển khai ứng dụng người tham gia và nghiên cứu viên. Đây là giới hạn của ứng dụng cục bộ.

Chấm C1/C2/C3 độc lập. C1 chưa rõ, C2 unknown, C3 unknown là đáp án hợp lệ nhưng không đúng theo khóa. Thời gian là thời lượng tác vụ trên trình duyệt, bao gồm thời gian đọc và rời trang; không phải độ trễ xử lý thiết bị. Phản hồi khảo sát chỉ đo lựa chọn hành động.

Tổng hợp theo người, bootstrap người 10.000 lần; khi so sánh hai nhóm độc lập resample người riêng trong từng arm. Không ghép cặp người giữa arm. Chỉ so sánh trên phiên cùng study_version và bộ asset. Báo số người, phiên bị loại và nguyên nhân, không chọn lọc dựa trên kết quả đúng/sai.

Chưa có phiên A/B Research thật được xác minh trong dữ liệu bàn giao. Không tạo hình kết quả A/B. Dữ liệu thử giao diện tự động luôn ghi thư mục tạm QA, không vào dữ liệu nghiên cứu.
''')
    write('KICH_BAN_DEMO.md','''# Demo 5 phút

0:00–0:40: chạy run_app.bat, chọn Demo. Mở Tổng quan, giải thích giá là lưu trữ thật, nhiệt độ/hành vi do mô phỏng, không có thiết bị thật.

0:40–1:25: mở Dữ liệu và EDA. Chỉ số 17.520 phải đến từ audit, chỉ 17 giá âm năm 2019, không xóa giá âm để làm đẹp. Mở heatmap và tải một PNG 300 DPI.

1:25–2:15: mở Mô hình Bayesian, chọn Profile_1. Nhập giá bằng 0 rồi giá tham chiếu để phân biệt β₀ và θ₀. Giải thích khoảng trung bình và khoảng dự đoán có nhiễu. Mở Quản lý lịch sưởi, thêm một sở thích Demo vào Profile_2, xác nhận profile khác giữ nguyên.

2:15–3:15: mở Helper cải tiến. Chọn A3 để xem đối chiếu giá, rồi N_CHANGE để trình bày báo nhầm; chọn S_SUBTLE để nói giới hạn ngưỡng. Không sửa ngưỡng hay xác suất khi trình bày. Mở Helper Fig5 và đi một nhánh để minh họa sự khác nhau giữa câu trả lời người dùng và kiểm tra kỹ thuật.

3:15–4:10: mở Kết quả khảo sát. 19 người × 8 tình huống = 152 lượt lặp, không phải 152 người. C2 là chẩn đoán người trả lời, C3 là lựa chọn hành động. Helper khảo sát vẫn 0/8 đủ bằng chứng, accuracy N/A. Mở Kết quả thực nghiệm, tải CSV/Excel.

4:10–5:00: mở A/B ở Demo, đồng ý tham gia, quan sát nhãn chuẩn bị ẩn và hành động đề xuất được hiển thị. Nói rõ chưa có số liệu A/B thật. Nếu chưa đủ thời gian hoàn tất sáu lượt, kết thúc demo tại trang này, không chuyển sang trang đáp án trong phiên. Dữ liệu Demo tách khỏi Research.
''')


def extra_tables():
    kinds={'A0':'Bình thường','A1':'Đầu độc có log','A2':'Đầu độc ẩn log','A3':'Giá bị thay đổi','N_PRICE':'Giá tăng hợp lệ','N_CHANGE':'Đổi sở thích hợp lệ','S_NO_REFERENCE':'Thiếu giá đối chiếu','S_NO_CHECKPOINT':'Checkpoint không được duyệt','S_SUBTLE':'Đầu độc nhẹ'}
    pd.DataFrame([dict(case=k,description=v,source='Existing saved benchmark',trials=100,unit='seed/day') for k,v in kinds.items()]).to_csv(TAB/'04_scenarios.csv',index=False,encoding='utf-8-sig')
    rows=[]
    for path in sorted((ROOT/'results/helper_cai_tien').glob('trace_*.csv')):
        trace=pd.read_csv(path)
        # Full-day paired trajectory errors for illustration, not affected-window benchmark MAE.
        for col in ['attacked_output','recovered_output']:
            rows.append(dict(case=path.stem[6:],trajectory=col,window='full day, seed 1000 only',**error_metrics(trace.clean_for_scoring_only,trace[col])))
    pd.DataFrame(rows).to_csv(STAT/'trace_full_day_errors.csv',index=False,encoding='utf-8-sig')


def main():
    mapping();review();protocols();extra_tables();diagrams();exhibit_catalog()


if __name__=='__main__':main()
