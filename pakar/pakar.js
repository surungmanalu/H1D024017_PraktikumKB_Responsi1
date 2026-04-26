let historyNode = [];
let currentNode = "start";
let currentNodeData = null;
let selectedValue = null;
let traceHistory = [];
const API_URL = "http://127.0.0.1:5002/api";

const apiStatusEl = document.getElementById('apiStatus');

async function fetchNode(nodeId) {
    try {
        const res = await fetch(`${API_URL}/node?id=${nodeId}`);
        const data = await res.json();
        
        apiStatusEl.className = "inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold bg-green-500 text-white";
        apiStatusEl.textContent = "ONLINE";

        if (data.type === 'question') {
            currentNodeData = data.data;
            renderQuestion(currentNodeData);
        } else if (data.type === 'result') {
            showResult(nodeId, data.data);
        }
    } catch (err) {
        console.error("Error fetching node", err);
        apiStatusEl.className = "inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-500 text-white animate-pulse";
        apiStatusEl.textContent = "OFFLINE - Pastikan pakar.py berjalan";
        document.getElementById('questionText').textContent = "Gagal terhubung ke server Backend Python (Port 5002). Pastikan Anda telah menjalankan 'python api/pakar.py'.";
    }
}

function renderQuestion(node) {
    document.getElementById('questionText').textContent = node.question;
    
    const optionsContainer = document.getElementById('optionsContainer');
    optionsContainer.innerHTML = '';
    
    node.options.forEach((opt, idx) => {
        const label = document.createElement('label');
        label.className = "radio-card block cursor-pointer";
        label.innerHTML = `
            <input type="radio" name="answer" value="${idx}" class="peer sr-only" onchange="enableNext()">
            <div class="border-2 border-gray-200 rounded-xl p-4 hover:bg-gray-50 transition flex items-center">
                <div class="w-10 h-10 rounded-full bg-gray-100 flex items-center justify-center text-xl mr-4 radio-icon transition">
                    ${opt.icon ? opt.icon : `<div class="w-3 h-3 bg-gray-400 rounded-full peer-checked:bg-blue-500"></div>`}
                </div>
                <span class="text-gray-700 font-medium text-lg">${opt.label}</span>
            </div>
        `;
        optionsContainer.appendChild(label);
    });

    document.getElementById('navButtons').classList.remove('hidden');
    document.getElementById('btnBack').style.visibility = historyNode.length > 0 ? 'visible' : 'hidden';
    document.getElementById('btnNext').disabled = true;
    document.getElementById('btnNext').classList.replace('bg-blue-600', 'bg-gray-300');
    
    updateProgress();
    
    const wrapper = document.getElementById('questionWrapper');
    wrapper.classList.remove('fade-enter-active');
    void wrapper.offsetWidth;
    wrapper.classList.add('fade-enter', 'fade-enter-active');
}

function enableNext() {
    const btn = document.getElementById('btnNext');
    btn.disabled = false;
    btn.classList.replace('bg-gray-300', 'bg-blue-600');
    const selectedRadio = document.querySelector('input[name="answer"]:checked');
    selectedValue = selectedRadio ? selectedRadio.value : null;
}

async function handleNext() {
    if (selectedValue === null) return;
    
    document.getElementById('btnNext').disabled = true;
    
    try {
        const res = await fetch(`${API_URL}/evaluate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                current_node: currentNode,
                selected_value: selectedValue
            })
        });
        const data = await res.json();
        
        historyNode.push(currentNode);
        const chosenOption = currentNodeData.options[selectedValue];
        traceHistory.push(`[${currentNode}:${chosenOption.value}]`);
        
        if (data.type === 'next_question') {
            currentNode = data.next_node;
            currentNodeData = data.data;
            selectedValue = null;
            renderQuestion(currentNodeData);
        } else if (data.type === 'result') {
            showResult(data.result_key, data.data);
        }
    } catch (err) {
        console.error("Error evaluating", err);
        document.getElementById('btnNext').disabled = false;
    }
}

function goBack() {
    if (historyNode.length === 0) return;
    currentNode = historyNode.pop();
    traceHistory.pop();
    selectedValue = null;
    fetchNode(currentNode);
}

function showResult(resultKey, res) {
    document.getElementById('questionContainer').classList.add('hidden');
    document.getElementById('resultContainer').classList.remove('hidden');
    document.getElementById('resultContainer').classList.add('flex');
    document.getElementById('progressBar').style.width = '100%';

    const badge = document.getElementById('resultBadge');
    const icon = document.getElementById('resultIcon');
    
    badge.textContent = res.status;
    
    if (res.color === 'green') {
        badge.className = "inline-block px-4 py-1 rounded-full text-sm font-bold tracking-wide uppercase mb-4 bg-green-100 text-green-700";
        icon.innerHTML = `<div class="w-24 h-24 bg-green-100 rounded-full flex items-center justify-center mx-auto"><svg class="w-12 h-12 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"></path></svg></div>`;
    } else if (res.color === 'red') {
        badge.className = "inline-block px-4 py-1 rounded-full text-sm font-bold tracking-wide uppercase mb-4 bg-red-100 text-red-700";
        icon.innerHTML = `<div class="w-24 h-24 bg-red-100 rounded-full flex items-center justify-center mx-auto"><svg class="w-12 h-12 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M6 18L18 6M6 6l12 12"></path></svg></div>`;
    } else if (res.color === 'yellow') {
        badge.className = "inline-block px-4 py-1 rounded-full text-sm font-bold tracking-wide uppercase mb-4 bg-yellow-100 text-yellow-700";
        icon.innerHTML = `<div class="w-24 h-24 bg-yellow-100 rounded-full flex items-center justify-center mx-auto"><svg class="w-12 h-12 text-yellow-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg></div>`;
    } else {
        badge.className = "inline-block px-4 py-1 rounded-full text-sm font-bold tracking-wide uppercase mb-4 bg-blue-100 text-blue-700";
        icon.innerHTML = `<div class="w-24 h-24 bg-blue-100 rounded-full flex items-center justify-center mx-auto"><svg class="w-12 h-12 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg></div>`;
    }

    document.getElementById('resultReason').textContent = res.msg;
    document.getElementById('ruleTrace').textContent = traceHistory.join(" → ") + ` → [RESULT:${resultKey}]`;
}

function updateProgress() {
    const progress = Math.min((historyNode.length + 1) * 20, 90); 
    document.getElementById('progressBar').style.width = `${progress}%`;
}

function resetSystem() {
    historyNode = [];
    currentNode = "start";
    selectedValue = null;
    traceHistory = [];
    
    document.getElementById('resultContainer').classList.add('hidden');
    document.getElementById('resultContainer').classList.remove('flex');
    document.getElementById('questionContainer').classList.remove('hidden');
    
    fetchNode(currentNode);
}

// Global functions for HTML onclick
window.goBack = goBack;
window.handleNext = handleNext;
window.enableNext = enableNext;
window.resetSystem = resetSystem;

window.onload = () => fetchNode(currentNode);
