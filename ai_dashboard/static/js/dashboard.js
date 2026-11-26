async function fetchJSON(url){
  const params = new URLSearchParams(getFilters());
  const res = await fetch(url + "?" + params.toString());
  return await res.json();
}

function getFilters(){
  return {
    from: document.getElementById('fromDate').value || '',
    to: document.getElementById('toDate').value || '',
    origin: document.getElementById('origin').value || '',
    dest: document.getElementById('dest').value || '',
    provider: document.getElementById('provider').value || '',
    method: document.getElementById('method').value || '',
    status: document.getElementById('status').value || ''
  };
}

let tsChart, corridorChart, providerChart;

async function initFilters(){
  const meta = await fetchJSON('/api/meta');
  const setOpts = (id, arr) => {
    const el = document.getElementById(id);
    el.innerHTML = '<option value="">All</option>' + arr.map(v=>`<option>${v}</option>`).join('');
  };
  setOpts('origin', meta.origins);
  setOpts('dest', meta.dests);
  setOpts('provider', meta.providers);
  setOpts('method', meta.methods);
}

async function loadKpis(){
  const data = await fetchJSON('/api/metrics');
  document.getElementById('kpiVolume').innerText = data.total_volume_fmt;
  document.getElementById('kpiFeePct').innerText = data.avg_fee_pct.toFixed(2) + '%';
  document.getElementById('kpiSpread').innerText = data.avg_spread_bps.toFixed(1);
  document.getElementById('kpiSuccess').innerText = (data.success_rate*100).toFixed(1) + '%';
}

async function loadTs(){
  const data = await fetchJSON('/api/timeseries');
  const ctx = document.getElementById('tsChart');
  if(tsChart) tsChart.destroy();
  tsChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [
        { label: 'Volume', data: data.volume },
        { label: 'Fees', data: data.fees }
      ]
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position:'top' }}, scales: { x: { ticks: { maxRotation: 0 }}}}
  });
  ctx.parentElement.style.height = '360px';
}

async function loadCorridors(){
  const data = await fetchJSON('/api/corridors');
  const ctx = document.getElementById('corridorChart');
  if(corridorChart) corridorChart.destroy();
  corridorChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{ label: 'Volume', data: data.volume }]
    },
    options: { responsive: true, maintainAspectRatio: false }
  });
  ctx.parentElement.style.height = '300px';
}

async function loadProviders(){
  const data = await fetchJSON('/api/providers');
  const ctx = document.getElementById('providerChart');
  if(providerChart) providerChart.destroy();
  providerChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: data.labels,
      datasets: [{ label: 'Volume', data: data.volume }]
    },
    options: { responsive: true, maintainAspectRatio: false }
  });
  ctx.parentElement.style.height = '300px';
}

async function loadAnomalies(){
  const data = await fetchJSON('/api/anomalies');
  const tbody = document.getElementById('anomalyRows');
  tbody.innerHTML = data.rows.map(r=>`
    <tr>
      <td>${r.payment_id}</td>
      <td>${r.date}</td>
      <td>${r.corridor}</td>
      <td>${r.amount}</td>
      <td>${r.fee}</td>
      <td>${r.spread_bps}</td>
      <td>${r.delay_h}</td>
      <td><span class="badge text-bg-${r.status==='completed'?'success':(r.status==='failed'?'danger':'warning')}">${r.status}</span></td>
      <td>${r.score.toFixed(2)}</td>
    </tr>
  `).join('');
}

async function loadInsights(){
  const data = await fetchJSON('/api/insights');
  const el = document.getElementById('insights');
  el.innerHTML = `
    <ul>
      ${data.fee_suggestions.map(s=>`<li><b>${s.corridor}</b> / ${s.provider} / ${s.method}: Suggest ~${s.suggested_fee_bps} bps — ${s.rationale}</li>`).join('')}
      <li>High anomaly rate corridors (watchlist): ${data.hot_corridors.join(', ') || '—'}</li>
    </ul>
  `;
}

async function refreshAll(){
  await loadKpis();
  await loadTs();
  await loadCorridors();
  await loadProviders();
  await loadAnomalies();
  await loadInsights();
}

document.getElementById('applyFilters').addEventListener('click', refreshAll);

window.addEventListener('load', async () => {
  await initFilters();
  await refreshAll();
});
