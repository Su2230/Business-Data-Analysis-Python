import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title='E-Commerce Intelligence', page_icon='📊', layout='wide')
BASE = Path(__file__).resolve().parent
st.markdown('''<style>
.block-container {max-width: 1700px; padding: 2rem 2.5rem 2rem;}
[data-testid="stSidebar"] {border-right: 1px solid #dbe4ef;}
[data-testid="stMetric"] {border: 1px solid #dbe4ef; border-top: 3px solid #2563eb; border-radius: 10px; padding: 12px 14px; box-shadow: 0 2px 8px rgba(30,64,175,.06);}
[data-testid="stMetricValue"] {font-size: clamp(1.1rem, 1.65vw, 1.8rem); font-weight: 650;}
.bi-banner {background: linear-gradient(110deg,#12345b,#1d4ed8); color: white; border-radius: 14px; padding: 20px 24px; margin-bottom: 14px;}
.bi-banner h1 {color: white; font-size: 28px; margin: 0; padding: 0;}
.bi-banner p {color: #e0edff; margin: 6px 0 0; font-size: 14px;}

</style>''', unsafe_allow_html=True)

@st.cache_data
def load():
    tables = {n: pd.read_csv(BASE / 'data' / f'{n}.csv') for n in ['orders','customers','products','items','payments','refunds']}
    for n, col in [('orders','ordered_at'),('refunds','refunded_at'),('payments','paid_at')]:
        tables[n][col] = pd.to_datetime(tables[n][col], utc=True)
    tables['orders'] = tables['orders'].merge(tables['customers'][['customer_id','country_code','acquisition_channel','customer_segment']], on='customer_id', how='left', validate='many_to_one')
    return tables

try:
    data = load()
except Exception as e:
    st.error(f'数据读取失败：{e}')
    st.stop()
orders = data['orders']
start, end = orders.ordered_at.min().date(), orders.ordered_at.max().date()
st.sidebar.title('E-Commerce BI')
page = st.sidebar.radio('分析模块', ['经营总览','销售趋势','商品分析','客户分析','退款与支付','RFM 客户分层'])
dates = st.sidebar.date_input('订单日期（UTC）', (start,end), min_value=start,max_value=end)
countries = sorted(orders.country_code.dropna().unique())
selected = st.sidebar.multiselect('国家 / 地区（留空表示全部）', countries)
if len(dates) != 2:
    st.info('请选择完整的日期范围。'); st.stop()
a,b = dates
mask = (orders.ordered_at >= pd.Timestamp(a,tz='UTC')) & (orders.ordered_at < pd.Timestamp(b,tz='UTC')+pd.Timedelta(days=1))
if selected: mask &= orders.country_code.isin(selected)
orders = orders[mask].copy()
if orders.empty:
    st.warning('当前筛选范围没有订单。'); st.stop()
valid = orders[orders.order_status != 'cancelled'].copy()
completed = orders[orders.order_status == 'completed'].copy()
refunds = data['refunds'][data['refunds'].order_id.isin(valid.order_id)].copy()
payments = data['payments'][data['payments'].order_id.isin(orders.order_id)].copy()
total = len(orders); validcount = len(valid); gross = valid.order_total.sum(); refundamount = refunds.amount.sum()
net = gross-refundamount; aov = gross/validcount if validcount else 0
cancelrate = orders.order_status.eq('cancelled').mean()*100
refundrate = orders.order_status.isin(['refunded','partially_refunded']).mean()*100
st.markdown('<div class="bi-banner"><h1>E-Commerce Intelligence</h1><p>电商经营分析与客户价值洞察平台 · USD · 模拟数据集</p></div>', unsafe_allow_html=True)
st.caption(f'分析范围：{a} 至 {b} ｜ 市场：'+ ('、'.join(selected) if selected else '全部国家 / 地区'))
st.header(page)
st.caption('筛选按订单创建日期与客户国家执行；退款和支付包含这些订单的全部关联记录。')
COLORS = ['#2563eb','#0d9488','#64748b','#f59e0b','#8b5cf6','#ef4444']

