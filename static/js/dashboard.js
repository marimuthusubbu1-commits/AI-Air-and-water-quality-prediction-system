/**
 * Dashboard & Analytics Visualization Script
 * Powered by Chart.js 4.x
 */

let aqiChartInstance = null;
let wqiChartInstance = null;
let airDistChartInstance = null;
let waterDistChartInstance = null;

// Category Color Palettes
const AIR_CATEGORY_COLORS = {
  'Good': '#10b981',
  'Moderate': '#f59e0b',
  'Unhealthy for Sensitive Groups': '#f97316',
  'Unhealthy': '#ef4444',
  'Very Unhealthy': '#8b5cf6',
  'Hazardous': '#9f1239'
};

const WATER_CATEGORY_COLORS = {
  'Excellent': '#0ea5e9',
  'Good': '#10b981',
  'Poor': '#f59e0b',
  'Very Poor': '#f97316',
  'Unsuitable for Drinking': '#ef4444'
};

// Chart Default Typography & Grid Styles
Chart.defaults.color = '#AFC0D0';
Chart.defaults.font.family = "'Inter', system-ui, sans-serif";

/**
 * Initializes and renders all 4 dashboard charts with provided data.
 */
function initDashboardCharts(data) {
  if (!data) return;

  // 1. AQI Trend Line Chart
  const aqiCtx = document.getElementById('aqiTrendChart');
  if (aqiCtx) {
    const labels = data.air_trend.map(item => {
      const d = new Date(item.timestamp);
      return isNaN(d) ? item.timestamp : d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    });
    const values = data.air_trend.map(item => item.aqi);

    if (aqiChartInstance) aqiChartInstance.destroy();

    const gradient = aqiCtx.getContext('2d').createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, 'rgba(16, 185, 129, 0.45)');
    gradient.addColorStop(1, 'rgba(16, 185, 129, 0.0)');

    aqiChartInstance = new Chart(aqiCtx, {
      type: 'line',
      data: {
        labels: labels.length ? labels : ['No Data'],
        datasets: [{
          label: 'Air Quality Index (AQI)',
          data: values.length ? values : [0],
          borderColor: '#10b981',
          borderWidth: 2.5,
          backgroundColor: gradient,
          fill: true,
          tension: 0.35,
          pointBackgroundColor: '#10b981',
          pointBorderColor: '#0b1320',
          pointBorderWidth: 2,
          pointRadius: 4,
          pointHoverRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: 'rgba(16, 28, 46, 0.95)',
            titleColor: '#fff',
            bodyColor: '#f1f5f9',
            borderColor: 'rgba(255, 255, 255, 0.1)',
            borderWidth: 1,
            padding: 10,
            callbacks: {
              afterLabel: function(context) {
                const item = data.air_trend[context.dataIndex];
                return item ? `Category: ${item.category}` : '';
              }
            }
          }
        },
        scales: {
          x: {
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            ticks: { maxRotation: 45, minRotation: 0 }
          },
          y: {
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            suggestedMin: 0,
            suggestedMax: 250,
            title: { display: true, text: 'AQI Value', color: '#AFC0D0' }
          }
        }
      }
    });
  }

  // 2. WQI Trend Line Chart
  const wqiCtx = document.getElementById('wqiTrendChart');
  if (wqiCtx) {
    const labels = data.water_trend.map(item => {
      const d = new Date(item.timestamp);
      return isNaN(d) ? item.timestamp : d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    });
    const values = data.water_trend.map(item => item.wqi);

    if (wqiChartInstance) wqiChartInstance.destroy();

    const gradient = wqiCtx.getContext('2d').createLinearGradient(0, 0, 0, 300);
    gradient.addColorStop(0, 'rgba(14, 165, 233, 0.45)');
    gradient.addColorStop(1, 'rgba(14, 165, 233, 0.0)');

    wqiChartInstance = new Chart(wqiCtx, {
      type: 'line',
      data: {
        labels: labels.length ? labels : ['No Data'],
        datasets: [{
          label: 'Water Quality Index (WQI)',
          data: values.length ? values : [0],
          borderColor: '#0ea5e9',
          borderWidth: 2.5,
          backgroundColor: gradient,
          fill: true,
          tension: 0.35,
          pointBackgroundColor: '#0ea5e9',
          pointBorderColor: '#0b1320',
          pointBorderWidth: 2,
          pointRadius: 4,
          pointHoverRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: 'rgba(16, 28, 46, 0.95)',
            titleColor: '#fff',
            bodyColor: '#f1f5f9',
            borderColor: 'rgba(255, 255, 255, 0.1)',
            borderWidth: 1,
            padding: 10,
            callbacks: {
              afterLabel: function(context) {
                const item = data.water_trend[context.dataIndex];
                return item ? `Category: ${item.category}` : '';
              }
            }
          }
        },
        scales: {
          x: {
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            ticks: { maxRotation: 45, minRotation: 0 }
          },
          y: {
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            suggestedMin: 0,
            suggestedMax: 120,
            title: { display: true, text: 'WQI Value', color: '#AFC0D0' }
          }
        }
      }
    });
  }

  // 3. Air Quality Category Breakdown (Doughnut Chart)
  const airDistCtx = document.getElementById('airDistChart');
  if (airDistCtx) {
    const airLabels = Object.keys(data.air_distribution);
    const airCounts = Object.values(data.air_distribution);
    const airColors = airLabels.map(l => AIR_CATEGORY_COLORS[l] || '#AFC0D0');

    if (airDistChartInstance) airDistChartInstance.destroy();

    airDistChartInstance = new Chart(airDistCtx, {
      type: 'doughnut',
      data: {
        labels: airLabels,
        datasets: [{
          data: airCounts,
          backgroundColor: airColors,
          borderColor: '#101c2e',
          borderWidth: 2,
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '68%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: { boxWidth: 12, padding: 12, font: { size: 11 } }
          }
        }
      }
    });
  }

  // 4. Water Quality Category Breakdown (Doughnut Chart)
  const waterDistCtx = document.getElementById('waterDistChart');
  if (waterDistCtx) {
    const waterLabels = Object.keys(data.water_distribution);
    const waterCounts = Object.values(data.water_distribution);
    const waterColors = waterLabels.map(l => WATER_CATEGORY_COLORS[l] || '#AFC0D0');

    if (waterDistChartInstance) waterDistChartInstance.destroy();

    waterDistChartInstance = new Chart(waterDistCtx, {
      type: 'doughnut',
      data: {
        labels: waterLabels,
        datasets: [{
          data: waterCounts,
          backgroundColor: waterColors,
          borderColor: '#101c2e',
          borderWidth: 2,
          hoverOffset: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '68%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: { boxWidth: 12, padding: 12, font: { size: 11 } }
          }
        }
      }
    });
  }
}

/**
 * Loads dynamic analytics data from the Flask API endpoint.
 */
function fetchDashboardData(location) {
  const loc = location || (typeof window.CURRENT_LOCATION !== 'undefined' ? window.CURRENT_LOCATION : '');
  const url = loc ? `/api/dashboard-data?location=${encodeURIComponent(loc)}` : '/api/dashboard-data';
  fetch(url)
    .then(response => {
      if (!response.ok) throw new Error('Network error fetching metrics');
      return response.json();
    })
    .then(data => {
      const airCountEl = document.getElementById('totalAirCount');
      if (airCountEl && data.total_air !== undefined) {
        airCountEl.textContent = data.total_air;
      }
      const waterCountEl = document.getElementById('totalWaterCount');
      if (waterCountEl && data.total_water !== undefined) {
        waterCountEl.textContent = data.total_water;
      }
      initDashboardCharts(data);
    })
    .catch(err => {
      console.error('Failed to load dashboard data:', err);
    });
}

// Auto-execute on page load if dashboard containers exist
document.addEventListener('DOMContentLoaded', () => {
  if (document.getElementById('aqiTrendChart')) {
    fetchDashboardData();
  }
});
