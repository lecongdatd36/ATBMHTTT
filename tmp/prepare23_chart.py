from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys

from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment

v2='--v2' in sys.argv
candidate = Path(__file__).parent / ('deck23_v2/candidate.pptx' if v2 else 'deck23/candidate.pptx')
with ZipFile(candidate) as archive:
    parts = {name: archive.read(name) for name in archive.namelist()}
workbook_part = 'ppt/slides/charts/embeddings/package.xlsx'
workbook = load_workbook(BytesIO(parts[workbook_part]))
sheet = workbook.active
for row in sheet:
    for cell in row:
        if cell.value is not None:
            cell.font = Font(name='Arial', size=11)
            if isinstance(cell.value, (int, float)):
                cell.number_format = '0.00%'
for column in ('A', 'B', 'C', 'D'):
    sheet.column_dimensions[column].width = 22
sheet['A7'] = 'Source'
sheet['A8'] = ('Nhóm nghiên cứu, results/helper_v2_final/so_sanh_baseline_v2.csv. '
               'Test, cases A1/A2/A3. Series Baseline and Helper V2. '
               'Values = detected_pct_baseline / 100 and detected_pct_v2 / 100. Synthetic attacks on London 2019 tariffs.' if v2 else
               'Nhóm nghiên cứu, results/chia_tap/tong_hop_tan_cong.csv. '
               'Mode full; cases A1/A2/A3; series train, validation, test. '
               'Values = detected_pct / 100. Synthetic temperatures and attacks on London 2019 tariffs.')
for address in ('A7', 'A8'):
    sheet[address].font = Font(name='Arial', size=11, bold=address == 'A7')
sheet.merge_cells('A8:D11')
sheet['A8'].alignment = Alignment(wrap_text=True, vertical='top')
memory = BytesIO()
workbook.save(memory)
parts[workbook_part] = memory.getvalue()
with ZipFile(candidate, 'w', ZIP_DEFLATED) as archive:
    for name, payload in parts.items():
        archive.writestr(name, payload)
print('Added source and readable Arial formatting to existing embedded chart workbook.')