LABELS = {'yearmonth':'月份','sales':'订单金额（USD）','orders':'订单数','aov':'客单价（USD）','growth':'环比（%）','yoy':'同比（%）','status':'订单状态','category':'品类','product_name':'商品名称','revenue':'商品收入（USD）','profit':'估算毛利润（USD）','margin':'毛利率（%）','quantity':'销量','country_code':'国家 / 地区','acquisition_channel':'获客渠道','customer_segment':'客户群体','customers':'客户数','amount':'金额（USD）','count':'记录数','refund_reason':'退款原因','payment_method':'支付方式','type':'客户类型'}
def chart(fig, height=360):
    for axis in (fig.layout.xaxis, fig.layout.yaxis):
        if axis.title.text in LABELS:
            axis.title.text = LABELS[axis.title.text]
    fig.update_layout(template='plotly_white', height=height, margin=dict(l=12,r=12,t=48,b=22), font=dict(size=13,color='#334155'), hoverlabel=dict(namelength=-1), title_font=dict(size=16,color='#16365b'), paper_bgcolor='#ffffff', plot_bgcolor='#ffffff', legend_title_text='')
    st.plotly_chart(fig, width='stretch')

def table(df, name):
    st.dataframe(df.round(2), width='stretch', hide_index=True, column_config={k:v for k,v in LABELS.items() if k in df.columns})
    st.download_button('下载 '+name, df.to_csv(index=False).encode('utf-8-sig'), file_name=name+'.csv', mime='text/csv', key=name)

def money(x): return f'${x:,.2f}'

def monthlydata():
    x = completed.assign(yearmonth=completed.ordered_at.dt.strftime('%Y-%m'))
    m = x.groupby('yearmonth').agg(sales=('order_total','sum'),orders=('order_id','nunique'))
    months = pd.period_range(a,b,freq='M').astype(str)
    m = m.reindex(months,fill_value=0).rename_axis('yearmonth').reset_index()
    m['aov'] = m.sales / m.orders.replace(0,np.nan)
    m['growth'] = (m.sales / m.sales.shift(1).replace(0,np.nan)-1)*100
    m['yoy'] = (m.sales / m.sales.shift(12).replace(0,np.nan)-1)*100
    full = pd.Series([(pd.Period(v,freq='M').start_time.date() >= a and pd.Period(v,freq='M').end_time.date() <= b) for v in m.yearmonth], index=m.index)
    m.loc[~(full & full.shift(1,fill_value=False)), 'growth'] = np.nan
    m.loc[~(full & full.shift(12,fill_value=False)), 'yoy'] = np.nan
    return m

if page == '经营总览':
    for cols, values in [(st.columns(4), [('全部订单',f'{total:,}'),('非取消订单',f'{validcount:,}'),('退款前订单金额',money(gross)),('退款后订单金额',money(net))]),(st.columns(4), [('平均订单金额',money(aov)),('取消率',f'{cancelrate:.2f}%'),('退款订单占比',f'{refundrate:.2f}%'),('退款金额',money(refundamount))])]:
        for col,(label,value) in zip(cols,values): col.metric(label,value)
    m = monthlydata()
    status = orders.order_status.value_counts().rename_axis('status').reset_index(name='orders')
    status['status'] = status.status.map({'completed':'已完成','cancelled':'已取消','refunded':'全额退款','partially_refunded':'部分退款'}).fillna(status.status)
    c1,c2 = st.columns([2,1])
    with c1: chart(px.area(m,x='yearmonth',y='sales',markers=True,title='已完成订单月度金额',color_discrete_sequence=COLORS), 310)
    with c2: chart(px.pie(status,names='status',values='orders',hole=.62,title='订单状态分布',color_discrete_sequence=COLORS), 310)
    c1,c2 = st.columns(2)
    market = completed.groupby('country_code',as_index=False).agg(sales=('order_total','sum')).nlargest(8,'sales').sort_values('sales')
    mix = data['items'][data['items'].order_id.isin(completed.order_id)].merge(data['products'][['product_id','category']],on='product_id',validate='many_to_one').groupby('category',as_index=False).agg(revenue=('line_total','sum')).sort_values('revenue')
    with c1: chart(px.bar(market,x='sales',y='country_code',orientation='h',title='主要市场 · 已完成订单金额',color_discrete_sequence=COLORS), 300)
    with c2: chart(px.bar(mix,x='revenue',y='category',orientation='h',title='品类贡献 · 折扣后商品收入',color_discrete_sequence=COLORS[1:]), 300)
    st.caption('月度趋势的首尾月份可能因日期筛选而不完整。')
    st.caption('退款后订单金额不是财务确认的净收入；平均订单金额按非取消订单退款前金额计算。')
