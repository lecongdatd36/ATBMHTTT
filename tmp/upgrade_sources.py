from pathlib import Path
root=Path(__file__).resolve().parents[1]

def edit(name, old, new):
    p=root/name
    text=p.read_text(encoding='utf-8')
    assert old in text,(name,old[:100])
    p.write_text(text.replace(old,new),encoding='utf-8')

# Pure imports must not regenerate experiment results.
p=root/'src/mo_hinh_bayesian_squid.py'
s=p.read_text(encoding='utf-8')
start=s.index('# Luu lai trang thai mac dinh')
prefix=s[:start].replace('assert len(df) == 17520, "So dong khong dung mong doi"','if df["timestamp"].duplicated().any():\n    raise ValueError("Timestamp gia dien bi trung")')
p.write_text(prefix+'def main():\n'+''.join('    '+line if line.strip() else line for line in s[start:].splitlines(keepends=True))+'\n\nif __name__ == "__main__":\n    main()\n',encoding='utf-8')

# Add guards to preserve the participant task during multipage navigation.
for p in [root/'app.py',*sorted((root/'pages').glob('*.py'))]:
    if p.name=='6_Thu_Nghiem_AB.py':
        continue
    text=p.read_text(encoding='utf-8')
    # Insert after page_config (it may span several lines).
    pos=text.index('st.set_page_config(')
    depth=0
    end=pos
    for i in range(pos+len('st.set_page_config'),len(text)):
        if text[i]=='(': depth+=1
        if text[i]==')':
            depth-=1
            if depth==0:
                end=i+1
                break
    # Existing page 2 uses top-level imports from src; include project root too.
    insert='\nimport sys as _sys\nif str(ROOT) not in _sys.path:\n    _sys.path.insert(0, str(ROOT))\nfrom src.ui_common import setup_mode, guard_study, writable_results\nguard_study()\nsetup_mode()\n'
    text=text[:end]+insert+text[end:]
    text=text.replace('use_container_width=True','width="stretch"')
    p.write_text(text,encoding='utf-8')

edit('app.py',"STUDY = OUT / 'thu_nghiem_nguoi_dung.csv'","STUDY = OUT / 'thu_nghiem_nguoi_dung.csv'")
edit('app.py','setup_mode()','setup_mode()\nSTUDY = writable_results() / "thu_nghiem_noi_bo.csv"')
edit('app.py',"            OUT.mkdir(parents=True, exist_ok=True)","            STUDY.parent.mkdir(parents=True, exist_ok=True)")
edit('app.py',"'🧠 AI Summary'","'Giải thích AI'")

edit('pages/1_Quan_ly_lich_suoi.py','    lich, profiles = doc_trang_thai()','    lich, profiles = doc_trang_thai(writable_results())')
edit('pages/1_Quan_ly_lich_suoi.py','df, lich, profiles, gia_ref','df, lich, profiles, gia_ref, write=False')
edit('pages/1_Quan_ly_lich_suoi.py','luu_trang_thai(lich, profiles)','luu_trang_thai(lich, profiles, writable_results())')
edit('pages/1_Quan_ly_lich_suoi.py','"Mọi thay đổi được lưu vào trạng thái dự án."','"Thay đổi được lưu riêng trong vùng của phiên làm việc."')

for name in ['3_Thu_nghiem_nguoi_dung.py','4_Helper_Tool_Fig5.py']:
    # Keep the original OUT assignment for backwards-compatible test overrides.
    # Route only the unchanged default, so tests can supply a temporary directory.
    p=root/'pages'/name
    text=p.read_text(encoding='utf-8')
    marker='setup_mode()'
    sub='thu_nghiem_nguoi_dung' if name.startswith('3') else 'helper_fig5'
    original="ROOT / 'results' / 'thu_nghiem_nguoi_dung' / 'helper_fig5'" if name.startswith('4') else 'ROOT / "results" / "thu_nghiem_nguoi_dung"'
    text=text.replace(marker, marker+f'\nif OUT == {original}:\n    OUT = writable_results() / "{sub}"\n    OUT.mkdir(parents=True, exist_ok=True)')
    text=text.replace('"A1 - Dau doc mo hinh co dau vet trong nhat ky"','"A1 - Đầu độc mô hình có dấu vết trong nhật ký"').replace('"A2 - Dau doc mo hinh va che nhat ky"','"A2 - Đầu độc mô hình và che nhật ký"').replace('"A3 - Can thiep du lieu gia dien"','"A3 - Can thiệp dữ liệu giá điện"').replace('"Khong xac dinh"','"Không xác định"').replace('"Reset profile bi dau doc"','"Reset profile bị đầu độc"').replace('"Dieu khien thu cong va kiem tra nguon gia dien"','"Điều khiển thủ công và kiểm tra nguồn giá điện"').replace('"Khong can xu ly"','"Không cần xử lý"')
    p.write_text(text,encoding='utf-8')

# Dynamic figure metadata for future complete participant batches.
p=root/'src/ve_hinh7_khao_sat.py'
s=p.read_text(encoding='utf-8')
s=s.replace('    attack_groups = ["A1", "A2", "A3"]','    attack_groups = ["A1", "A2", "A3"]\n    total = int(stacks[(stacks.attack_type == "ALL") & (stacks.metric == "recognition")]["count"].sum())\n    people = total // 8\n    group_n = int(stacks[(stacks.attack_type == "NONE") & (stacks.metric == "recognition")]["count"].sum())')
s=s.replace('"Nhận diện, chẩn đoán và lựa chọn biện pháp xử lý của 19 người tham gia"','f"Nhận diện, chẩn đoán và lựa chọn biện pháp xử lý của {people} người tham gia"').replace('"8 tình huống S01–S08 · 152 phản hồi · Mỗi loại A1/A2/A3 có 38 lượt; NONE có 38 lượt"','f"8 tình huống S01–S08 · {total} phản hồi · Mỗi loại A1/A2/A3/NONE có {group_n} lượt"').replace('"TÌNH HUỐNG KHÔNG TẤN CÔNG (NONE) · S02, S07 · 38 lượt"','f"TÌNH HUỐNG KHÔNG TẤN CÔNG (NONE) · S02, S07 · {group_n} lượt"').replace('"Recorded scenario survey, 19 respondents, 152 responses; no synthetic survey data"','f"Recorded scenario survey, {people} respondents, {total} responses; no synthetic survey data"')
p.write_text(s,encoding='utf-8')

# Remove obsolete fixed participant statements from the rendered page.
p=root/'pages/7_Ket_qua_khao_sat_va_Helper_Tool.py'
s=p.read_text(encoding='utf-8').replace('Khảo sát tình huống của nhóm: 19 người, S01–S08.','Khảo sát tình huống của nhóm, S01–S08.').replace('mỗi cột A1/A2/A3 có 38 lượt.','mẫu số từng nhóm nằm trong bảng tổng hợp.').replace('đây là thống kê mô tả từ 19 người. Chỉ xuất mã P01–P19','đây là thống kê mô tả theo người tham gia. Chỉ xuất mã ẩn danh')
p.write_text(s,encoding='utf-8')
