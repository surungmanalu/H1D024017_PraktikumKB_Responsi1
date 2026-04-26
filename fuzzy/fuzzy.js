let chartInstance = null;
let isFetching = false;
const API_URL = "http://127.0.0.1:5001/api/calculate";

function initChart() {
    const ctx = document.getElementById('bonusChart').getContext('2d');
    chartInstance = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Array.from({length: 101}, (_, i) => i),
            datasets: [
                { label: 'Sedikit', data: [], borderColor: '#ef4444', borderWidth: 2, fill: false, pointRadius: 0 },
                { label: 'Sedang', data: [], borderColor: '#eab308', borderWidth: 2, fill: false, pointRadius: 0 },
                { label: 'Banyak', data: [], borderColor: '#22c55e', borderWidth: 2, fill: false, pointRadius: 0 },
                { label: 'Aggregasi Area', data: [], backgroundColor: 'rgba(99, 102, 241, 0.2)', borderColor: 'rgba(99, 102, 241, 1)', borderWidth: 1, fill: true, pointRadius: 0 },
                { label: 'Centroid', data: [], borderColor: '#000', backgroundColor: '#ef4444', pointRadius: 6, type: 'scatter' }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { title: { display: true, text: 'Bonus (%)' } },
                y: { title: { display: true, text: 'Derajat Keanggotaan (\u03BC)' }, min: 0, max: 1.1 }
            },
            animation: { duration: 0 } 
        }
    });
}

async function updateSystem() {
    if (isFetching) return;
    
    const kinerja = parseFloat(document.getElementById('kinerja').value);
    const kehadiran = parseFloat(document.getElementById('kehadiran').value);
    const apiStatus = document.getElementById('apiStatus');
    
    document.getElementById('kinerjaValue').textContent = kinerja;
    document.getElementById('kehadiranValue').textContent = kehadiran;

    try {
        const res = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ kinerja, kehadiran })
        });
        
        const data = await res.json();
        
        // Status OK
        apiStatus.className = "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800";
        apiStatus.innerHTML = `<span class="w-2 h-2 mr-1.5 bg-green-500 rounded-full"></span> API Connected`;

        // Update UI Result
        document.getElementById('bonusPercentage').textContent = data.centroid.toFixed(1) + '%';
        document.getElementById('centroidValue').textContent = `z* = ${data.centroid.toFixed(2)}`;

        // Update Rules Text
        const rulesDiv = document.getElementById('activeRules');
        rulesDiv.innerHTML = '';
        data.active_rules.forEach(r => {
            const div = document.createElement('div');
            div.className = "flex justify-between border-b border-white/10 pb-1";
            div.innerHTML = `<span class="truncate pr-2">${r.name}</span> <span class="text-indigo-200 font-bold">\u03B1=${r.alpha.toFixed(2)}</span>`;
            rulesDiv.appendChild(div);
        });
        if(rulesDiv.innerHTML === '') rulesDiv.innerHTML = '<div class="opacity-50 text-center mt-4">Tidak ada rule yang aktif</div>';

        // Update Chart
        if (chartInstance) {
            chartInstance.data.datasets[0].data = data.bonus_membership.sedikit;
            chartInstance.data.datasets[1].data = data.bonus_membership.sedang;
            chartInstance.data.datasets[2].data = data.bonus_membership.banyak;
            chartInstance.data.datasets[3].data = data.agg_data;
            
            let yVal = 0;
            if(data.centroid > 0) {
                let cInt = Math.round(data.centroid);
                yVal = data.agg_data[cInt] || 0;
            }
            chartInstance.data.datasets[4].data = [{x: data.centroid, y: yVal}];
            chartInstance.update();
        }

        // Update Mini Viz
        const vK = document.getElementById('viz-kinerja');
        vK.innerHTML = `
            <div class="flex-1 bg-red-400 mx-1 rounded-t opacity-80" style="height: ${data.kinerja_set.rendah*100}%" title="Rendah: ${data.kinerja_set.rendah.toFixed(2)}"></div>
            <div class="flex-1 bg-yellow-400 mx-1 rounded-t opacity-80" style="height: ${data.kinerja_set.sedang*100}%" title="Sedang: ${data.kinerja_set.sedang.toFixed(2)}"></div>
            <div class="flex-1 bg-green-400 mx-1 rounded-t opacity-80" style="height: ${data.kinerja_set.tinggi*100}%" title="Tinggi: ${data.kinerja_set.tinggi.toFixed(2)}"></div>
        `;
        
        const vH = document.getElementById('viz-kehadiran');
        vH.innerHTML = `
            <div class="flex-1 bg-red-400 mx-1 rounded-t opacity-80" style="height: ${data.kehadiran_set.rendah*100}%" title="Rendah: ${data.kehadiran_set.rendah.toFixed(2)}"></div>
            <div class="flex-1 bg-yellow-400 mx-1 rounded-t opacity-80" style="height: ${data.kehadiran_set.sedang*100}%" title="Sedang: ${data.kehadiran_set.sedang.toFixed(2)}"></div>
            <div class="flex-1 bg-green-400 mx-1 rounded-t opacity-80" style="height: ${data.kehadiran_set.tinggi*100}%" title="Tinggi: ${data.kehadiran_set.tinggi.toFixed(2)}"></div>
        `;
    } catch (err) {
        console.error("Failed to fetch calculation", err);
        apiStatus.className = "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800";
        apiStatus.innerHTML = `<span class="w-2 h-2 mr-1.5 bg-red-500 rounded-full animate-pulse"></span> Backend Error / Offline`;
    }
}

// Event Listeners with Debounce
let debounceTimer;
const handleInput = () => {
    clearTimeout(debounceTimer);
    document.getElementById('kinerjaValue').textContent = document.getElementById('kinerja').value;
    document.getElementById('kehadiranValue').textContent = document.getElementById('kehadiran').value;
    debounceTimer = setTimeout(updateSystem, 50); 
};

document.getElementById('kinerja').addEventListener('input', handleInput);
document.getElementById('kehadiran').addEventListener('input', handleInput);

window.onload = () => {
    initChart();
    updateSystem();
};