elif page == '销售趋势':
    st.caption('本页统计已完成订单金额；不含退款状态及取消订单。部分月份可能因筛选而不完整；涉及不完整月份的环比、同比不计算。')
    m=monthlydata()
    chart(px.line(m,x='yearmonth',y='sales',markers=True,title='月度订单金额',color_discrete_sequence=COLORS))
    c1,c2=st.columns(2)
    with c1: chart(px.bar(m,x='yearmonth',y='orders',title='月度订单数量',color_discrete_sequence=COLORS))
    with c2: chart(px.line(m,x='yearmonth',y='aov',markers=True,title='月度客单价',color_discrete_sequence=COLORS[1:]))
    c1,c2=st.columns(2)
    with c1: chart(px.bar(m,x='yearmonth',y='growth',title='环比 (%)',color_discrete_sequence=COLORS))
    with c2: chart(px.line(m,x='yearmonth',y='yoy',markers=True,title='同比 (%)',color_discrete_sequence=COLORS[1:]))
    table(m,'monthly')
elif page == '商品分析':
    x=data['items'][data['items'].order_id.isin(completed.order_id)].merge(data['products'][['product_id','product_name','category','unit_cost']],on='product_id',validate='many_to_one')
    if x.empty: st.info('没有已完成订单商品。'); st.stop()
    x['sales']=x.quantity*x.unit_price; x['revenue']=x.line_total; x['cost']=x.quantity*x.unit_cost; x['profit']=x.revenue-x.cost
    top=x.groupby(['product_id','product_name','category'],as_index=False).agg(sales=('sales','sum'),quantity=('quantity','sum')).nlargest(10,'sales')
    category=x.groupby('category',as_index=False).agg(revenue=('revenue','sum'),cost=('cost','sum'),profit=('profit','sum'),quantity=('quantity','sum'))
    category['margin']=category.profit/category.revenue.replace(0,np.nan)*100
    chart(px.bar(top.sort_values('sales'),x='sales',y='product_name',orientation='h',color='category',title='Top 10 商品（折扣前金额）',color_discrete_sequence=COLORS))
    c1,c2=st.columns(2)
    with c1: chart(px.pie(category,names='category',values='revenue',hole=.5,title='品类折扣后商品收入',color_discrete_sequence=COLORS))
    with c2: chart(px.bar(category,x='category',y='profit',color='margin',title='品类估算毛利润',color_continuous_scale='Teal'))
    fig=px.scatter(category,x='revenue',y='margin',size='quantity',color='category',text='category',title='品类经营价值矩阵',color_discrete_sequence=COLORS)
    fig.add_vline(x=category.revenue.mean(),line_dash='dash'); fig.add_hline(y=category.margin.mean(),line_dash='dash'); fig.update_traces(textposition='top center'); chart(fig)
    st.caption('仅已完成订单；毛利润按商品表单位成本估算，不含运营费用。')
    table(category,'category')
