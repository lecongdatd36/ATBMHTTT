"""Audit archived tariffs without filling, trimming or modifying source data."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .bayesian_model import posterior, predict_distribution
from .quan_ly_5_che_do_suoi import doc_trang_thai, PROFILE_NAMES

ROOT=Path(__file__).resolve().parents[1]
FIG=ROOT/'results/figures'
TAB=ROOT/'results/tables'
STAT=ROOT/'results/statistics'
PRICE='price_p_per_kwh'
RAW_COLUMNS=['timestamp','time','region_code','region_name',PRICE]


def audit_prices(frame, year=None):
    df=frame.copy()
    ts=pd.to_datetime(df.timestamp,utc=True,errors='coerce')
    prices=pd.to_numeric(df[PRICE],errors='coerce')
    clean=ts.dropna().drop_duplicates().sort_values()
    expected=pd.date_range(f'{year}-01-01',f'{year+1}-01-01',freq='30min',inclusive='left',tz='UTC') if year else pd.date_range(clean.min(),clean.max(),freq='30min')
    missing=expected.difference(pd.DatetimeIndex(clean))
    q1,q3=prices.quantile([.25,.75])
    iqr=q3-q1
    stats=dict(rows=len(df),timestamp_missing=int(ts.isna().sum()),price_missing=int(prices.isna().sum()),
               price_nonfinite=int((~np.isfinite(prices)).sum()),duplicate_rows=int(df.duplicated().sum()),
               duplicate_timestamps=int(ts.duplicated().sum()),start=str(clean.min()),end=str(clean.max()),
               expected_slots=len(expected),missing_slots=len(missing),off_grid=int((~clean.isin(expected)).sum()),
               irregular_intervals=int(clean.diff().dropna().ne(pd.Timedelta(minutes=30)).sum()),
               negative_prices=int(prices.lt(0).sum()),zero_prices=int(prices.eq(0).sum()),
               iqr_outliers=int(((prices<q1-1.5*iqr)|(prices>q3+1.5*iqr)).sum()),
               min=float(prices.min()),max=float(prices.max()),mean=float(prices.mean()),median=float(prices.median()),
               std=float(prices.std()),unit='pence/kWh (schema and paper; download provenance not archived)',timezone='UTC',
               source_status='Octopus-labelled archive; original download URL/date not available',
               no_cleaning=True)
    return stats,missing


def save_fig(fig, name, title, source, n, unit, limitation, catalog):
    fig.tight_layout()
    fig.savefig(FIG/name,dpi=300,facecolor='white')
    plt.close(fig)
    catalog.append(dict(file='results/figures/'+name,title=title,source=source,n=n,unit=unit,
                        generator='src/eda.py',note='Thống kê trên dữ liệu đã lưu, không nội suy.',limitation=limitation))


def run():
    for p in [FIG,TAB,STAT]: p.mkdir(parents=True,exist_ok=True)
    raw=pd.read_csv(ROOT/'data/raw/csv_agile_C_London.csv',header=None,names=RAW_COLUMNS)
    df=pd.read_csv(ROOT/'data/processed/octopus_london_2019.csv')
    reports=[]
    for name,data,year in [('raw',raw,None),('processed_2019',df,2019)]:
        stats,missing=audit_prices(data,year)
        stats['dataset']=name
        stats['sha256']=hashlib.sha256((ROOT/('data/raw/csv_agile_C_London.csv' if name=='raw' else 'data/processed/octopus_london_2019.csv')).read_bytes()).hexdigest()
        reports.append(stats)
        pd.DataFrame({'missing_timestamp':missing}).to_csv(STAT/f'{name}_missing_slots.csv',index=False)
    df.timestamp=pd.to_datetime(df.timestamp,utc=True)
    raw.timestamp=pd.to_datetime(raw.timestamp,utc=True)
    raw19=raw[raw.timestamp.dt.year.eq(2019)].sort_values('timestamp').reset_index(drop=True)
    canonical=df[RAW_COLUMNS].sort_values('timestamp').reset_index(drop=True)
    raw19=raw19.dropna(subset=['timestamp',PRICE]).drop_duplicates('timestamp')
    equivalent=len(raw19)==len(canonical) and raw19[RAW_COLUMNS].equals(canonical)
    (STAT/'data_audit.json').write_text(json.dumps(dict(datasets=reports,processed_matches_raw_2019=equivalent),ensure_ascii=False,indent=2),encoding='utf-8')
    pd.DataFrame(reports).to_csv(TAB/'02_datasets.csv',index=False,encoding='utf-8-sig')
    df[PRICE].describe(percentiles=[.01,.25,.5,.75,.99]).to_csv(STAT/'price_descriptive.csv',encoding='utf-8-sig')
    month=df.groupby(df.timestamp.dt.month)[PRICE].agg(['count','mean','std','min','median','max'])
    hour=df.groupby(df.timestamp.dt.hour)[PRICE].agg(['count','mean','std'])
    month.to_csv(STAT/'price_month.csv'); hour.to_csv(STAT/'price_hour.csv')
    catalog=[]
    src='data/processed/octopus_london_2019.csv'
    def finish(fig,name,title,unit='pence/kWh',n=len(df),limit='Giá lịch sử London 2019, không suy rộng thành giá hiện tại.'):
        save_fig(fig,name,title,src,n,unit,limit,catalog)
    fig,ax=plt.subplots(figsize=(10,5)); ax.hist(df[PRICE],bins=70,color='#177d8d');ax.set(xlabel='Giá (pence/kWh)',ylabel='Số mốc 30 phút',title='Phân phối giá năng lượng');finish(fig,'02_price_distribution.png','Phân phối giá năng lượng')
    fig,ax=plt.subplots(figsize=(12,5));ax.plot(df.timestamp,df[PRICE],lw=.5,color='#177d8d');ax.set(xlabel='Thời gian UTC',ylabel='pence/kWh',title='Giá năng lượng năm 2019');finish(fig,'03_price_time.png','Giá theo thời gian UTC')
    for values,xlab,name in [(month,'Tháng UTC','eda_month.png'),(hour,'Giờ UTC','eda_hour.png')]:
        fig,ax=plt.subplots(figsize=(10,5));ax.bar(values.index,values['mean'],color='#177d8d');ax.set(xlabel=xlab,ylabel='Giá trung bình (pence/kWh)',title='Giá trung bình theo '+xlab.lower());finish(fig,name,'Giá trung bình theo '+xlab.lower())
    fig,ax=plt.subplots(figsize=(12,5));ax.boxplot([g[PRICE].to_numpy() for _,g in df.groupby(df.timestamp.dt.month)],tick_labels=range(1,13),showfliers=True);ax.set(xlabel='Tháng UTC',ylabel='pence/kWh',title='Phân bố giá theo tháng, giữ nguyên ngoại lai');finish(fig,'eda_boxplot_month.png','Boxplot giá theo tháng')
    heat=df.assign(day=df.timestamp.dt.date,slot=df.timestamp.dt.hour*2+df.timestamp.dt.minute//30).pivot(index='day',columns='slot',values=PRICE)
    fig,ax=plt.subplots(figsize=(11,7));im=ax.imshow(heat.to_numpy(),aspect='auto',cmap='viridis');fig.colorbar(im,ax=ax,label='pence/kWh');ax.set(xlabel='Mốc nửa giờ UTC (0–47)',ylabel='Ngày trong năm (0–364)',title='Giá năng lượng theo ngày và giờ');finish(fig,'eda_heatmap.png','Heatmap ngày và giờ')
    _,profiles=doc_trang_thai()
    ref=float(df[PRICE].median())
    p=np.linspace(float(df[PRICE].min()),float(df[PRICE].max()),250)
    rows=[]
    fig,ax=plt.subplots(figsize=(11,5))
    for name in PROFILE_NAMES:
        obs=profiles[name]['observations'];m,s=posterior(obs,ref);pred=predict_distribution(m,s,p,ref)
        ax.plot(p,pred['mean'],label=f'{name} (n={len(obs)})')
        rows.append(dict(profile=name,observations=len(obs),theta0=m[0],theta1=m[1],beta0=m[0]-m[1]*ref,price_ref=ref,var00=s[0,0],var01=s[0,1],var11=s[1,1],noise_variance=.25,source='Local assumed prior and saved observations, not original Squid coefficients'))
    ax.set(xlabel='Giá (pence/kWh)',ylabel='Nhiệt độ mục tiêu (°C)',title='Năm mô hình độc lập, trạng thái lưu hiện có');ax.legend();finish(fig,'06_five_profiles.png','So sánh năm heating profile','°C',sum(r['observations'] for r in rows),'Các quan sát nhiệt độ do nhóm mô phỏng; đường trùng nhau vẫn hợp lệ.')
    pd.DataFrame(rows).to_csv(TAB/'03_bayesian_parameters.csv',index=False,encoding='utf-8-sig')
    m,s=posterior(profiles['Profile_1']['observations'],ref);pred=predict_distribution(m,s,p,ref)
    fig,ax=plt.subplots(figsize=(11,6));ax.fill_between(p,pred['predictive_low'],pred['predictive_high'],alpha=.15,label='Khoảng dự đoán 99% (có nhiễu)');ax.fill_between(p,pred['credible_low'],pred['credible_high'],alpha=.25,label='Khoảng credible 99% của trung bình');ax.plot(p,pred['mean'],label='Trung bình Bayesian');obs=profiles['Profile_1']['observations'];ax.scatter([o['price'] for o in obs],[o['temperature'] for o in obs],s=25,color='#cd7048',label='Thao tác mô phỏng đã lưu');ax.set(xlabel='Giá (pence/kWh)',ylabel='Nhiệt độ mục tiêu (°C)',title='Bayesian Linear Regression, Profile_1');ax.legend();finish(fig,'04_bayesian_regression.png','Hồi quy Bayesian và hai loại khoảng 99%','°C',len(obs),'Dải theo giả định Gaussian, noise variance cố định 0,25 °C². Không đo calibration ngoài mẫu.')
    fig,ax=plt.subplots(figsize=(11,5));ax.plot(p,pred['predictive_sd'],label='SD dự đoán');ax.plot(p,pred['mean_sd'],label='SD trung bình');ax.set(xlabel='Giá (pence/kWh)',ylabel='Độ lệch chuẩn (°C)',title='Độ bất định tăng khi xa vùng giá đã học');ax.legend();finish(fig,'05_uncertainty.png','Độ bất định Bayesian','°C',len(obs),'Không phải độ chính xác thực nghiệm 99%.')
    means=predict_distribution(m,s,df[PRICE].to_numpy(),ref)['mean']
    fig,ax=plt.subplots(figsize=(10,5));ax.scatter(df[PRICE],means,s=2,alpha=.2);ax.set(xlabel='Giá thực (pence/kWh)',ylabel='Mục tiêu AI mô phỏng (°C)',title='Giá và mục tiêu nhiệt độ từ mô hình đã lưu');finish(fig,'eda_price_temperature.png','Quan hệ giá và nhiệt độ dự đoán','°C',len(df),'Quan hệ do mô hình tạo ra, không phải tương quan quan sát của nhiệt độ phòng.')
    pd.DataFrame(catalog).to_csv(STAT/'eda_catalog.csv',index=False,encoding='utf-8-sig')
    return reports


if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2))
