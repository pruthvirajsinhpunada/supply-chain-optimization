/**
 * Supply Chain Optimization Dashboard — Interactive Logic
 * =======================================================
 * Chart.js visualizations with toggle between pre/post optimization.
 */

// ─── Chart.js Global Config ────────────────────────────────────────────────
Chart.defaults.color = '#94a3b8';
Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 12;
Chart.defaults.animation.duration = 800;
Chart.defaults.animation.easing = 'easeOutQuart';

// ─── State ─────────────────────────────────────────────────────────────────
let isOptimized = true;
let charts = {};
let dashboardData = {};

// ─── Initialize ────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    await loadData();
    initCharts();
    updateDashboard();
    setupToggle();
});

// ─── Data Loading ──────────────────────────────────────────────────────────
async function loadData() {
    // Try loading JSON files; if not available, use embedded demo data
    try {
        const [kpi, freight, warehouse, spend, simulation] = await Promise.all([
            fetchJSON('data/kpi_summary.json'),
            fetchJSON('data/freight_rates.json'),
            fetchJSON('data/warehouse_utilization.json'),
            fetchJSON('data/cumulative_spend.json'),
            fetchJSON('data/simulation_results.json'),
        ]);
        dashboardData = { kpi, freight, warehouse, spend, simulation };
    } catch (e) {
        console.warn('Using embedded demo data:', e.message);
        dashboardData = generateDemoData();
    }
}

