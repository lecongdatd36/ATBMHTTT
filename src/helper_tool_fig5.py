"""Decision tree recreated from Vasalou et al. (2025), Fig. 5, p. 7.
User answers, not attack labels, determine the assessment.
This does not automatically detect an attack and is not original Squid code.
"""
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class Question:
    key: str
    title: str
    instruction: str

QUESTIONS = {
    "relay": Question("relay", "Kiểm tra Relay", "Relay có đang được cắm điện và bật nguồn không?"),
    "app": Question("app", "Kiểm tra ứng dụng Squid", "Ứng dụng Squid có mở và hoạt động bình thường không?"),
    "temperature_log": Question("temperature_log", "Kiểm tra Notifications – nhiệt độ", "Trong 2 ngày gần đây, nhật ký có thông báo nhiệt độ mục tiêu thay đổi bất thường hơn khoảng 2°C không?"),
    "user_changes": Question("user_changes", "Kiểm tra Notifications – thao tác người dùng", "Trong 2 ngày gần đây có ghi nhận các thay đổi nhiệt độ mục tiêu do người dùng thực hiện không?"),
    "frequent_low": Question("frequent_low", "Kiểm tra Notifications – nhiệt độ thấp lặp lại", "Trong mô tả nhật ký, có các lần hệ thống đặt nhiệt độ mục tiêu xuống rất thấp nhiều hơn vài lần không?"),
    "price_anomaly": Question("price_anomaly", "Kiểm tra Profiles – biểu đồ giá điện", "So sánh biểu đồ giá hôm nay với ngày khác: có sự chênh lệch/đỉnh giá bất thường không?"),
}

@dataclass(frozen=True)
class Result:
    status: str  # 'attack' or 'false_positive' or 'connection_issue'
    diagnosis: Optional[str]
    action: str
    reason: str

CONNECTION = Result("connection_issue", None,
    "Kiểm tra nguồn của Relay, cắm lại và đợi khởi động; nếu vẫn lỗi thì báo người phụ trách.",
    "Chưa xác định được tấn công AI vì hệ thống kết nối chưa hoạt động bình thường.")
FALSE_POSITIVE = Result("false_positive", None,
    "Không tự động reset AI. Kiểm tra thêm, theo dõi hệ thống hoặc báo người phụ trách nếu hiện tượng kéo dài.",
    "Không đủ dấu hiệu để phân loại A1, A2 hay A3 theo cây kiểm tra.")
ATTACKS = {
    "A1": Result("attack", "A1", "Reset đúng Heating Profile bị đầu độc, sau đó nhập lại sở thích nhiệt độ.",
        "Nhật ký có biến đổi nhiệt độ bất thường nhưng không khớp với thao tác người dùng bình thường."),
    "A2": Result("attack", "A2", "Reset đúng Heating Profile bị đầu độc, sau đó nhập lại sở thích nhiệt độ.",
        "Có dấu hiệu hành vi AI bị đầu độc nhưng nhật ký không còn dày đặc thao tác nhiệt độ thấp."),
    "A3": Result("attack", "A3", "Chuyển Squid sang Manual để tạm ngừng AI trong thời gian giá điện bất thường; kiểm tra nguồn giá điện.",
        "Biểu đồ giá điện cho thấy dấu hiệu bất thường; A3 thao túng đầu vào dự đoán, không nhất thiết đổi hệ số Bayesian."),
}

def next_step(answers: dict[str, bool]) -> tuple[str | None, Result | None]:
    """Return next question key or final assessment. Missing answers remain unanswered."""
    if set(answers)-set(QUESTIONS) or any(type(v) is not bool for v in answers.values()):
        raise ValueError('Helper answers must use known questions and explicit bool values')
    if "relay" not in answers: return "relay", None
    if not answers["relay"]: return None, CONNECTION
    if "app" not in answers: return "app", None
    if not answers["app"]: return None, CONNECTION
    if "temperature_log" not in answers: return "temperature_log", None
    if not answers["temperature_log"]:
        if "price_anomaly" not in answers: return "price_anomaly", None
        return (None, ATTACKS["A3"] if answers["price_anomaly"] else FALSE_POSITIVE)
    if "user_changes" not in answers: return "user_changes", None
    if not answers["user_changes"]: return None, ATTACKS["A1"]
    if "frequent_low" not in answers: return "frequent_low", None
    return (None, FALSE_POSITIVE if answers["frequent_low"] else ATTACKS["A2"])
