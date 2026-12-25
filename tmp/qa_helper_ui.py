from pathlib import Path
from streamlit.testing.v1 import AppTest

root = Path(__file__).resolve().parents[1]
at = AppTest.from_file(str(root / 'pages/5_Helper_Cai_Tien.py'), default_timeout=30).run()
assert not at.exception, at.exception
for kind in ['A0','A1','A2','A3','N_PRICE','N_CHANGE','S_NO_REFERENCE','S_NO_CHECKPOINT','S_SUBTLE']:
    at.selectbox[0].select(kind).run()
    assert not at.exception, (kind, at.exception)
print('PASS: evidence/results page, all nine cases')

pilot = AppTest.from_file(str(root / 'pages/6_Thu_Nghiem_AB.py'), default_timeout=30).run()
assert not pilot.exception, pilot.exception
pilot.button[0].click().run()
assert not pilot.exception, pilot.exception
pilot.session_state['ab_arm'] = 'standard'
pilot.run()
assert not pilot.exception, pilot.exception
assert any('Kết quả kiểm tra' == r.label for r in pilot.radio)
pilot.session_state['ab_arm'] = 'assisted'
pilot.run()
assert not pilot.exception, pilot.exception
next(r for r in pilot.radio if r.label.startswith('Bạn có')).set_value('Có')
pilot.selectbox[0].select('A1')
pilot.selectbox[1].select('restore_profile')
next(b for b in pilot.button if b.label.startswith('Gửi câu')).click().run()
assert not pilot.exception, pilot.exception
assert pilot.session_state['ab_index'] == 1
assert len(pilot.session_state['ab_rows']) == 1
# Do not complete/save synthetic QA responses into the human-study folder.
assert not (root / 'results/thu_nghiem_ab' / f"{pilot.session_state['ab_id']}.csv").exists()
print('PASS: pilot consent, both interfaces, answer recording; no fake human file saved')
