"""Summarize completed human-entered pilot sessions; never imports simulated agents.

Run: python -m src.tong_hop_thu_nghiem_ab
One complete six-trial file represents one participant; repeated observations
are retained at participant level rather than treated as independent people.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "thu_nghiem_ab"
EXPECTED = {"A0", "A1", "A2", "A3", "N_PRICE", "N_CHANGE"}


def load_completed(folder):
    frames = []
    for file in sorted(folder.glob("*.csv")):
        if file.name in {"tong_hop_theo_nhom.csv", "tong_hop_theo_nguoi.csv", "tong_hop_theo_kich_ban.csv"}:
            continue
        df = pd.read_csv(file)
        required = {"source", "participant_id", "case", "arm", "order", "detection_correct", "diagnosis_correct", "action_choice_correct", "false_alarm", "duration_seconds", "study_version"}
        if not required.issubset(df.columns):
            raise ValueError(f"Unknown session schema: {file.name}")
        if (len(df) != 6 or set(df["case"]) != EXPECTED or df["participant_id"].nunique() != 1
                or df["arm"].nunique() != 1 or df["arm"].iloc[0] not in {"standard", "assisted"}
                or set(df["order"]) != set(range(1, 7))
                or not (df["source"] == "HUMAN_ENTERED_UI").all()
                or not (df["study_version"] == "pilot_v1").all()):
            raise ValueError(f"Invalid/incomplete human session: {file.name}")
        for col in ("detection_correct", "diagnosis_correct", "action_choice_correct", "false_alarm"):
            if not df[col].isin([0, 1]).all():
                raise ValueError(f"Invalid outcome values: {file.name}")
        frames.append(df)
    if not frames:
        return pd.DataFrame()
    result = pd.concat(frames, ignore_index=True)
    if result.groupby("participant_id").size().ne(6).any():
        raise ValueError("Duplicate participant sessions")
    return result


def main():
    from .ab_study import load_sessions
    from .evaluation_metrics import bootstrap_mean
    v2 = load_sessions(ROOT/'results/thu_nghiem_ab_v2')
    if not v2.empty:
        folder = ROOT/'results/statistics/ab'
        folder.mkdir(parents=True,exist_ok=True)
        people = v2.groupby(['arm','participant_id'])[['detection_correct','diagnosis_correct','action_correct','duration_seconds']].mean().reset_index()
        people.to_csv(folder/'theo_nguoi.csv',index=False,encoding='utf-8-sig')
        rows=[]
        for arm,g in people.groupby('arm'):
            for metric in ['detection_correct','diagnosis_correct','action_correct','duration_seconds']:
                lo,hi=bootstrap_mean(g[metric])
                rows.append(dict(arm=arm,metric=metric,n_people=len(g),mean=g[metric].mean(),ci_low=lo,ci_high=hi,method='participant bootstrap 10000'))
        pd.DataFrame(rows).to_csv(folder/'theo_nhom.csv',index=False,encoding='utf-8-sig')
        print('Da tong hop pilot_v2 theo nguoi, bootstrap 10000 lan. Khong tron pilot_v1.')
    frame = load_completed(OUT)
    if frame.empty:
        print("Chua co phien pilot nguoi that hoan chinh; khong tao ty le gia lap.")
        return
    per_person = frame.groupby(["arm", "participant_id"], as_index=False).agg(
        detection_pct=("detection_correct", lambda x: 100*x.mean()),
        diagnosis_pct=("diagnosis_correct", lambda x: 100*x.mean()),
        action_choice_pct=("action_choice_correct", lambda x: 100*x.mean()),
        duration_seconds=("duration_seconds", "mean"))
    per_person.to_csv(OUT / "tong_hop_theo_nguoi.csv", index=False, encoding="utf-8-sig")
    arms = per_person.groupby("arm", as_index=False).agg(
        participants=("participant_id", "nunique"), detection_pct=("detection_pct", "mean"),
        diagnosis_pct=("diagnosis_pct", "mean"), action_choice_pct=("action_choice_pct", "mean"),
        duration_seconds=("duration_seconds", "mean"))
    arms.to_csv(OUT / "tong_hop_theo_nhom.csv", index=False, encoding="utf-8-sig")
    grouped = frame.groupby(["arm", "case"], as_index=False).agg(
        participants=("participant_id", "nunique"),
        detection_pct=("detection_correct", lambda x: 100*x.mean()),
        diagnosis_pct=("diagnosis_correct", lambda x: 100*x.mean()),
        action_choice_pct=("action_choice_correct", lambda x: 100*x.mean()),
        false_alarm_pct=("false_alarm", lambda x: 100*x.mean()))
    grouped.to_csv(OUT / "tong_hop_theo_kich_ban.csv", index=False, encoding="utf-8-sig")
    print(arms.to_string(index=False))
    print("Mo ta pilot; chua kiem dinh vuot bai bao. Hanh dong la lua chon, khong phai xu ly thiet bi that.")


if __name__ == "__main__":
    main()
