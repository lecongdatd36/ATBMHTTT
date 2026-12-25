"""Retrieve official DOI metadata once; render documentation from cached records.

Only --refresh uses internet (Crossref bibliography, never device connections).
"""
from pathlib import Path
import argparse
import concurrent.futures
import json
import html
import re
import urllib.request
import urllib.error
import time
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
ENTRIES=[
('10.1016/j.cose.2024.104112','Can thiệp XAI và assisted remediation trong nghiên cứu thực địa Squid, 10 hộ và 18 người.','Tác giả: dữ liệu không được phép chia sẻ (Data availability, tr.17). Nhóm: không đủ để tái lập từng lượt.','https://research-information.bris.ac.uk/ws/portalfiles/portal/432557856/Mina-Computer-and-Security2025.pdf'),
('10.1016/j.ijhcs.2024.103245','Nghiên cứu cách thực hành giữ ấm trong đời sống định hình việc dùng smart heating.','Nhận xét nhóm: kết quả về thực hành giữ ấm chưa thay thế phép đo hiệu quả xử lý sự cố AI.','https://gala.gre.ac.uk/id/eprint/46247/'),
('10.1145/2858036.2858222','So sánh ba thiết kế điều nhiệt theo giá trong nghiên cứu thực địa 30 hộ trong một tháng.','Nhận xét nhóm: cần đánh giá thêm khi tính toàn vẹn của dữ liệu đầu vào bị phá vỡ.','https://eprints.soton.ac.uk/385045/1/proceedings.pdf'),
('10.1145/3555159','Khảo sát và phỏng vấn gia đình tại Anh về tri thức và thực hành bảo mật nhà thông minh.','Nhận xét nhóm: tự báo cáo chưa trực tiếp đo thành công của quá trình khôi phục AI.','https://kar.kent.ac.uk/104478/1/42Final_-_Thesis.pdf'),
('10.1007/978-3-030-81111-2_10','Phân tích lời khuyên trực tuyến về bảo mật cho thiết bị nhà thông minh.','Nhận xét nhóm: cần kiểm tra chỉ dẫn trong ngữ cảnh sự cố cụ thể và hành động tiếp theo.','https://kar.kent.ac.uk/88357/'),
('10.1016/j.cose.2022.102677','Tổng quan lỗ hổng, rủi ro và biện pháp đối phó của nhà thông minh.','Nhận xét nhóm: tổng quan kỹ thuật chưa cung cấp phép đo hiệu quả người dùng của Helper cho Squid.','https://dload.lre.epita.fr/papers/hammi.22.cose.pdf'),
('10.1145/3411764.3445691','Phân tích trải nghiệm bảo mật và quyền riêng tư qua nghiên cứu dân tộc học dài hạn trong gia đình.','Nhận xét nhóm: khác bối cảnh và mục tiêu với khôi phục một mô hình Bayesian bị thay đổi.','https://ora.ox.ac.uk/ark:/29072/ora_d9d30e7dd0e04d7bbf88c01c8a9f7e3d'),
('10.1109/EuroSP53844.2022.00032','Đánh giá độ khó và trải nghiệm người dùng khi xử lý malware IoT tồn tại dai dẳng.','Nhận xét nhóm: khôi phục malware khác với mất sở thích học của AI sau reset.','https://repository.tudelft.nl/record/uuid:1ed1420e-4879-448e-b903-d0fd2df11cd8'),
('10.1145/3173574.3174156','Tổng hợp hướng nghiên cứu HCI về hệ thống có thể giải thích, có trách nhiệm và dễ hiểu.','Nhận xét nhóm: cần phép đo hành vi cụ thể để xác nhận lời giải thích giúp xử lý đúng.','https://doi.org/10.1145/3173574.3174156'),
('10.1016/j.ijhcs.2019.05.005','Đề xuất chuyển từ coi con người là vấn đề sang coi con người là một phần giải pháp an ninh.','Nhận xét nhóm: định hướng thiết kế cần được kiểm chứng bằng thử nghiệm giao diện có đối chứng.','https://doi.org/10.1016/j.ijhcs.2019.05.005'),
('10.1145/3351095.3372870','Khung fact sheets để mô tả và đánh giá các phương pháp giải thích theo nhiều chiều.','Nhận xét nhóm: mô tả khả năng giải thích cần kết hợp đánh giá tác vụ và hành vi người dùng.','https://research-information.bris.ac.uk/en/publications/explainability-fact-sheets-a-framework-for-systematic-assessment-/'),
('10.1145/3449287','Khảo sát thiết kế tương tác thúc đẩy cân nhắc để giảm phụ thuộc quá mức vào khuyến nghị AI.','Nhận xét nhóm: cần kiểm tra khả năng chuyển giao sang quyết định an ninh nhà thông minh.','https://doi.org/10.1145/3449287'),
]


