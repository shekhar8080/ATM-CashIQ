from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, timedelta
from config.dashboard_config import API_URL, DEFAULT_DATE, DEFAULT_BUDGET
from config.logging_config import get_logger
from src.dashboard.api_client import Client, APIError
from src.dashboard.utils import frame, inr, percent, simulation_frame

st.set_page_config(page_title='ATM-CashIQ', page_icon='🏦', layout='wide')
logger = get_logger('dashboard')

@st.cache_data(ttl=60, show_spinner=False)
def fetch(path, params, paged=True):
    client = Client(API_URL)
    return client.all(path, **params) if paged else client.get(path, **params)

def data(path, numeric=(), **params):
    return frame(fetch(path, params), numeric)

def table(df, key):
    st.dataframe(df, hide_index=True, use_container_width=True)
    st.download_button('Download CSV', df.to_csv(index=False).encode('utf-8'), key+'.csv', 'text/csv', key=key)

def chart(fig):
    st.plotly_chart(fig, use_container_width=True)

def metrics(items):
    for col, (label,value) in zip(st.columns(len(items)), items): col.metric(label,value)

def require(df):
    if df.empty:
        st.info('No records for selected filters. Check the stored model, date and budget.')
        st.stop()

def main():
    st.sidebar.title('ATM-CashIQ')
    st.sidebar.caption('Cash intelligence • Synthetic data')
    page = st.sidebar.radio('Navigation', ['Executive Overview','ATM Network','Demand Forecasting','Cash Optimization','Replenishment Planning','Stockout Risk','Business Impact','Model Performance'])
    if st.sidebar.button('Refresh data'): fetch.clear()
    fetch('/health', {}, False)
    st.sidebar.success('API connected')
    models = data('/models', ('model_id','mae','rmse','wape'))
    require(models)
    ids = models.model_id.tolist()
    active = models.loc[models.is_active.astype(str).str.lower().isin(['true','1']), 'model_id'].tolist()
    model = st.sidebar.selectbox('Model', ids, index=ids.index(active[0]) if active else 0, format_func=lambda x: f'{x} — '+str(models.loc[models.model_id==x,'model_name'].iloc[0]))
    origin = st.sidebar.date_input('Forecast run / plan date', date.fromisoformat(DEFAULT_DATE))
    budget = st.sidebar.number_input('Weekly budget (INR)', min_value=0, value=DEFAULT_BUDGET, step=1000000)
    emergency = st.sidebar.checkbox('Emergency enabled', value=True)
    run = dict(model_id=int(model),forecast_run_date=origin.isoformat())
    scenario = dict(model_id=int(model),plan_date=origin.isoformat(),budget=int(budget),emergency_enabled=emergency)
    st.title(page)
    st.caption('ATM-CashIQ | Historical synthetic dataset • Not live bank operations')
    if page == 'Executive Overview':
        a = data('/atms')
        r = data('/recommendations', ('current_cash','recommended_refill','potential_excess_cash'), **run)
        s = fetch('/dashboard/summary',scenario,False)
        metrics([('Total ATMs',len(a)),('Current cash',inr(r.current_cash.sum()) if not r.empty else 'N/A'),('Recommended refill',inr(r.recommended_refill.sum()) if not r.empty else 'N/A'),('Potential excess',inr(r.potential_excess_cash.sum()) if not r.empty else 'N/A')])
        metrics([('Forecast demand',inr(s['forecast']['predicted_demand'])),('Risk records',s['risk']['atm_count']),('Mean stockout probability',percent(s['risk']['mean_probability_after'])),('Critical ATMs',s['risk']['critical_atms'] if s['risk']['critical_atms'] is not None else 'N/A')])
        f = data('/forecasts',('predicted_demand',),**run)
        if not f.empty: chart(px.line(f.groupby('forecast_date',as_index=False).predicted_demand.sum(),x='forecast_date',y='predicted_demand',markers=True,title='Network demand forecast (INR)'))
        if not r.empty: chart(px.bar(r.recommended_action.value_counts().rename_axis('action').reset_index(name='ATMs'),x='action',y='ATMs',title='Cash policy actions'))
    elif page == 'ATM Network':
        a = data('/atms',('latitude','longitude','max_cash_capacity','min_cash_threshold'))
        require(a)
        types = st.multiselect('Location type',sorted(a.location_type.unique()),default=sorted(a.location_type.unique()))
        statuses = st.multiselect('Status',sorted(a.atm_status.dropna().unique()),default=sorted(a.atm_status.dropna().unique()))
        a = a[a.location_type.isin(types)&a.atm_status.isin(statuses)]
        require(a)
        metrics([('ATMs',len(a)),('Total capacity',inr(a.max_cash_capacity.sum()))])
        geo = a.dropna(subset=['latitude','longitude'])
        if not geo.empty: chart(px.scatter_mapbox(geo,lat='latitude',lon='longitude',color='location_type',hover_name='atm_id',hover_data=['area_name'],zoom=9,mapbox_style='open-street-map',height=550))
        st.caption('Coordinates represent synthetic location data; multiple ATMs may share a location.')
        table(a,'atm_network')
    elif page == 'Demand Forecasting':
        a = data('/atms'); require(a)
        atm = st.selectbox('ATM',a.atm_id.tolist())
        start = st.date_input('History start',origin-timedelta(days=90))
        if start>origin: st.error('History start must precede run date'); st.stop()
        h = data(f'/atms/{atm}/history',('cash_demand',),start_date=start.isoformat(),end_date=origin.isoformat())
        f = data('/forecasts',('predicted_demand','lower_bound','upper_bound'),atm_id=atm,**run); require(f)
        f=f.sort_values('forecast_date'); fig=go.Figure()
        if not h.empty: fig.add_scatter(x=h.transaction_date,y=h.cash_demand,name='Actual demand')
        fig.add_scatter(x=f.forecast_date,y=f.upper_bound,line=dict(width=0),showlegend=False)
        fig.add_scatter(x=f.forecast_date,y=f.lower_bound,fill='tonexty',line=dict(width=0),name='Prediction interval')
        fig.add_scatter(x=f.forecast_date,y=f.predicted_demand,name='Forecast',mode='lines+markers')
        fig.update_layout(yaxis_title='Demand (INR)'); chart(fig); table(f,'forecast')
    elif page == 'Cash Optimization':
        r=data('/recommendations',('current_cash','recommended_cash','recommended_refill','potential_excess_cash','safety_stock'),**run); require(r)
        actions=st.multiselect('Action',sorted(r.recommended_action.unique()),default=sorted(r.recommended_action.unique())); r=r[r.recommended_action.isin(actions)]; require(r)
        metrics([(c.replace('_',' ').title(),inr(r[c].sum())) for c in ['current_cash','recommended_cash','recommended_refill','potential_excess_cash']])
        chart(px.bar(r.nlargest(15,'recommended_refill'),x='atm_id',y=['current_cash','recommended_cash'],barmode='group',title='Top 15 refill requirements: current vs target cash'))
        table(r,'recommendations')
    elif page == 'Replenishment Planning':
        r=data('/replenishment',('refill','unmet_demand','refill_cost','capacity','opening_cash'),**scenario); require(r)
        metrics([('Planned refill',inr(r.refill.sum())),('Budget utilization',percent(r.refill.sum()/budget if budget else None)),('Predicted unmet',inr(r.unmet_demand.sum())),('Refill cost',inr(r.refill_cost.sum()))])
        chart(px.bar(r.groupby('arrival_date',as_index=False)[['refill','unmet_demand']].sum(),x='arrival_date',y=['refill','unmet_demand'],barmode='group',title='Daily refill and predicted unmet demand'))
        atm=st.selectbox('ATM filter',['All']+sorted(r.atm_id.unique())); table(r if atm=='All' else r[r.atm_id==atm],'replenishment')
    elif page == 'Stockout Risk':
        r=data('/risk',('probability_before','probability_after','expected_unmet','expected_unmet_before','risk_score'),**scenario); require(r)
        metrics([('Mean before',percent(r.probability_before.mean())),('Mean after',percent(r.probability_after.mean())),('Expected unmet',inr(r.expected_unmet.sum())),('Critical ATMs',int((r.risk_level=='Critical').sum()))])
        chart(px.bar(r.risk_level.value_counts().rename_axis('risk').reset_index(name='ATMs'),x='risk',y='ATMs',color='risk',color_discrete_map={'Critical':'#ef4444','High':'#f97316','Medium':'#eab308','Low':'#22c55e'}))
        d=data('/risk/daily',('probability_after',),**scenario)
        if not d.empty: chart(px.imshow(d.pivot(index='atm_id',columns='arrival_date',values='probability_after'),zmin=0,zmax=1,color_continuous_scale='RdYlGn_r',aspect='auto',height=650,title='Daily stockout probability after planned refills'))
        levels=st.multiselect('Risk level',['Critical','High','Medium','Low'],default=['Critical','High','Medium','Low']); table(r[r.risk_level.isin(levels)].sort_values('risk_score',ascending=False),'risk')
    elif page == 'Business Impact':
        s=simulation_frame(fetch('/simulation',{})); require(s)
        periods=sorted(set(zip(s.start_date,s.end_date)),reverse=True); period=st.selectbox('Backtest period',periods,format_func=lambda x:f'{x[0]} — {x[1]}'); s=s[(s.start_date==period[0])&(s.end_date==period[1])].copy()
        s['label']=s.apply(lambda r:'Historical' if r.scenario=='historical' else inr(r.budget),axis=1)
        for col,title in [('fulfillment_pct','Demand fulfillment (%)'),('unmet','Unmet demand (INR)'),('refill_cost','Refill cost (INR)'),('opportunity_cost','Estimated opportunity cost (INR)')]:
            if col in s: chart(px.bar(s,x='label',y=col,color='scenario',title=title))
        st.caption('Historical simulation, not realized bank savings. Opportunity cost uses assumed rate.'); table(s,'simulation')
    else:
        st.caption('Registry metrics only; unregistered baseline and candidate models are not returned by the API.')
        chart(px.bar(models,x='model_name',y='wape',color='model_version',title='Registered model WAPE (%) — lower is better')); table(models,'models')

try:
    main()
except APIError as exc:
    logger.warning('Dashboard API failure: {}',exc)
    st.error(str(exc)+' — verify FastAPI is running and selected scenario exists.')
except Exception as exc:
    logger.error('Dashboard failure: {}',type(exc).__name__)
    st.error('Dashboard could not process the response. Check logs/dashboard.log and API schema.')