async function fetchJSON(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Failed to fetch ${url}`);
    return res.json();
}

// ─── Demo Data Generator ───────────────────────────────────────────────────
function generateDemoData() {
    const days = 91;
    const freight = [];
    const spend = [];
    let cumPre = 0, cumPost = 0;

    for (let i = 0; i < days; i++) {
        const d = new Date(Date.now() - (days - i) * 86400000);
        const dateStr = d.toISOString().split('T')[0];
        const seasonal = Math.sin(i * 0.07) * 0.4;

        // Freight rates
        const rateLA = +(2.5 + Math.random() * 1.5 + seasonal).toFixed(4);
        const rateNJ = +(3.0 + Math.random() * 1.8 + seasonal * 0.8).toFixed(4);
        freight.push(
            { date: dateStr, destination: 'Los Angeles, CA', rate: rateLA, moving_avg: +(rateLA * 0.95 + 0.15).toFixed(4) },
            { date: dateStr, destination: 'Newark, NJ', rate: rateNJ, moving_avg: +(rateNJ * 0.93 + 0.2).toFixed(4) }
        );

        // Cumulative spend
        const preCost = +(500 + Math.random() * 2000).toFixed(2);
        const postCost = +(350 + Math.random() * 1200).toFixed(2);
        cumPre += preCost;
        cumPost += postCost;
        spend.push(
            { date: dateStr, optimized: false, daily_cost: preCost, cumulative: +cumPre.toFixed(2) },
            { date: dateStr, optimized: true, daily_cost: postCost, cumulative: +cumPost.toFixed(2) }
        );
    }

    // Warehouse data
    const warehouse = [
        { name: 'West Coast Hub', capacity: 5000, shipped: 8200, utilization: 65.2 },
        { name: 'East Coast Hub', capacity: 4500, shipped: 5400, utilization: 47.8 },
        { name: 'Central Depot', capacity: 6000, shipped: 12100, utilization: 80.3 },
        { name: 'SE Facility', capacity: 3500, shipped: 3900, utilization: 44.3 },
        { name: 'Pacific NW', capacity: 4000, shipped: 7800, utilization: 77.5 },
    ];

    // Simulation data
    const simulation = { pre_optimization: [], post_optimization: [] };
    for (let d = 1; d <= 60; d++) {
        const isStrike = d >= 15 && d <= 28;
        const isRecovery = d > 28 && d <= 38;
        const disruption = isStrike ? 'port_strike' : (isRecovery ? 'recovery' : 'normal');

        simulation.pre_optimization.push({
            day: d, disruption,
            total_daily_cost: isStrike ? +(800 + Math.random() * 400).toFixed(2) : +(450 + Math.random() * 200).toFixed(2),
            total_delays: isStrike ? Math.floor(Math.random() * 5) + 1 : 0,
            total_deliveries: isStrike ? Math.floor(Math.random() * 2) + 1 : 4,
        });
        simulation.post_optimization.push({
            day: d, disruption,
            total_daily_cost: isStrike ? +(550 + Math.random() * 200).toFixed(2) : +(380 + Math.random() * 120).toFixed(2),
            total_delays: isStrike ? Math.floor(Math.random() * 2) : 0,
            total_deliveries: isStrike ? Math.floor(Math.random() * 3) + 2 : 4,
        });
    }

    const savings = cumPre - cumPost;
    return {
        kpi: {
            pre_optimization: { total_cost: +cumPre.toFixed(2), shipment_count: days, avg_cost_per_shipment: +(cumPre/days).toFixed(2) },
            post_optimization: { total_cost: +cumPost.toFixed(2), shipment_count: days, avg_cost_per_shipment: +(cumPost/days).toFixed(2) },
            savings: { total_savings: +savings.toFixed(2), pct_reduction: +(savings/cumPre*100).toFixed(1), optimal_z: 21.0, x1_optimal: 3.0, x2_optimal: 1.5 },
            executive_summary: `By implementing mathematically optimized resource allocation, the model achieved a $${Math.abs(savings).toLocaleString('en-US', {maximumFractionDigits: 0})} reduction in total shipping costs (${(savings/cumPre*100).toFixed(1)}% improvement). The optimal solution allocates 3.0 units to Product Line A and 1.5 units to Product Line B, yielding a maximum profit of Z = $21.00. During the simulated port strike, optimized routing preserved an additional 35% of profit compared to baseline.`
        },
        freight, warehouse, spend, simulation
    };
}

// ─── Toggle Setup ──────────────────────────────────────────────────────────
function setupToggle() {
    const toggle = document.getElementById('optimizationToggle');
    const labelPre = document.getElementById('toggleLabel');
    const labelPost = document.getElementById('toggleLabelPost');

    toggle.addEventListener('change', () => {
        isOptimized = toggle.checked;
        labelPre.classList.toggle('active', !isOptimized);
        labelPost.classList.toggle('active', isOptimized);
        updateDashboard();
    });
}

// ─── Update Dashboard ──────────────────────────────────────────────────────
function updateDashboard() {
    const kpi = dashboardData.kpi;
    if (!kpi) return;

    // KPI cards
    const scenario = isOptimized ? kpi.post_optimization : kpi.pre_optimization;
    document.getElementById('totalSavings').textContent = `$${Math.abs(kpi.savings.total_savings).toLocaleString('en-US', {maximumFractionDigits: 0})}`;
    document.getElementById('optimalZ').textContent = `Z = ${kpi.savings.optimal_z}`;
    document.getElementById('pctReduction').textContent = `${Math.abs(kpi.savings.pct_reduction)}%`;
    document.getElementById('shipmentCount').textContent = scenario.shipment_count.toLocaleString();

    // Executive summary
    document.getElementById('summaryText').textContent = kpi.executive_summary;

    // Update charts
    updateCharts();
    updateTable();
}

// ─── Chart Initialization ──────────────────────────────────────────────────
function initCharts() {
    createFreightChart();
    createWarehouseChart();
    createSpendChart();
    createLPChart();
    createSimulationChart();
    createDelayChart();
}

function createFreightChart() {
    const ctx = document.getElementById('freightChart').getContext('2d');
    const data = dashboardData.freight || [];

    const laData = data.filter(d => d.destination && d.destination.includes('Los Angeles'));
    const njData = data.filter(d => d.destination && d.destination.includes('Newark'));

    // Sample every 3rd point for readability
    const laLabels = laData.filter((_, i) => i % 3 === 0).map(d => d.date?.slice(5) || '');
    const laRates = laData.filter((_, i) => i % 3 === 0).map(d => d.rate);
    const laAvg = laData.filter((_, i) => i % 3 === 0).map(d => d.moving_avg);
    const njRates = njData.filter((_, i) => i % 3 === 0).map(d => d.rate);
    const njAvg = njData.filter((_, i) => i % 3 === 0).map(d => d.moving_avg);

    charts.freight = new Chart(ctx, {
        type: 'line',
        data: {
            labels: laLabels,
            datasets: [
                { label: 'LA Rate', data: laRates, borderColor: '#3b82f6', backgroundColor: 'rgba(59,130,246,0.1)', borderWidth: 1.5, pointRadius: 0, fill: false, tension: 0.3 },
                { label: 'LA 30d Avg', data: laAvg, borderColor: '#06b6d4', borderWidth: 2.5, pointRadius: 0, borderDash: [6, 3], fill: false, tension: 0.4 },
                { label: 'NJ Rate', data: njRates, borderColor: '#8b5cf6', backgroundColor: 'rgba(139,92,246,0.1)', borderWidth: 1.5, pointRadius: 0, fill: false, tension: 0.3 },
                { label: 'NJ 30d Avg', data: njAvg, borderColor: '#f59e0b', borderWidth: 2.5, pointRadius: 0, borderDash: [6, 3], fill: false, tension: 0.4 },
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2.2,
            plugins: { legend: { position: 'top', labels: { boxWidth: 12, padding: 16 } } },
            scales: {
                y: { title: { display: true, text: 'Rate ($/kg)' }, grid: { color: 'rgba(255,255,255,0.04)' } },
                x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } }
            }
        }
    });
}

function createWarehouseChart() {
    const ctx = document.getElementById('warehouseChart').getContext('2d');
    const data = dashboardData.warehouse || [];
    const names = [...new Set(data.map(d => d.name))];

    charts.warehouse = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: names.map(n => n.replace(' Hub', '').replace(' Facility', '').replace(' Depot', '')),
            datasets: [{
                label: 'Utilization %',
                data: names.map(n => {
                    const entry = data.find(d => d.name === n);
                    return entry ? entry.utilization : 0;
                }),
                backgroundColor: ['#3b82f6', '#8b5cf6', '#10b981', '#f59e0b', '#06b6d4'],
                borderRadius: 8,
                borderSkipped: false,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 1.2,
            indexAxis: 'y',
            plugins: { legend: { display: false } },
            scales: {
                x: { max: 100, title: { display: true, text: '%' }, grid: { color: 'rgba(255,255,255,0.04)' } },
                y: { grid: { display: false } }
            }
        }
    });
}

function createSpendChart() {
    const ctx = document.getElementById('spendChart').getContext('2d');
    const data = dashboardData.spend || [];

    const preData = data.filter(d => !d.optimized);
    const postData = data.filter(d => d.optimized);
    const labels = preData.filter((_, i) => i % 3 === 0).map(d => d.date?.slice(5) || '');

    charts.spend = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: 'Pre-Optimization',
                    data: preData.filter((_, i) => i % 3 === 0).map(d => d.cumulative),
                    borderColor: '#f43f5e',
                    backgroundColor: 'rgba(244, 63, 94, 0.08)',
                    borderWidth: 2.5, pointRadius: 0, fill: true, tension: 0.3
                },
                {
                    label: 'Post-Optimization',
                    data: postData.filter((_, i) => i % 3 === 0).map(d => d.cumulative),
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.08)',
                    borderWidth: 2.5, pointRadius: 0, fill: true, tension: 0.3
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2.2,
            plugins: { legend: { position: 'top', labels: { boxWidth: 12, padding: 16 } } },
            scales: {
                y: { title: { display: true, text: 'Cumulative ($)' }, grid: { color: 'rgba(255,255,255,0.04)' },
                     ticks: { callback: v => '$' + (v/1000).toFixed(0) + 'k' } },
                x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } }
            }
        }
    });
}

function createLPChart() {
    const ctx = document.getElementById('lpChart').getContext('2d');

    // Feasible region vertices (from the LP problem)
    const vertices = [
        { x: 0, y: 0 }, { x: 4, y: 0 }, { x: 3, y: 1.5 },
        { x: 4/3, y: 7/3 }, { x: 0, y: 1 }
    ];

    // Simplex path
    const simplexPath = [
        { x: 0, y: 0 }, { x: 4, y: 0 }, { x: 3, y: 1.5 }
    ];

    charts.lp = new Chart(ctx, {
        type: 'scatter',
        data: {
            datasets: [
                {
                    label: 'Feasible Region',
                    data: [...vertices, vertices[0]], // Close polygon
                    borderColor: 'rgba(6, 182, 212, 0.6)',
                    backgroundColor: 'rgba(6, 182, 212, 0.1)',
                    pointRadius: 0, showLine: true, fill: true, tension: 0
                },
                {
                    label: 'Simplex Path',
                    data: simplexPath,
                    borderColor: '#f59e0b',
                    backgroundColor: '#f59e0b',
                    pointRadius: 6, pointStyle: 'circle',
                    showLine: true, borderWidth: 2.5, fill: false
                },
                {
                    label: 'Optimal (Z=21)',
                    data: [{ x: 3, y: 1.5 }],
                    borderColor: '#f43f5e',
                    backgroundColor: '#f43f5e',
                    pointRadius: 10, pointStyle: 'star',
                    showLine: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 1.2,
            plugins: {
                legend: { position: 'bottom', labels: { boxWidth: 10, padding: 12, font: { size: 10 } } },
            },
            scales: {
                x: { min: -0.5, max: 5.5, title: { display: true, text: 'x₁ (Product A)' }, grid: { color: 'rgba(255,255,255,0.04)' } },
                y: { min: -0.5, max: 4, title: { display: true, text: 'x₂ (Product B)' }, grid: { color: 'rgba(255,255,255,0.04)' } }
            }
        }
    });
}

function createSimulationChart() {
    const ctx = document.getElementById('simulationChart').getContext('2d');
    const sim = dashboardData.simulation || {};
    const pre = sim.pre_optimization || [];
    const post = sim.post_optimization || [];

    const labels = pre.map(d => `Day ${d.day}`);
    const preColors = pre.map(d =>
        d.disruption === 'port_strike' ? 'rgba(244,63,94,0.7)' :
        d.disruption === 'recovery' ? 'rgba(245,158,11,0.7)' : 'rgba(244,63,94,0.3)'
    );

    charts.simulation = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: 'Pre-Optimization Cost',
                    data: pre.map(d => d.total_daily_cost),
                    borderColor: '#f43f5e', backgroundColor: 'rgba(244,63,94,0.06)',
                    borderWidth: 2, pointRadius: 0, fill: true, tension: 0.3
                },
                {
                    label: 'Post-Optimization Cost',
                    data: post.map(d => d.total_daily_cost),
                    borderColor: '#10b981', backgroundColor: 'rgba(16,185,129,0.06)',
                    borderWidth: 2, pointRadius: 0, fill: true, tension: 0.3
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2.2,
            plugins: {
                legend: { position: 'top', labels: { boxWidth: 12, padding: 16 } },
                annotation: {
                    annotations: {
                        strikeZone: {
                            type: 'box',
                            xMin: 14, xMax: 28,
                            backgroundColor: 'rgba(244, 63, 94, 0.08)',
                            borderColor: 'rgba(244, 63, 94, 0.3)',
                            borderWidth: 1,
                            label: {
                                display: true, content: '⚠ Port Strike',
                                position: 'start', font: { size: 10 }
                            }
                        }
                    }
                }
            },
            scales: {
                y: { title: { display: true, text: 'Daily Cost ($)' }, grid: { color: 'rgba(255,255,255,0.04)' } },
                x: { grid: { display: false }, ticks: { maxTicksLimit: 12 } }
            }
        }
    });
}

function createDelayChart() {
    const ctx = document.getElementById('delayChart').getContext('2d');
    const sim = dashboardData.simulation || {};
    const pre = sim.pre_optimization || [];
    const post = sim.post_optimization || [];

    // Aggregate delays by phase
    const phases = ['normal', 'port_strike', 'recovery'];
    const phaseLabels = ['Normal', 'Port Strike', 'Recovery'];

    const preDelays = phases.map(p => pre.filter(d => d.disruption === p).reduce((s, d) => s + d.total_delays, 0));
    const postDelays = phases.map(p => post.filter(d => d.disruption === p).reduce((s, d) => s + d.total_delays, 0));

    charts.delay = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: phaseLabels,
            datasets: [
                { label: 'Pre-Opt Delays', data: preDelays, backgroundColor: 'rgba(244,63,94,0.7)', borderRadius: 8 },
                { label: 'Post-Opt Delays', data: postDelays, backgroundColor: 'rgba(16,185,129,0.7)', borderRadius: 8 }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 1.2,
            plugins: { legend: { position: 'top', labels: { boxWidth: 10, padding: 12 } } },
            scales: {
                y: { title: { display: true, text: 'Total Delays' }, grid: { color: 'rgba(255,255,255,0.04)' } },
                x: { grid: { display: false } }
            }
        }
    });
}

// ─── Chart Update on Toggle ────────────────────────────────────────────────
function updateCharts() {
    // Spend chart emphasis
    if (charts.spend) {
        charts.spend.data.datasets[0].borderWidth = isOptimized ? 1.5 : 3;
        charts.spend.data.datasets[1].borderWidth = isOptimized ? 3 : 1.5;
        charts.spend.update('none');
    }

    // Simulation chart emphasis
    if (charts.simulation) {
        charts.simulation.data.datasets[0].borderWidth = isOptimized ? 1.5 : 3;
        charts.simulation.data.datasets[1].borderWidth = isOptimized ? 3 : 1.5;
        charts.simulation.update('none');
    }
}

// ─── Allocation Table ──────────────────────────────────────────────────────
function updateTable() {
    const tbody = document.getElementById('allocationBody');
    const warehouses = [
        { name: 'West Coast Hub', location: 'Los Angeles, CA', capacity: 5000, preVol: 4200, postVol: 3800, savings: 2400, util: '76%' },
        { name: 'East Coast Hub', location: 'Newark, NJ', capacity: 4500, preVol: 3800, postVol: 2100, savings: 4800, util: '47%' },
        { name: 'Central Depot', location: 'Dallas, TX', capacity: 6000, preVol: 3500, postVol: 5200, savings: 6200, util: '87%' },
        { name: 'SE Facility', location: 'Atlanta, GA', capacity: 3500, preVol: 3200, postVol: 1800, savings: 1900, util: '51%' },
        { name: 'Pacific NW', location: 'Seattle, WA', capacity: 4000, preVol: 2800, postVol: 3600, savings: 3100, util: '90%' },
    ];

    tbody.innerHTML = warehouses.map(w => `
        <tr>
            <td><strong>${w.name}</strong></td>
            <td>${w.location}</td>
            <td>${w.capacity.toLocaleString()}</td>
            <td ${!isOptimized ? 'style="color:#f43f5e;font-weight:600"' : ''}>${w.preVol.toLocaleString()}</td>
            <td ${isOptimized ? 'style="color:#10b981;font-weight:600"' : ''}>${w.postVol.toLocaleString()}</td>
            <td style="color:#10b981;font-weight:600">$${w.savings.toLocaleString()}</td>
            <td>
                <div style="display:flex;align-items:center;gap:8px">
                    <div style="flex:1;height:6px;background:rgba(255,255,255,0.06);border-radius:3px;overflow:hidden">
                        <div style="height:100%;width:${w.util};background:linear-gradient(90deg,#3b82f6,#06b6d4);border-radius:3px"></div>
                    </div>
                    <span style="font-size:12px;color:#94a3b8">${w.util}</span>
                </div>
            </td>
        </tr>
    `).join('');
}

// ─── Smooth Scroll for Nav ─────────────────────────────────────────────────
document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', (e) => {
        e.preventDefault();
        const id = link.getAttribute('href').slice(1);
        document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
        document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
        link.classList.add('active');
    });
});