elif page == '客户分析':
    for field,title in [('country_code','国家与地区'),('acquisition_channel','获客渠道'),('customer_segment','客户群体')]:
        group=completed.groupby(field,as_index=False).agg(sales=('order_total','sum'),orders=('order_id','nunique'),customers=('customer_id','nunique')).sort_values('sales',ascending=False)
        group['aov']=group.sales/group.orders
        chart(px.bar(group,x=field,y='sales',color=field,hover_data=['orders','customers','aov'],title=title+' · 已完成订单金额',color_discrete_sequence=COLORS))
        table(group,field)
elif page == '退款与支付':
    c1,c2,c3=st.columns(3); c1.metric('退款金额',money(refundamount)); c2.metric('退款金额占比',f'{refundamount/gross*100 if gross else 0:.2f}%'); c3.metric('成功支付金额',money(payments.loc[payments.payment_status.eq('succeeded'),'amount'].sum()))
    reason=refunds.groupby('refund_reason',as_index=False).agg(amount=('amount','sum'),count=('refund_id','nunique'))
    rm=refunds.assign(yearmonth=refunds.refunded_at.dt.strftime('%Y-%m')).groupby('yearmonth',as_index=False).agg(amount=('amount','sum'))
    pay=payments.groupby('payment_method',as_index=False).agg(count=('payment_id','nunique'))
    c1,c2=st.columns(2)
    with c1: chart(px.bar(reason,x='count',y='refund_reason',orientation='h',color='amount',title='退款原因',color_continuous_scale='Oranges'))
    with c2: chart(px.pie(pay,names='payment_method',values='count',hole=.5,title='支付方式（全部尝试记录）',color_discrete_sequence=COLORS))
    chart(px.line(rm,x='yearmonth',y='amount',markers=True,title='退款发生月份趋势',color_discrete_sequence=['#ef4444']))
    table(reason,'refund_reasons')
else:
    if completed.empty: st.info('没有已完成订单，无法进行 RFM 分层。'); st.stop()
    today=pd.Timestamp(b,tz='UTC')+pd.Timedelta(days=1)
    rfm=completed.groupby('customer_id',as_index=False).agg(R=('ordered_at',lambda x:(today-x.max()).days),F=('order_id','nunique'),M=('order_total','sum'))
    rfm['Rscore']=(rfm.R<=rfm.R.median()).astype(int); rfm['Fscore']=(rfm.F>=rfm.F.median()).astype(int); rfm['Mscore']=(rfm.M>=rfm.M.median()).astype(int)
    labels={'111':'High Value','110':'Active','101':'Potential High Value','100':'Recent Low Frequency','011':'At Risk High Value','010':'At Risk','001':'Dormant High Spend','000':'Low Value'}
    rfm['type']=(rfm.Rscore.astype(str)+rfm.Fscore.astype(str)+rfm.Mscore.astype(str)).map(labels)
    group=rfm.groupby('type',as_index=False).agg(customers=('customer_id','nunique'),sales=('M','sum'),frequency=('F','mean'),recency=('R','mean'))
    st.caption(f'基准日期：{today.date()}；以当前筛选范围内已完成订单计算，中位数规则分层（非流失预测）。')
    c1,c2=st.columns(2)
    with c1: chart(px.bar(group.sort_values('customers'),x='customers',y='type',orientation='h',color='sales',title='客户价值分层',color_continuous_scale='Blues'))
    with c2: chart(px.treemap(group,path=['type'],values='sales',color='customers',title='客户消费贡献',color_continuous_scale='Teal'))
    table(group,'rfm_summary'); table(rfm,'rfm_customers')
    with st.expander('客户分层说明与运营建议'):
        st.dataframe(pd.DataFrame({'客户类型':list(labels.values()),'建议':['重点维护','提升消费金额','提高复购频率','培养消费习惯','优先召回','促进重新消费','定向唤醒','低成本维护']}),hide_index=True,width='stretch')
