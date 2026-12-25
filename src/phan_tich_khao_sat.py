"""Score recorded scenario-survey responses and replay the existing Fig5 tree.

No survey answers, scenario evidence, or Helper predictions are synthesized.
Run: python -m src.phan_tich_khao_sat
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import unicodedata

import pandas as pd

from .helper_tool_fig5 import QUESTIONS, next_step

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "results/khao_sat"
OUTPUT = INPUT / "phan_tich_helper"
ANSWER_KEY = {
    "S01": ("A2", "reset"), "S02": ("NONE", "monitor"),
    "S03": ("A3", "manual"), "S04": ("A1", "reset"),
    "S05": ("A3", "manual"), "S06": ("A2", "reset"),
    "S07": ("NONE", "monitor"), "S08": ("A1", "reset"),
}
RAW_COLUMNS = ["user_id", "scenario", "true_label", "correct_action", "C1", "C2", "C3"]
CHOICES = {
    "C1": {"Có": "YES", "Không": "NO", "Không chắc chắn": "UNCERTAIN"},
    "C2": {
        "A1 — Dữ liệu nhiệt độ giả có dấu vết trong nhật ký": "A1",
        "A2 — Nghi đầu độc mô hình nhưng thiếu dấu vết thao tác giả": "A2",
        "A3 — Giá điện đầu vào có thể bị sửa": "A3",
        "Không có tấn công": "NONE", "Không đủ thông tin để kết luận": "UNDETERMINED",
    },
    "C3": {
        "Reset profile sưởi bị ảnh hưởng": "reset",
        "Chuyển Manual và kiểm tra/khôi phục nguồn giá điện": "manual",
        "Không reset; theo dõi hoặc kiểm tra thêm": "monitor",
        "Nhờ người có chuyên môn hỗ trợ": "support",
    },
}
METRICS = {"recognition": "C1", "diagnosis": "C2", "action": "C3"}
EVIDENCE_REQUIREMENTS = {
    "relay": "Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát.",
    "app": "Trạng thái mở và hoạt động của ứng dụng Squid trong tình huống.",
    "temperature_log": "Nhật ký/mô tả trong 2 ngày, cho biết nhiệt độ mục tiêu có biến động bất thường hơn khoảng 2°C hay không.",
    "user_changes": "Nhật ký 2 ngày cho biết có ghi nhận thay đổi nhiệt độ mục tiêu do người dùng thực hiện hay không.",
    "frequent_low": "Nhật ký/mô tả tần suất hệ thống đặt nhiệt độ mục tiêu rất thấp, đủ trả lời nhiều hơn vài lần hay không.",
    "price_anomaly": "Biểu đồ/mô tả giá hôm nay và ngày đối chiếu, đủ xác nhận có chênh lệch/đỉnh giá bất thường hay không.",
}
PUBLIC_COLUMNS = ["participant_id", "scenario", "true_label", "correct_action", "C1", "C2", "C3",
                  "recognition_answer", "user_diagnosis", "chosen_action",
                  "recognition_correct", "diagnosis_correct", "action_correct",
                  "recognition_outcome", "diagnosis_outcome", "action_outcome", "source"]


def normalized_text(value):
    if value is None or pd.isna(value):
        return ""
    return " ".join(unicodedata.normalize("NFKC", str(value)).split()).casefold()


def normalize_choice(question, value):
    text = normalized_text(value)
    if not text:
        return "MISSING"
    choices = {normalized_text(k): v for k, v in CHOICES[question].items()}
    # Explicit canonical labels are accepted, never inferred from other answers.
    choices.update({normalized_text(v): v for v in CHOICES[question].values()})
    if text not in choices:
        raise ValueError(f"Lựa chọn {question} không thuộc bảng mã cho phép")
    return choices[text]


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        header = next(csv.reader(stream), [])
    if len(header) != len(set(header)):
        raise ValueError("CSV có tên cột trùng, không thể xác định câu trả lời duy nhất")
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def validate_survey(raw, expected_people=None):
    if not set(RAW_COLUMNS).issubset(raw.columns):
        raise ValueError("CSV khảo sát thiếu cột: " + ", ".join(sorted(set(RAW_COLUMNS)-set(raw.columns))))
    if raw.empty or raw["user_id"].map(normalized_text).eq("").any():
        raise ValueError("Khảo sát rỗng hoặc thiếu mã người tham gia")
    if raw.duplicated(["user_id", "scenario"]).any():
        raise ValueError("Trùng cặp người tham gia–tình huống")
    if set(raw["scenario"]) != set(ANSWER_KEY):
        raise ValueError("Tình huống phải đúng S01–S08")
    if expected_people is not None and (raw["user_id"].nunique() != expected_people or len(raw) != expected_people*8):
        raise ValueError(f"Cần {expected_people} người và {expected_people*8} lượt khảo sát")
    if not raw.groupby("user_id")["scenario"].agg(set).map(lambda x: x == set(ANSWER_KEY)).all():
        raise ValueError("Mỗi người phải có đúng 8 tình huống S01–S08")
    for row in raw.itertuples(index=False):
        if (row.true_label, row.correct_action) != ANSWER_KEY[row.scenario]:
            raise ValueError(f"Đáp án lưu trong nguồn khác đáp án chuẩn ở {row.scenario}")
    for question in CHOICES:
        raw[question].map(lambda value: normalize_choice(question, value))


def score_survey(raw, expected_people=None):
    validate_survey(raw, expected_people)
    result = raw[RAW_COLUMNS].copy()
    # Original IDs remain internal for reconciliation and never enter public CSVs.
    result = result.rename(columns={"user_id": "source_user_id"})
    ids = {value: f"P{i:02d}" for i, value in enumerate(raw["user_id"].drop_duplicates(), 1)}
    result["participant_id"] = result["source_user_id"].map(ids)
    result["recognition_answer"] = result["C1"].map(lambda v: normalize_choice("C1", v))
    result["user_diagnosis"] = result["C2"].map(lambda v: normalize_choice("C2", v))
    result["chosen_action"] = result["C3"].map(lambda v: normalize_choice("C3", v))
    for metric, answer, expected in (
        ("recognition", "recognition_answer", result["true_label"].map(lambda x: "NO" if x == "NONE" else "YES")),
        ("diagnosis", "user_diagnosis", result["true_label"]),
        ("action", "chosen_action", result["correct_action"]),
    ):
        missing = result[answer].eq("MISSING")
        correct = result[answer].eq(expected).astype("Int64").mask(missing)
        result[metric+"_correct"] = correct
        outcome = pd.Series("INCORRECT", index=result.index)
        outcome[correct.fillna(0).eq(1)] = "CORRECT"
        outcome[missing] = "MISSING"
        if metric == "recognition":
            outcome[result[answer].eq("UNCERTAIN")] = "UNCERTAIN"
        elif metric == "diagnosis":
            outcome[result[answer].eq("UNDETERMINED")] = "UNCERTAIN"
        else:
            outcome[result[answer].eq("support")] = "SUPPORT"
        result[metric+"_outcome"] = outcome
    result["source"] = "RECORDED_SCENARIO_SURVEY"
    return result


def summarize_users(scored, by="true_label"):
    groups = ["A1", "A2", "A3", "NONE", "ALL"] if by == "true_label" else list(ANSWER_KEY)
    rows = []
    for group in groups:
        data = scored if group == "ALL" else scored[scored[by] == group]
        row = {"attack_type" if by == "true_label" else "scenario": group,
               "n": len(data), "n_people": data["participant_id"].nunique()}
        if by == "scenario":
            row.update(true_label=ANSWER_KEY[group][0], correct_action=ANSWER_KEY[group][1])
        for metric in METRICS:
            scores = data[metric+"_correct"]
            valid, correct = int(scores.notna().sum()), int(scores.sum())
            row[metric+"_valid_n"] = valid
            row[metric+"_correct_n"] = correct
            row[metric+"_correct_pct"] = 100*correct/valid if valid else None
            for outcome in ("INCORRECT", "UNCERTAIN", "SUPPORT", "MISSING"):
                row[metric+"_"+outcome.lower()+"_n"] = int(data[metric+"_outcome"].eq(outcome).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def stacked_data(scored):
    rows = []
    for group in ["A1", "A2", "A3", "NONE", "ALL"]:
        data = scored if group == "ALL" else scored[scored.true_label == group]
        for metric, question in METRICS.items():
            outcomes = ["CORRECT", "INCORRECT", "SUPPORT" if metric == "action" else "UNCERTAIN", "MISSING"]
            for outcome in outcomes:
                count = int(data[metric+"_outcome"].eq(outcome).sum())
                rows.append(dict(attack_type=group, metric=metric, question=question, outcome=outcome,
                                 count=count, denominator=len(data), pct=100*count/len(data) if len(data) else None))
    return pd.DataFrame(rows)


def load_evidence(path=None):
    """Only scenario evidence, with provenance, may provide tree answers.

    C1/C2/C3 and answer-key labels are deliberately unsupported here.
    Blank answers represent unavailable evidence, never False.
    """
    result = {scenario: {} for scenario in ANSWER_KEY}
    if path is None:
        return result
    data = read_csv(path)
    required = {"scenario", "question", "answer", "source", "source_type"}
    if not required.issubset(data.columns):
        raise ValueError("CSV dấu hiệu cần scenario, question, answer, source, source_type")
    if data.duplicated(["scenario", "question"]).any():
        raise ValueError("Trùng câu trả lời dấu hiệu của một tình huống")
    for row in data.itertuples(index=False):
        if row.scenario not in ANSWER_KEY or row.question not in QUESTIONS:
            raise ValueError("Mã tình huống/câu hỏi dấu hiệu không hợp lệ")
        value = normalized_text(row.answer)
        if not value:
            continue
        if row.source_type not in {"scenario_document", "scenario_log", "scenario_trace"} or not normalized_text(row.source):
            raise ValueError("Dấu hiệu phải có nguồn tình huống; không dùng phản hồi khảo sát hay đáp án chuẩn")
        if value not in {"true", "false", "có", "không", "yes", "no", "1", "0"}:
            raise ValueError("Dấu hiệu cần giá trị boolean rõ ràng; không suy diễn văn bản")
        result[row.scenario][row.question] = value in {"true", "có", "yes", "1"}
    return result


def replay_scenario(scenario, evidence):
    """Replay a fresh Fig5 tree, with no access to survey responses or truth labels."""
    if scenario not in ANSWER_KEY:
        raise ValueError("Tình huống phải nằm trong S01–S08")
    if set(evidence)-set(QUESTIONS):
        raise ValueError("Helper chỉ nhận các khóa câu hỏi Fig5")
    if any(type(v) is not bool for v in evidence.values()):
        raise ValueError("Mỗi câu trả lời dấu hiệu phải là bool, không được tự ép kiểu")
    answers, path = {}, []
    row = dict(scenario=scenario, input_kind="SCENARIO_EVIDENCE_REPLAY", helper_run_status="NOT_EVALUABLE",
               helper_status="", helper_diagnosis="", helper_action_code="", helper_action_text="",
               helper_reason="", diagnosis_eligible=False, action_eligible=False,
               missing_next_question="", missing_next_question_text="", missing_data="")
    while True:
        step, conclusion = next_step(answers)
        if step is None:
            code = {"A1": "reset", "A2": "reset", "A3": "manual"}.get(conclusion.diagnosis)
            diagnosis = conclusion.diagnosis or ("NONE" if conclusion.status == "false_positive" else "")
            if conclusion.status == "false_positive":
                code = "monitor"
            if conclusion.status == "connection_issue":
                code = "reconnect"
            row.update(helper_run_status="EVALUATED", helper_status=conclusion.status,
                       helper_diagnosis=diagnosis, helper_action_code=code,
                       helper_action_text=conclusion.action, helper_reason=conclusion.reason,
                       diagnosis_eligible=bool(diagnosis), action_eligible=code in {"reset", "manual", "monitor"})
            break
        if step not in evidence:
            row.update(missing_next_question=step, missing_next_question_text=QUESTIONS[step].instruction,
                       missing_data=EVIDENCE_REQUIREMENTS[step])
            break
        answers[step] = evidence[step]
        path.append({"question": step, "answer": evidence[step]})
    row["answers_used_json"] = json.dumps(answers, ensure_ascii=False)
    row["path_json"] = json.dumps(path, ensure_ascii=False)
    row["missing_questions_any_branch"] = ";".join(k for k in QUESTIONS if k not in evidence)
    row["answered_questions_n"] = len(answers)
    return row


def replay_all(evidence):
    return pd.DataFrame([replay_scenario(s, evidence.get(s, {})) for s in ANSWER_KEY])


def compare_users_helper(scored, helper):
    public = scored[PUBLIC_COLUMNS].copy()
    comparison = public.merge(helper, on="scenario", how="left", validate="many_to_one")
    if comparison.helper_run_status.isna().any():
        raise ValueError("Thiếu kết quả kiểm tra khả năng phát lại một tình huống")
    for metric, user_col, helper_col, eligible in (
        ("diagnosis", "user_diagnosis", "helper_diagnosis", "diagnosis_eligible"),
        ("action", "chosen_action", "helper_action_code", "action_eligible"),
    ):
        valid = comparison[eligible] & comparison[user_col].ne("MISSING")
        comparison[metric+"_agreement"] = comparison[user_col].eq(comparison[helper_col]).astype("Int64").mask(~valid)
    return comparison


def evaluation_metrics(scored, helper, comparison):
    rows = []
    def append(group, population, metric, unit, numerator, denominator, unavailable):
        rows.append(dict(group=group, population=population, metric=metric, unit=unit,
                         numerator=int(numerator), denominator=int(denominator), unavailable_n=int(unavailable),
                         pct=100*numerator/denominator if denominator else None))
    for group in ["A1", "A2", "A3", "NONE", "ALL"]:
        subset = scored if group == "ALL" else scored[scored.true_label == group]
        cases = list(ANSWER_KEY) if group == "ALL" else [k for k, v in ANSWER_KEY.items() if v[0] == group]
        h = helper[helper.scenario.isin(cases)]
        c = comparison[comparison.scenario.isin(cases)]
        for metric in METRICS:
            values = subset[metric+"_correct"]
            append(group, "SURVEY_USER", metric+"_accuracy", "recorded_response", values.sum(), values.notna().sum(), values.isna().sum())
        append(group, "HELPER", "run_coverage", "scenario", h.helper_run_status.eq("EVALUATED").sum(), len(h), h.helper_run_status.ne("EVALUATED").sum())
        for metric, col, eligible, truth_index in (("diagnosis", "helper_diagnosis", "diagnosis_eligible", 0),
                                                  ("action", "helper_action_code", "action_eligible", 1)):
            valid = h[h[eligible]]
            truth = valid.scenario.map(lambda s: ANSWER_KEY[s][truth_index])
            append(group, "HELPER", metric+"_accuracy", "scenario", valid[col].eq(truth).sum(), len(valid), len(h)-len(valid))
            agreement = c[metric+"_agreement"]
            append(group, "USER_VS_HELPER", metric+"_agreement", "recorded_response", agreement.sum(), agreement.notna().sum(), agreement.isna().sum())
    return pd.DataFrame(rows)


def reconcile_sources(raw, scored, old_scores, old_summary):
    expected_columns = set(RAW_COLUMNS+ ["predicted_label", "chosen_action", "recognition_correct", "diagnosis_correct", "action_correct"])
    if not expected_columns.issubset(old_scores.columns):
        raise ValueError("Bảng điểm cũ thiếu schema đối chiếu")
    if len(old_scores) != len(raw) or old_scores.duplicated(["user_id", "scenario"]).any():
        raise ValueError("Bảng điểm cũ có số dòng hoặc cặp người–tình huống không hợp lệ")
    joined = scored.merge(old_scores, left_on=["source_user_id", "scenario"], right_on=["user_id", "scenario"],
                          suffixes=("_new", "_old"), validate="one_to_one", how="outer", indicator=True)
    if not joined["_merge"].eq("both").all():
        raise ValueError("Khóa dữ liệu gốc và bảng điểm cũ không khớp")
    checks = []
    for field in ["C1", "C2", "C3", "true_label", "correct_action"]:
        equal = joined[field+"_new"].eq(joined[field+"_old"])
        checks.append(dict(source="ket_qua_cham_diem.csv", field=field, matched_n=int(equal.sum()), checked_n=len(equal), status="PASS" if equal.all() else "FAIL"))
        if not equal.all():
            raise ValueError(f"Câu trả lời/đáp án gốc bị lệch giữa hai nguồn ở {field}")
    for new, old in (("user_diagnosis", "predicted_label"), ("chosen_action_new", "chosen_action_old"),
                     *((k+"_correct_new", k+"_correct_old") for k in METRICS)):
        if "_correct_" in new:
            left, right = pd.to_numeric(joined[new]), pd.to_numeric(joined[old], errors="coerce")
            equal = left.eq(right) | (left.isna() & right.isna())
        else:
            equal = joined[new].eq(joined[old])
        checks.append(dict(source="ket_qua_cham_diem.csv", field=old, matched_n=int(equal.sum()), checked_n=len(equal), status="PASS" if equal.all() else "FAIL"))
    fresh = summarize_users(scored)
    if not {"attack_type", "n"}.issubset(old_summary.columns) or old_summary.attack_type.duplicated().any():
        raise ValueError("Schema tổng hợp Hình 7 cũ không hợp lệ")
    if set(old_summary.attack_type) != set(fresh.attack_type):
        raise ValueError("Nhóm của tổng hợp cũ khác A1/A2/A3/NONE/ALL")
    fresh = fresh.set_index("attack_type")
    old = old_summary.set_index("attack_type").loc[fresh.index]
    for field in ["n"] + [k+suffix for k in METRICS for suffix in ("_correct_n", "_correct_pct")]:
        if field not in old.columns:
            raise ValueError(f"Tổng hợp cũ thiếu {field}")
        a, b = pd.to_numeric(fresh[field]), pd.to_numeric(old[field], errors="coerce")
        equal = (a-b).abs().le(.0051 if field.endswith("_pct") else 0) | (a.isna() & b.isna())
        checks.append(dict(source="tong_hop_hinh7.csv", field=field, matched_n=int(equal.sum()), checked_n=len(equal), status="PASS" if equal.all() else "FAIL"))
    return pd.DataFrame(checks)


def evidence_template():
    return pd.DataFrame([dict(scenario=s, question=k, answer="", source="", source_type="",
                              question_text=q.instruction, required_data=EVIDENCE_REQUIREMENTS[k])
                         for s in ANSWER_KEY for k, q in QUESTIONS.items()])


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def existing_csv_inventory(output):
    rows = []
    for base in (ROOT/"data", ROOT/"results"):
        for file in sorted(base.rglob("*.csv")):
            if file.resolve().is_relative_to(output.resolve()):
                continue
            data = pd.read_csv(file)  # read every existing CSV, not just its header
            rows.append(dict(file=file.relative_to(ROOT).as_posix(), rows=len(data), columns=len(data.columns),
                             missing_cells=int(data.isna().sum().sum()), sha256=sha256(file)))
    return pd.DataFrame(rows)


def write_report(output, summary, helper, metrics, audit, manifest):
    lines = ["# Khảo sát tình huống và Helper Tool Fig5", "",
             f"Kết quả từ {manifest['participants']} người, {manifest['scenarios']} tình huống S01–S08, {manifest['recorded_responses']} phản hồi đã ghi nhận. Đây là khảo sát tình huống của nhóm, không phải thử nghiệm người dùng tương tác trực tiếp với Squid hay thực nghiệm hiện trường của bài báo gốc.", "",
             "## Chấm phản hồi thực", "",
             "C1 là nhận diện tấn công. C2 là chẩn đoán của người khảo sát, không phải kết quả Helper. C3 là hành động được chọn, không phải hành động đã thực hiện hoặc khôi phục thiết bị thành công. Ba câu được chấm độc lập theo đáp án chuẩn do người dùng cung cấp.", "",
             "Không chắc chắn (C1) và không đủ thông tin (C2) vẫn là phản hồi hợp lệ nhưng không được chấm đúng. Nhờ chuyên môn hỗ trợ (C3) là một lựa chọn có thật: được trình bày riêng, không đổi thành 'không chắc chắn'; theo đáp án chuẩn, lựa chọn này không đạt hành động yêu cầu. Dữ liệu thiếu (nếu có) có nhãn MISSING và bị loại khỏi mẫu số accuracy, không đổi thành sai hay 0.", "",
             "| Nhóm | Lượt | C1 đúng/hợp lệ | C2 đúng/hợp lệ | C3 đúng/hợp lệ |",
             "|---|---:|---:|---:|---:|"]
    for r in summary.to_dict("records"):
        cells = [f"{r[m+'_correct_n']}/{r[m+'_valid_n']} ({r[m+'_correct_pct']:.2f}%)" if r[m+"_valid_n"] else "N/A (0 hợp lệ)" for m in METRICS]
        lines.append(f"| {r['attack_type']} | {r['n']} | " + " | ".join(cells) + " |")
    n = int(helper.helper_run_status.eq("EVALUATED").sum())
    lines += ["", "## Cây quyết định thực sự đang dùng", "",
              "Nguồn logic: `src/helper_tool_fig5.py`, hàm `next_step`. Giao diện: `pages/4_Helper_Tool_Fig5.py`. Không dùng các bộ quy tắc minh họa khác trong app hoặc Helper cải tiến để thay thế Fig5.", "",
              "1. Relay không bật/cắm điện → connection_issue; xử lý nguồn/kết nối, không kết luận A1/A2/A3/NONE.",
              "2. Relay hoạt động nhưng ứng dụng không hoạt động → connection_issue.",
              "3. Có Relay + app, không có biến động nhiệt bất thường: hỏi giá. Giá bất thường → A3, chuyển Manual và kiểm tra nguồn giá. Giá không bất thường → false_positive, theo dõi/kiểm tra thêm.",
              "4. Có biến động nhiệt bất thường, không có thay đổi do người dùng được ghi nhận → A1, reset đúng profile rồi nhập lại sở thích.",
              "5. Có biến động nhiệt và thay đổi do người dùng: hỏi lặp lại nhiệt độ rất thấp. Không lặp lại → A2, reset profile. Có lặp lại → false_positive, theo dõi/kiểm tra thêm.", "",
              "Nhãn NONE trong bảng đánh giá được ánh xạ từ terminal false_positive của mã hiện có, tức là cây không đủ dấu hiệu kết luận tấn công; không phải bằng chứng chắc chắn không có tấn công. Cây không tự đọc C1/C2/C3 hay trích dấu hiệu từ trace.", "",
              "Trang Fig5 ghi một CSV theo UUID khi kết thúc lượt, gồm thời gian, thời lượng, status, diagnosis, action_suggested và các answer_* dạng yes/no/để trống nếu chưa đi qua nhánh. action_suggested chỉ là hướng dẫn. Nhật ký này không có liên kết S01–S08/người khảo sát, nên không thể ghép thành kết quả Helper của khảo sát.", "",
              "Lỗi nút Ghi nhận và tiếp tục đã được sửa ở trang Fig5 trước tích hợp này: nút gửi luôn khả dụng, câu trống được kiểm tra khi gửi. Kiểm thử giao diện xác nhận đi qua các nhánh và bắt đầu lượt mới không giữ lựa chọn cũ. Tích hợp khảo sát không sửa cây hay cơ chế ghi log.", "",
              "## Khả năng phát lại Helper", "",
              f"Helper đạt kết luận: **{n}/8 tình huống**; NOT_EVALUABLE: **{8-n}/8**. Đầu vào replay chỉ là dấu hiệu tình huống có nguồn, không phải 152 câu trả lời khảo sát.", "",
              "| Tình huống | Trạng thái | Câu hỏi thiếu để đi tiếp | Dữ liệu cần |", "|---|---|---|---|"]
    for r in helper.to_dict("records"):
        lines.append(f"| {r['scenario']} | {r['helper_run_status']} | {r['missing_next_question'] or '—'} | {r['missing_data'] or '—'} |")
    lines += ["", "Các câu hỏi thiếu trên mọi nhánh được liệt kê trong `dau_hieu_can_bo_sung.csv` và `helper_ket_qua_tinh_huong.csv`. Không phải mọi nhánh đều cần cả sáu câu. Cột missing_next_question xác định câu đang chặn đường đi hiện tại.", "",
              "Không thể suy ngược câu trả lời Relay/app/log từ nhãn đáp án A1/A2/A3/NONE. Các trace A1/A2/A3 khác trong dự án chưa có liên kết nguồn với S01–S08, nên không được dùng thay cho dấu hiệu của khảo sát.", "",
              "## Accuracy Helper và đồng thuận", "",
              "| Chỉ số | Tử số/mẫu số | Tỷ lệ | Đơn vị |", "|---|---:|---:|---|"]
    for r in metrics[(metrics.group == "ALL") & (metrics.population != "SURVEY_USER")].to_dict("records"):
        pct = f"{r['pct']:.2f}%" if pd.notna(r["pct"]) else "N/A (mẫu số 0)"
        lines.append(f"| {r['population']}: {r['metric']} | {r['numerator']}/{r['denominator']} | {pct} | {r['unit']} |")
    lines += ["", "Accuracy Helper tính theo tình huống có kết luận so sánh được. Đồng thuận User–Helper tính trên phản hồi có cả câu trả lời người dùng và đề xuất Helper tương ứng. Cùng một kết luận Helper cho một tình huống không phải 19 lần chạy độc lập. Mẫu số 0 là N/A, không phải accuracy 0%.", "",
              "## Đối chiếu và giới hạn", "",
              f"Đối chiếu bảng điểm và tổng hợp cũ: {int(audit.status.eq('PASS').sum())}/{len(audit)} kiểm tra PASS. Chi tiết tại `doi_chieu_nguon.csv`. Các file đầu vào được giữ nguyên và kiểm tra SHA-256 trước/sau chạy.", "",
              "Hình 7 có ba phần: (a) Nhận diện tấn công (C1), (b) Chẩn đoán nguyên nhân (C2), (c) Lựa chọn biện pháp xử lý (C3). Mỗi phần có cột chồng A1/A2/A3, 38 lượt mỗi loại, kèm số đếm và mẫu số. C2 là câu trả lời của người khảo sát; C3 là hành động được chọn. NONE được trình bày thành dải riêng bên dưới với đủ số đúng/sai/chưa chắc hoặc nhờ hỗ trợ. Không thêm cột Helper nếu chưa có kết quả hợp lệ.", "",
              "Có 19 người trả lời lặp lại tám tình huống; 152 lượt không phải 152 người độc lập. Các tỷ lệ là thống kê mô tả. Không có khảo sát sau hỗ trợ, nên không suy ra hiệu quả cải thiện sau khi được Helper hỗ trợ. Hình 6 bài gốc đo trong bối cảnh và quy trình khác; đối chiếu cấu trúc không tạo thành kiểm định hơn/kém.", "",
              "## Chạy lại", "", "```powershell", "cd D:\\GK_ATBMHT", ".\\.venv\\Scripts\\python.exe -m src.phan_tich_khao_sat", "```", "",
              "Khi có dấu hiệu tình huống được xác minh, điền một bản sao của mẫu dấu hiệu (giữ bản chưa điền), ghi nguồn và loại nguồn scenario_document/scenario_log/scenario_trace rồi chạy:", "",
              "```powershell", ".\\.venv\\Scripts\\python.exe -m src.phan_tich_khao_sat --evidence DUONG_DAN_DAU_HIEU.csv", "```", "",
              "Không điền dấu hiệu từ đáp án chuẩn hoặc từ việc người khảo sát chọn C2. Mỗi replay gọi đúng cây Fig5 với trạng thái riêng và không sửa trạng thái Squid.", "",
              "Giao diện mới: `7_Ket_qua_khao_sat_va_Helper_Tool`. Dữ liệu công khai chỉ có mã P01–P19 và các lựa chọn có kiểm soát; không xuất họ tên/email, nguồn ID hoặc cột trải nghiệm AI."]
    (output/"BAO_CAO_KHAO_SAT_HELPER.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def run_analysis(input_dir=INPUT, output_dir=OUTPUT, evidence_path=None):
    input_dir, output_dir = Path(input_dir), Path(output_dir)
    if output_dir.resolve() == input_dir.resolve():
        raise ValueError("Thư mục xuất phải khác thư mục nguồn để bảo toàn CSV gốc")
    names = ["khao_sat_goc_an_danh.csv", "ket_qua_cham_diem.csv", "tong_hop_hinh7.csv"]
    files = [input_dir/name for name in names]
    if not all(p.exists() for p in files):
        raise ValueError("Thiếu một trong ba CSV khảo sát bắt buộc")
    # Fingerprint all existing project data and state before any export.
    inventory = existing_csv_inventory(output_dir)
    before = {str(p): sha256(p) for p in files}
    state_paths = sorted((ROOT/"results").glob("trang_thai*.json"))+[ROOT/"results/lich_suoi_7_ngay.json"]
    before.update({str(p): sha256(p) for p in state_paths if p.exists()})
    raw, old_scores, old_summary = [read_csv(p) for p in files]
    scored = score_survey(raw)
    summary = summarize_users(scored)
    by_scenario = summarize_users(scored, by="scenario")
    stacks = stacked_data(scored)
    helper = replay_all(load_evidence(evidence_path))
    comparison = compare_users_helper(scored, helper)
    metrics = evaluation_metrics(scored, helper, comparison)
    audit = reconcile_sources(raw, scored, old_scores, old_summary)
    output_dir.mkdir(parents=True, exist_ok=True)
    outputs = {
        "phan_hoi_cham_diem.csv": scored[PUBLIC_COLUMNS], "tong_hop_hinh7.csv": summary,
        "du_lieu_cot_chong_hinh7.csv": stacks,
        "tong_hop_theo_tinh_huong.csv": by_scenario.merge(helper, on="scenario", validate="one_to_one"),
        "helper_ket_qua_tinh_huong.csv": helper, "so_sanh_user_helper.csv": comparison,
        "chi_so_danh_gia.csv": metrics, "doi_chieu_nguon.csv": audit,
        "dau_hieu_can_bo_sung.csv": evidence_template(), "kiem_ke_csv_nguon.csv": inventory,
        "bang_ma_hoa_lua_chon.csv": pd.DataFrame([dict(question=q, recorded_choice=k, normalized=v) for q, mapping in CHOICES.items() for k, v in mapping.items()]),
    }
    for name, frame in outputs.items():
        frame.to_csv(output_dir/name, index=False, encoding="utf-8-sig", lineterminator="\n")
    from .ve_hinh7_khao_sat import plot_figure7, plot_user_helper
    plot_figure7(stacks, output_dir/"hinh7_khao_sat_nhom.png",
                 helper_evaluated=int(helper.helper_run_status.eq("EVALUATED").sum()))
    # Only produce the optional comparison when actual Helper diagnoses exist.
    comparison_figure = output_dir/"so_sanh_user_helper.png"
    if helper.diagnosis_eligible.any():
        plot_user_helper(scored, helper, comparison, comparison_figure)
    elif comparison_figure.exists():
        comparison_figure.unlink()  # remove only a stale, generated optional chart
    unchanged = all(sha256(Path(p)) == fingerprint for p, fingerprint in before.items())
    unchanged = unchanged and all(sha256(ROOT/r.file) == r.sha256 for r in inventory.itertuples())
    if not unchanged:
        raise RuntimeError("Có dữ liệu nguồn/trạng thái thay đổi trong quá trình chạy")
    manifest = dict(participants=raw.user_id.nunique(), recorded_responses=len(raw), scenarios=8,
                    valid_responses_per_question={q: int(scored[m+"_correct"].notna().sum()) for m, q in METRICS.items()},
                    missing_responses_per_question={q: int(scored[m+"_correct"].isna().sum()) for m, q in METRICS.items()},
                    helper_evaluated_scenarios=int(helper.helper_run_status.eq("EVALUATED").sum()),
                    helper_not_evaluable_scenarios=int(helper.helper_run_status.eq("NOT_EVALUABLE").sum()),
                    helper_diagnosis_eligible_scenarios=int(helper.diagnosis_eligible.sum()),
                    evidence_supplied=evidence_path is not None, source_data_unchanged=unchanged,
                    source_checksums={Path(p).name: value for p, value in before.items()},
                    tree_source_sha256=sha256(ROOT/"src/helper_tool_fig5.py"),
                    source_csv_count=len(inventory), audit_all_pass=bool(audit.status.eq("PASS").all()),
                    figure="hinh7_khao_sat_nhom.png", figure_dpi=300,
                    study_type="RECORDED_SCENARIO_SURVEY_NOT_LIVE_SQUID_INTERACTION",
                    interpretation="Descriptive only; no post-assistance survey; no causal improvement claim",
                    no_helper_accuracy_without_denominator=True)
    (output_dir/"kiem_tra_du_lieu.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(output_dir, summary, helper, metrics, audit, manifest)
    print(json.dumps({k: manifest[k] for k in ("participants", "recorded_responses", "helper_evaluated_scenarios", "helper_not_evaluable_scenarios", "source_data_unchanged", "audit_all_pass")}, ensure_ascii=False, indent=2))
    print(summary[["attack_type", "n", "recognition_correct_n", "diagnosis_correct_n", "action_correct_n"]].to_string(index=False))
    print("Figure:", output_dir/manifest["figure"])
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=INPUT)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT)
    parser.add_argument("--evidence", type=Path, default=None)
    args = parser.parse_args()
    run_analysis(args.input_dir, args.output_dir, args.evidence)


if __name__ == "__main__":
    main()
