from flask import Flask, render_template, jsonify, request
import pandas as pd, numpy as np
from datetime import datetime
from sklearn.ensemble import IsolationForest
from config import config
from models.fee_optimizer import suggest_fees

app = Flask(__name__)
app.config.from_object(config)

def load_df():
    df = pd.read_csv(app.config['DATA_PATH'], parse_dates=['timestamp'])
    return df

def apply_filters(df, args):
    if args.get('from'):
        df = df[df['timestamp'] >= pd.to_datetime(args.get('from'))]
    if args.get('to'):
        df = df[df['timestamp'] <= pd.to_datetime(args.get('to')) + pd.Timedelta(days=1)]
    for col, arg in [('origin_country','origin'),('dest_country','dest'),
                     ('provider','provider'),('method','method'),('status','status')]:
        val = args.get(arg)
        if val:
            df = df[df[col]==val]
    return df

@app.route('/')
def index():
    return render_template('index.html')

@app.get('/api/meta')
def api_meta():
    df = load_df()
    return jsonify({
        "origins": sorted(df['origin_country'].unique().tolist()),
        "dests": sorted(df['dest_country'].unique().tolist()),
        "providers": sorted(df['provider'].unique().tolist()),
        "methods": sorted(df['method'].unique().tolist())
    })

@app.get('/api/metrics')
def api_metrics():
    df = apply_filters(load_df(), request.args)
    total_volume = float(df['amount_src'].sum())
    avg_fee_pct = (df['fee'].sum()/max(total_volume,1e-9))*100
    avg_spread_bps = float(df['fx_spread_bps'].mean())
    success_rate = (df['status'].eq('completed').mean()) if len(df) else 0.0
    return jsonify({
        "total_volume": total_volume,
        "total_volume_fmt": f"${total_volume:,.0f}",
        "avg_fee_pct": avg_fee_pct,
        "avg_spread_bps": avg_spread_bps,
        "success_rate": success_rate
    })

@app.get('/api/timeseries')
def api_timeseries():
    df = apply_filters(load_df(), request.args)
    if df.empty:
        return jsonify({"labels": [], "volume": [], "fees": []})
    g = df.set_index('timestamp').resample('W').agg({'amount_src':'sum','fee':'sum'}).reset_index()
    g['label'] = g['timestamp'].dt.strftime('%Y-%m-%d')
    return jsonify({
        "labels": g['label'].tolist(),
        "volume": g['amount_src'].round(2).tolist(),
        "fees": g['fee'].round(2).tolist()
    })

@app.get('/api/corridors')
def api_corridors():
    df = apply_filters(load_df(), request.args)
    if df.empty:
        return jsonify({"labels": [], "volume": []})
    g = df.assign(corridor=df['origin_country']+'→'+df['dest_country']).groupby('corridor')['amount_src'].sum().sort_values(ascending=False).head(10)
    return jsonify({"labels": g.index.tolist(), "volume": g.round(2).tolist()})

@app.get('/api/providers')
def api_providers():
    df = apply_filters(load_df(), request.args)
    if df.empty:
        return jsonify({"labels": [], "volume": []})
    g = df.groupby('provider')['amount_src'].sum().sort_values(ascending=False).head(10)
    return jsonify({"labels": g.index.tolist(), "volume": g.round(2).tolist()})

@app.get('/api/anomalies')
def api_anomalies():
    df = apply_filters(load_df(), request.args)
    if df.empty:
        return jsonify({"rows": []})
    # Features for anomaly detection
    X = df[['amount_src','fee','fx_spread_bps','sla_hours','actual_hours']].copy()
    X = X.fillna(0.0)
    model = IsolationForest(n_estimators=150, contamination=0.06, random_state=42)
    scores = -model.fit_predict(X)  # 2 for outliers, 1 for inliers
    score_cont = model.decision_function(X) * -1  # higher => more anomalous
    df = df.assign(anom_score=(score_cont - score_cont.min())/(score_cont.max()-score_cont.min()+1e-9))
    top = df.sort_values('anom_score', ascending=False).head(15)
    rows = []
    for _, r in top.iterrows():
        rows.append({
            "payment_id": r['payment_id'],
            "date": r['timestamp'].strftime('%Y-%m-%d'),
            "corridor": f"{r['origin_country']}→{r['dest_country']}",
            "amount": f"${r['amount_src']:,.2f}",
            "fee": f"${r['fee']:,.2f}",
            "spread_bps": round(float(r['fx_spread_bps']),1),
            "delay_h": round(float(r['actual_hours']),1),
            "status": r['status'],
            "score": float(r['anom_score'])
        })
    return jsonify({"rows": rows})

@app.get('/api/insights')
def api_insights():
    df = apply_filters(load_df(), request.args)
    if df.empty:
        return jsonify({"fee_suggestions": [], "hot_corridors": []})
    # Fee suggestions (heuristic p25)
    recs = suggest_fees(df, top_n=8)
    fee_suggestions = [r.__dict__ for r in recs]
    # Hot corridors: where anomaly score is high
    X = df[['amount_src','fee','fx_spread_bps','sla_hours','actual_hours']].fillna(0.0)
    model = IsolationForest(n_estimators=150, contamination=0.06, random_state=42)
    score = model.fit_predict(X)
    scored = df.assign(is_outlier=(score==-1), corridor=df['origin_country']+'→'+df['dest_country'])
    watch = (scored.groupby('corridor')['is_outlier'].mean()
             .sort_values(ascending=False).head(5))
    return jsonify({
        "fee_suggestions": fee_suggestions,
        "hot_corridors": watch.index.tolist()
    })

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