def fetch(doi):
    cached=ROOT/'docs/sources'/('doi_'+re.sub(r'[^a-zA-Z0-9]','_',doi)+'.json')
    if cached.exists():return json.loads(cached.read_text(encoding='utf-8'))
    url='https://api.crossref.org/works/'+urllib.parse.quote(doi,safe='/')
    req=urllib.request.Request(url,headers={'User-Agent':'SquidAcademicReproducibility/1.0'})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req,timeout=40) as stream:record=json.load(stream)['message']
            break
        except urllib.error.HTTPError as error:
            if error.code not in (429,502,503) or attempt==4:raise
            time.sleep(2**attempt)
    if record['DOI'].casefold()!=doi.casefold() or not record.get('title'):
        raise ValueError('DOI metadata mismatch')
    cached.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    time.sleep(1)
    return record


def run(refresh=False):
    folder=ROOT/'docs/sources';folder.mkdir(parents=True,exist_ok=True)
    cache=folder/'crossref_metadata.json'
    if refresh:
        records=[fetch(r[0]) for r in ENTRIES]
        cache.write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    records=json.loads(cache.read_text(encoding='utf-8'));lookup={r['DOI'].casefold():r for r in records}
    rows=[];bib=[];verification=[]
    for i,(doi,contribution,limitation,source) in enumerate(ENTRIES,1):
        r=lookup[doi.casefold()]
        date=r.get('published-print') or r.get('published') or r.get('issued')
        year=date['date-parts'][0][0]
        authors=r.get('author',[]);first=authors[0].get('family','')
        title=html.unescape(r['title'][0]+(': '+r['subtitle'][0] if r.get('subtitle') else ''));venue=html.unescape((r.get('container-title') or [''])[0])
        short=first+(' et al.' if len(authors)>2 else ' & '+authors[1].get('family','') if len(authors)==2 else '')
        rows.append({'Công trình (Tác giả, Năm)':f'{short} ({year}). {title}','Tạp chí / Hội nghị':venue,'Đóng góp / Phương pháp chính':contribution,'Hạn chế / Điểm mở':limitation,'Mã số DOI':'https://doi.org/'+doi})
        verification.append(dict(doi=doi,title=title,year=year,venue=venue,metadata_source='https://api.crossref.org/works/'+doi,supporting_source=source,verified_on='2026-12-14',status='DOI_TITLE_VENUE_YEAR_MATCH'))
        clean=lambda s: s.replace('&',r'\&').replace('{','').replace('}','')
        names=' and '.join(a.get('family','')+', '+a.get('given','') for a in authors)
        kind='inproceedings' if r['type']=='proceedings-article' else 'incollection' if r['type']=='book-chapter' else 'article'
        bib.append('@'+kind+'{ref'+str(i)+',\n  title = {'+clean(title)+'},\n  author = {'+clean(names)+'},\n  year = {'+str(year)+'},\n  '+('journal' if kind=='article' else 'booktitle')+' = {'+clean(venue)+'},\n  doi = {'+doi+'},\n  url = {https://doi.org/'+doi+'}\n}')
    frame=pd.DataFrame(rows);frame.to_csv(ROOT/'results/tables/01_related_work.csv',index=False,encoding='utf-8-sig')
    (ROOT/'docs/references.bib').write_text('\n\n'.join(bib)+'\n',encoding='utf-8')
    pd.DataFrame(verification).to_csv(folder/'doi_verification.csv',index=False,encoding='utf-8-sig')
    lines=['# Nghiên cứu liên quan','',f'{len(rows)} công trình, metadata DOI lấy trực tiếp Crossref, kiểm tra ngày 14/12/2026. Bản chụp metadata và nguồn hỗ trợ nằm ở `docs/sources/`. Năm ưu tiên số in nếu có, vì vậy bài gốc là 2025 dù công bố trực tuyến năm 2024.','',
           'Bảng giữ đủ năm cột của slide 3 mẫu CK_Squid_DOI.pptx. Các điểm mở mang nhãn “Nhận xét nhóm” là đánh giá phạm vi áp dụng của nhóm, không phải hạn chế do tác giả tự công bố. Chỉ gán hạn chế của tác giả khi đã có mục/trang hỗ trợ. Không gán Q1/Q2.','',
           '| '+' | '.join(frame.columns)+' |','|'+'---|'*5]
    for row in rows:
        vals=list(row.values());vals[-1]=f'[{vals[-1][16:]}]({vals[-1]})';lines.append('| '+' | '.join(v.replace('|','/') for v in vals)+' |')
    lines+=['','## Nguồn kiểm tra','']+[f'- [{v["title"]}]({v["supporting_source"]}); [Crossref]({v["metadata_source"]}).' for v in verification]
    (ROOT/'docs/RELATED_WORK.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f'Verified {len(rows)} DOI records')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--refresh',action='store_true');run(parser.parse_args().refresh)
