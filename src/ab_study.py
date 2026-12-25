"""Versioned human A/B collection; labels are used only by the scorer."""
from pathlib import Path
import json
import secrets
import uuid
import numpy as np
import pandas as pd

CASES = ('A0','A1','A2','A3','N_PRICE','N_CHANGE')
VERSION = 'pilot_v2'
FIELDS = ['participant_id','session_id','study_version','arm','scenario_id','scenario_order',
          'recommended_diagnosis','recommended_action','user_detection','user_diagnosis','user_action',
          'detection_correct','diagnosis_correct','action_correct','false_alarm','helper_completed',
          'duration_seconds','timestamp','source','dataset','asset_seed','helper_answers_json']


def allocate():
    order = list(CASES)
    secrets.SystemRandom().shuffle(order)
    return dict(participant_id=str(uuid.uuid4()), session_id=str(uuid.uuid4()),
                arm=secrets.choice(['standard','assisted']), order=order)


def score_response(kind, detection, diagnosis, action):
    if kind not in CASES or detection not in {'Có','Không','Chưa rõ'}:
        raise ValueError('Invalid scenario/detection')
    if diagnosis not in {'normal','A1','A2','A3','unknown'} or action not in {'none','reset','restore_profile','trusted_price','manual','unknown'}:
        raise ValueError('Invalid response choice')
    attack = kind in {'A1','A2','A3'}
    expected_actions = {'reset','restore_profile'} if kind in {'A1','A2'} else {'trusted_price','manual'} if kind == 'A3' else {'none'}
    return dict(detection_correct=int(detection == ('Có' if attack else 'Không')),
                diagnosis_correct=int(diagnosis == (kind if attack else 'normal')),
                action_correct=int(action in expected_actions),false_alarm=int(not attack and detection == 'Có'))


def validate_session(df):
    if not set(FIELDS).issubset(df.columns) or df.empty:
        raise ValueError('Missing A/B schema')
    for col in ['participant_id','session_id','study_version','arm','source','dataset']:
        if df[col].isna().any() or df[col].nunique() != 1 or str(df[col].iloc[0]).strip() == '':
            raise ValueError('Session identity/source must be constant and nonempty')
    if len(df) != len(CASES) or set(df.scenario_id) != set(CASES) or set(df.scenario_order) != set(range(1,len(CASES)+1)):
        raise ValueError('Incomplete/duplicate scenario sequence')
    if df.study_version.iloc[0] != VERSION or df.arm.iloc[0] not in {'standard','assisted'} or df.source.iloc[0] != 'HUMAN_ENTERED_UI' or df.dataset.iloc[0] not in {'DEMO','RESEARCH'}:
        raise ValueError('Invalid study provenance')
    for col in ['duration_seconds','asset_seed']:
        values = pd.to_numeric(df[col],errors='coerce')
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError('Nonfinite or negative duration/seed')
    timestamps = pd.to_datetime(df.timestamp,utc=True,errors='coerce')
    if timestamps.isna().any() or not timestamps.iloc[np.argsort(df.scenario_order)].is_monotonic_increasing:
        raise ValueError('Invalid timestamp order')
    for row in df.to_dict('records'):
        scores = score_response(row['scenario_id'],row['user_detection'],row['user_diagnosis'],row['user_action'])
        if any(row[k] not in (0,1) or row[k] != v for k,v in scores.items()):
            raise ValueError('Stored scores disagree with independently rescored answers')
        if row['helper_completed'] not in (0,1):
            raise ValueError('Invalid helper completion flag')
        try:
            answers = json.loads(row['helper_answers_json'])
        except (TypeError,json.JSONDecodeError) as exc:
            raise ValueError('Invalid helper evidence JSON') from exc
        if not isinstance(answers,dict):
            raise ValueError('Helper answers must be a mapping')
    return df


def save_session(df, folder):
    validate_session(df)
    folder = Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    sid = str(uuid.UUID(str(df.session_id.iloc[0])))
    path = folder/(sid+'.csv')
    # Exclusive creation: Streamlit reruns cannot overwrite an existing session.
    with path.open('x',encoding='utf-8-sig',newline='') as stream:
        df[FIELDS].to_csv(stream,index=False)
    return path


def load_sessions(folder, dataset='RESEARCH'):
    frames = []
    for path in sorted(Path(folder).glob('*.csv')):
        data = pd.read_csv(path,keep_default_na=False)
        validate_session(data)
        if data.dataset.iloc[0] != dataset:
            raise ValueError('Demo/internal data cannot enter the research analysis')
        frames.append(data)
    if not frames:
        return pd.DataFrame(columns=FIELDS)
    result = pd.concat(frames,ignore_index=True)
    if result.duplicated(['session_id','scenario_id']).any() or result.groupby('participant_id').session_id.nunique().gt(1).any():
        raise ValueError('Duplicate sessions or repeated participant')
    return result
