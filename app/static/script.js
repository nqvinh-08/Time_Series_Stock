//tim kiem
const formSearch =document.querySelector("#form-search");

if(formSearch){

    formSearch.addEventListener("submit",(e) =>{ 

        e.preventDefault(); //ngan chan su kien submit mac dinh

        const fromDate = document.getElementById("fromDate").value;
        const toDate = document.getElementById("toDate").value;

        let url = new URL(window.location.href);

        // set fromDate
        if (fromDate) {
            url.searchParams.set("fromDate", fromDate);
        } else {
            url.searchParams.delete("fromDate");
        }
        // set toDate
        if (toDate) {
            url.searchParams.set("toDate", toDate);
        } else {
            url.searchParams.delete("toDate");
        }

        window.location.href = url.href;
    })
}

let historyChart = null;
let backtestChart = null;

async function fetchJSON(url) {
  const res = await fetch(url);
  if (res.status === 401) {
    window.location.href = "/login";
    return null;
  }
  return res.json();
}

async function initSymbols() {
  const data = await fetchJSON("/proxy/symbols");
  const select = document.getElementById("symbolSelect");
  const symbols = (data && data.symbols && data.symbols.length) ? data.symbols : ["AAPL"];
  select.innerHTML = symbols.map((s) => `<option value="${s}">${s}</option>`).join("");
}

function renderLiveCards(forecasts) {
  const container = document.getElementById("liveCards");
  if (!forecasts || forecasts.length === 0) {
    container.innerHTML = `<div class="card">Chưa có dữ liệu dự báo live T+1. Hãy chạy pipeline forecasting trước.</div>`;
    return;
  }
  container.innerHTML = forecasts.map((item) => {
    const pct = (item.predicted_return * 100).toFixed(2);
    const cls = item.predicted_return >= 0 ? "pos" : "neg";
    const sign = item.predicted_return >= 0 ? "+" : "";
    return `
      <div class="card">
        <h3>${item.model_name}</h3>
        <div class="price">$${Number(item.predicted_close).toFixed(2)}</div>
        <div class="${cls}" style="font-weight:600; margin:4px 0;">${sign}${pct}% so với $${Number(item.base_close).toFixed(2)}</div>
        <div style="color:#94a3b8; font-size:0.8rem;">Phiên gốc: ${item.as_of_date} → T+1: ${item.target_date}</div>
      </div>
    `;
  }).join("");
}

function renderHistoryChart(stocks) {
  const ctx = document.getElementById("historyChart").getContext("2d");
  if (historyChart) historyChart.destroy();
  historyChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: stocks.map((r) => r.date),
      datasets: [{
        label: "Close Price",
        data: stocks.map((r) => r.close),
        borderColor: "#38bdf8",
        borderWidth: 2,
        pointRadius: 0,
      }],
    },
    options: { responsive: true, plugins: { legend: { labels: { color: "#f8fafc" } } } },
  });
}

function renderBacktestChart(series, modelName) {
  const ctx = document.getElementById("backtestChart").getContext("2d");
  if (backtestChart) backtestChart.destroy();
  backtestChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: series.map((r) => r.target_date),
      datasets: [
        {
          label: "Giá thực tế",
          data: series.map((r) => r.actual_close),
          borderColor: "#22c55e",
          borderWidth: 2,
          pointRadius: 0,
        },
        {
          label: `Dự báo (${modelName})`,
          data: series.map((r) => r.predicted_close),
          borderColor: "#f59e0b",
          borderDash: [5, 5],
          borderWidth: 2,
          pointRadius: 0,
        },
      ],
    },
    options: { responsive: true, plugins: { legend: { labels: { color: "#f8fafc" } } } },
  });
}

function renderComparisonTable(rows) {
  const tbody = document.getElementById("comparisonBody");
  if (!rows || rows.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="color:#94a3b8;">Chưa có kết quả so sánh mô hình.</td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map((r) => `
    <tr>
      <td><strong>${r.model_name}</strong></td>
      <td>${r.n_predictions}</td>
      <td>${r.mae}</td>
      <td>${r.rmse}</td>
      <td>${r.mape_pct}%</td>
      <td>${r.r2_price ?? "-"}</td>
      <td>${r.directional_accuracy_pct}%</td>
    </tr>
  `).join("");
}

async function loadDashboard() {
  const symbol = document.getElementById("symbolSelect").value;
  const modelName = document.getElementById("modelSelect").value;
  const fromDate = document.getElementById("fromDate").value;
  const toDate = document.getElementById("toDate").value;

  const qs = new URLSearchParams({ symbol });
  if (fromDate) qs.append("fromDate", fromDate);
  if (toDate) qs.append("toDate", toDate);

  const [stocksRes, liveRes, compRes, btRes] = await Promise.all([
    fetchJSON(`/proxy/stocks?${qs.toString()}`),
    fetchJSON(`/proxy/forecasts/live?symbol=${symbol}`),
    fetchJSON(`/proxy/forecasts/comparison?symbol=${symbol}`),
    fetchJSON(`/proxy/forecasts/backtest/${symbol}?model_name=${modelName}`),
  ]);

  if (stocksRes) renderHistoryChart(stocksRes.stocks || []);
  if (liveRes) renderLiveCards(liveRes.forecasts || []);
  if (compRes) renderComparisonTable(compRes.comparison || []);
  if (btRes) renderBacktestChart(btRes.series || [], modelName);
}

document.getElementById("refreshBtn").addEventListener("click", loadDashboard);
document.getElementById("symbolSelect").addEventListener("change", loadDashboard);
document.getElementById("modelSelect").addEventListener("change", loadDashboard);

(async () => {
  await initSymbols();
  await loadDashboard();
})();
