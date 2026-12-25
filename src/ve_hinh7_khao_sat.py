"""Publication-sized survey figures using recorded counts and explicit denominators."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from matplotlib.patches import Patch
import numpy as np

GROUPS = ["A1", "A2", "A3", "NONE"]
COLORS = {"CORRECT": "#268C80", "INCORRECT": "#CB605D", "UNCERTAIN": "#E3B44F",
          "SUPPORT": "#E3B44F", "MISSING": "#CED3DC"}


def plot_figure7(stacks, output, helper_evaluated=None):
    titles = [("recognition", "(a) Nhận diện tấn công", "C1 · Câu trả lời của người tham gia"),
              ("diagnosis", "(b) Chẩn đoán nguyên nhân", "C2 · Câu trả lời của người tham gia"),
              ("action", "(c) Lựa chọn biện pháp xử lý", "C3 · Lựa chọn của người tham gia")]
    attack_groups = ["A1", "A2", "A3"]
    total = int(stacks[(stacks.attack_type == "ALL") & (stacks.metric == "recognition")]["count"].sum())
    people = total // 8
    group_n = int(stacks[(stacks.attack_type == "NONE") & (stacks.metric == "recognition")]["count"].sum())
    scenario_labels = {"A1": "S04, S08", "A2": "S01, S06", "A3": "S03, S05"}
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10, "axes.titleweight": "bold"}):
        fig, axes = plt.subplots(1, 3, figsize=(16.5, 9), sharey=True)
        fig.subplots_adjust(left=.06, right=.982, top=.755, bottom=.36, wspace=.13)
        for ax, (metric, title, subtitle) in zip(axes, titles):
            data = stacks[(stacks.metric == metric) & stacks.attack_type.isin(attack_groups)]
            outcomes = ["CORRECT", "INCORRECT", "SUPPORT" if metric == "action" else "UNCERTAIN"]
            if data.loc[data.outcome == "MISSING", "count"].sum():
                outcomes.append("MISSING")
            labels = {"CORRECT": "Đúng đáp án", "INCORRECT": "Sai đáp án", "UNCERTAIN": "Không chắc chắn" if metric == "recognition" else "Không đủ thông tin để kết luận",
                      "SUPPORT": "Nhờ chuyên môn hỗ trợ", "MISSING": "Thiếu câu trả lời"}
            if metric == "action":
                labels["INCORRECT"] = "Chọn biện pháp khác (sai đáp án)"
            bottom = np.zeros(len(attack_groups))
            for outcome in outcomes:
                subset = data[data.outcome == outcome].set_index("attack_type").loc[attack_groups]
                heights = subset.pct.to_numpy(dtype=float)
                ax.bar(np.arange(3), heights, bottom=bottom, width=.61,
                       color=COLORS[outcome], edgecolor="white", linewidth=1, label=labels[outcome])
                for i, row in enumerate(subset.itertuples()):
                    if row.count and row.pct >= 6:
                        value = f"{row.pct:.1f}%".replace(".", ",")
                        ax.text(i, bottom[i]+heights[i]/2, f"{value}\n{row.count}/{row.denominator}",
                                ha="center", va="center", fontsize=10,
                                color="white" if outcome in {"CORRECT", "INCORRECT"} else "#30353D")
                bottom += heights
            denominators = data.groupby("attack_type").denominator.first()
            ax.set_xticks(range(3), [f"{g}\n{scenario_labels[g]}\nn={denominators[g]}" for g in attack_groups])
            ax.set_ylim(0, 100)
            ax.set_yticks([0, 25, 50, 75, 100])
            ax.yaxis.set_major_formatter(PercentFormatter(100))
            ax.set_title(title, fontsize=12.5, pad=32)
            ax.text(.5, 1.035, subtitle, transform=ax.transAxes, ha="center", fontsize=10, color="#566173")
            ax.set_axisbelow(True)
            ax.grid(axis="y", color="#E6E9ED", linewidth=.7)
            ax.spines[["top", "right", "bottom"]].set_visible(False)
            ax.spines["left"].set_color("#CBD1D8")
            ax.tick_params(axis="x", length=0, pad=9)
            ax.legend(loc="upper left", bbox_to_anchor=(.04, -.22), frameon=False, fontsize=9)
        axes[0].set_ylabel("Tỷ lệ phản hồi của từng loại tấn công (%)", labelpad=10)
        fig.suptitle("HÌNH 7. KẾT QUẢ KHẢO SÁT TÌNH HUỐNG", fontsize=20, fontweight="bold", y=.97, color="#24364A")
        fig.text(.5, .916, f"Nhận diện, chẩn đoán và lựa chọn biện pháp xử lý của {people} người tham gia", ha="center", fontsize=12, color="#24364A")
        fig.text(.5, .874, f"8 tình huống S01–S08 · {total} phản hồi · Mỗi loại A1/A2/A3/NONE có {group_n} lượt", ha="center", fontsize=10.5, color="#566173")
        # NONE is not an attack type. Retain its recorded outcomes in a separate
        # band so the three attack mechanisms are not confused with a fourth.
        fig.text(.06, .185, f"TÌNH HUỐNG KHÔNG TẤN CÔNG (NONE) · S02, S07 · {group_n} lượt", fontsize=10, fontweight="bold", color="#24364A")
        for ax, (metric, _, _) in zip(axes, titles):
            none = stacks[(stacks.attack_type == "NONE") & (stacks.metric == metric)]
            correct = none[none.outcome == "CORRECT"].iloc[0]
            categories = [("CORRECT", "đúng"), ("INCORRECT", "sai"),
                          ("SUPPORT", "nhờ hỗ trợ") if metric == "action" else
                          ("UNCERTAIN", "không chắc chắn" if metric == "recognition" else "chưa đủ thông tin")]
            counts = " · ".join(f"{int(none.loc[none.outcome == code, 'count'].sum())} {label}" for code, label in categories)
            missing = int(none.loc[none.outcome == "MISSING", "count"].sum())
            if missing:
                counts += f" · {missing} thiếu"
            left = ax.get_position().x0
            rate = f"{correct.pct:.1f}%".replace(".", ",")
            fig.text(left, .143, f"{metric_to_question(metric)}: đúng {correct['count']}/{correct.denominator} ({rate})", fontsize=10.5, fontweight="bold", color="#268C80")
            fig.text(left, .112, counts, fontsize=8.7, color="#566173")
        fig.text(.06, .069, "C2 là chẩn đoán của người tham gia; C3 là hành động được chọn, chưa phải hành động đã thực hiện hay khôi phục thành công.", fontsize=9, color="#495568")
        if helper_evaluated == 0:
            helper_note = "Helper Fig5: 0/8 tình huống đủ dấu hiệu; accuracy và đồng thuận User–Helper: N/A. C2 không thay thế kết quả Helper."
        elif helper_evaluated is not None:
            helper_note = f"Helper Fig5 có kết luận cho {helper_evaluated}/8 tình huống; kết quả Helper được báo cáo riêng với mẫu số tương ứng."
        else:
            helper_note = "Hình chỉ trình bày phản hồi khảo sát; kết quả Helper cần đầu vào dấu hiệu và báo cáo độc lập."
        fig.text(.06, .041, helper_note, fontsize=9, color="#495568")
        fig.text(.06, .014, "Khảo sát tình huống của nhóm, không phải thực nghiệm hiện trường của bài báo gốc; chưa có khảo sát sau hỗ trợ để đo cải thiện.", fontsize=9, color="#495568")
        fig.savefig(output, dpi=300, facecolor="white", metadata={"Description": f"Recorded scenario survey, {people} respondents, {total} responses; no synthetic survey data"})
        plt.close(fig)


def metric_to_question(metric):
    return {"recognition": "C1", "diagnosis": "C2", "action": "C3"}[metric]


def plot_user_helper(scored, helper, comparison, output):
    """Optional, conditional comparison on exactly the same evaluable scenarios.

    User accuracy has a response denominator; Helper accuracy has a scenario
    denominator. No bar is drawn for a zero denominator.
    """
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8), sharey=True)
    for ax, metric, title in zip(axes, ("diagnosis", "action"), ("Chẩn đoán", "Hành động đề xuất / được chọn")):
        for i, group in enumerate(GROUPS):
            cases = helper[(helper[metric+"_eligible"]) & helper.scenario.isin(
                scored.loc[scored.true_label == group, "scenario"].unique())]
            users = scored[scored.scenario.isin(cases.scenario)]
            scores = users[metric+"_correct"].dropna()
            truth_col = "true_label" if metric == "diagnosis" else "correct_action"
            predicted_col = "helper_diagnosis" if metric == "diagnosis" else "helper_action_code"
            truths = scored.drop_duplicates("scenario").set_index("scenario")[truth_col]
            helper_correct = cases[predicted_col].eq(cases.scenario.map(truths))
            for offset, values, color, label in ((-.17, scores, "#4D83BC", "User (phản hồi)"),
                                                  (.17, helper_correct, "#268C80", "Helper (tình huống)")):
                if len(values):
                    pct = 100*float(values.mean())
                    ax.bar(i+offset, pct, .3, color=color, label=label if i == 0 else None)
                    ax.text(i+offset, pct+2, f"{int(values.sum())}/{len(values)}", ha="center", fontsize=9)
                else:
                    ax.text(i+offset, 3, "N/A", ha="center", rotation=90, color="#747F90", fontsize=8)
        ax.set_xticks(range(4), GROUPS)
        ax.set_ylim(0, 114)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.yaxis.set_major_formatter(PercentFormatter(100))
        ax.set_title(title)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(handles=[Patch(facecolor="#4D83BC", label="User (phản hồi)"),
                           Patch(facecolor="#268C80", label="Helper (tình huống)")],
                  frameon=False, loc="upper left", bbox_to_anchor=(0, -.08))
    fig.suptitle("User và Helper trên cùng những tình huống có đầu vào hợp lệ", fontsize=13)
    fig.text(.5, .025, "So sánh mô tả, mẫu số khác nhau; không đo hiệu quả sau hỗ trợ. N/A = không có mẫu so sánh được.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, .08, 1, .94))
    fig.savefig(output, dpi=300, facecolor="white")
    plt.close(fig)
