from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app) # Enable CORS for all routes

# ==============================================================
# --- FUZZY LOGIC ENGINE (HRD SMART BONUS) ---
# ==============================================================

def mem_degree(x, a, b, c, d):
    if x <= a or x >= d: return 0
    if x >= b and x <= c: return 1
    if x > a and x < b: return (x - a) / (b - a)
    if x > c and x < d: return (d - x) / (d - c)
    return 0

def get_kinerja_set(x):
    return {
        'rendah': mem_degree(x, -1, 0, 40, 60),
        'sedang': mem_degree(x, 40, 60, 60, 80),
        'tinggi': mem_degree(x, 60, 80, 100, 101)
    }

def get_kehadiran_set(x):
    return {
        'rendah': mem_degree(x, -1, 0, 10, 20),
        'sedang': mem_degree(x, 10, 20, 20, 28),
        'tinggi': mem_degree(x, 20, 28, 30, 31)
    }

def get_bonus_set(z):
    return {
        'sedikit': mem_degree(z, -1, 0, 20, 50),
        'sedang': mem_degree(z, 20, 50, 50, 80),
        'banyak': mem_degree(z, 50, 80, 100, 101)
    }

def evaluate_rules_fuzzy(k, h):
    k_set = get_kinerja_set(k)
    h_set = get_kehadiran_set(h)

    rules = [
        {"id": 1, "name": "IF Kinerja Rendah AND Kehadiran Rendah THEN Bonus Sedikit", "out": "sedikit", "alpha": min(k_set['rendah'], h_set['rendah'])},
        {"id": 2, "name": "IF Kinerja Rendah AND Kehadiran Sedang THEN Bonus Sedikit", "out": "sedikit", "alpha": min(k_set['rendah'], h_set['sedang'])},
        {"id": 3, "name": "IF Kinerja Rendah AND Kehadiran Tinggi THEN Bonus Sedang", "out": "sedang", "alpha": min(k_set['rendah'], h_set['tinggi'])},
        
        {"id": 4, "name": "IF Kinerja Sedang AND Kehadiran Rendah THEN Bonus Sedikit", "out": "sedikit", "alpha": min(k_set['sedang'], h_set['rendah'])},
        {"id": 5, "name": "IF Kinerja Sedang AND Kehadiran Sedang THEN Bonus Sedang", "out": "sedang", "alpha": min(k_set['sedang'], h_set['sedang'])},
        {"id": 6, "name": "IF Kinerja Sedang AND Kehadiran Tinggi THEN Bonus Banyak", "out": "banyak", "alpha": min(k_set['sedang'], h_set['tinggi'])},
        
        {"id": 7, "name": "IF Kinerja Tinggi AND Kehadiran Rendah THEN Bonus Sedang", "out": "sedang", "alpha": min(k_set['tinggi'], h_set['rendah'])},
        {"id": 8, "name": "IF Kinerja Tinggi AND Kehadiran Sedang THEN Bonus Banyak", "out": "banyak", "alpha": min(k_set['tinggi'], h_set['sedang'])},
        {"id": 9, "name": "IF Kinerja Tinggi AND Kehadiran Tinggi THEN Bonus Banyak", "out": "banyak", "alpha": min(k_set['tinggi'], h_set['tinggi'])}
    ]

    agg = {'sedikit': 0, 'sedang': 0, 'banyak': 0}
    for r in rules:
        agg[r['out']] = max(agg[r['out']], r['alpha'])

    return rules, agg

def defuzzify(agg):
    numerator = 0
    denominator = 0
    for z in range(101):
        b_set = get_bonus_set(z)
        mu_sedikit = min(agg['sedikit'], b_set['sedikit'])
        mu_sedang = min(agg['sedang'], b_set['sedang'])
        mu_banyak = min(agg['banyak'], b_set['banyak'])
        
        mu_z = max(mu_sedikit, mu_sedang, mu_banyak)
        
        numerator += z * mu_z
        denominator += mu_z
        
    return numerator / denominator if denominator != 0 else 0

@app.route('/api/calculate', methods=['POST'])
def calculate():
    data = request.json
    kinerja = float(data.get('kinerja', 0))
    kehadiran = float(data.get('kehadiran', 0))
    
    rules, agg = evaluate_rules_fuzzy(kinerja, kehadiran)
    centroid = defuzzify(agg)
    
    agg_data = []
    for z in range(101):
        b_set = get_bonus_set(z)
        mu_z = max(
            min(agg['sedikit'], b_set['sedikit']),
            min(agg['sedang'], b_set['sedang']),
            min(agg['banyak'], b_set['banyak'])
        )
        agg_data.append(mu_z)

    active_rules = sorted([r for r in rules if r['alpha'] > 0], key=lambda x: x['alpha'], reverse=True)
        
    return jsonify({
        'centroid': round(centroid, 2),
        'active_rules': active_rules,
        'agg_data': agg_data,
        'kinerja_set': get_kinerja_set(kinerja),
        'kehadiran_set': get_kehadiran_set(kehadiran),
        'bonus_membership': {
            'sedikit': [get_bonus_set(i)['sedikit'] for i in range(101)],
            'sedang': [get_bonus_set(i)['sedang'] for i in range(101)],
            'banyak': [get_bonus_set(i)['banyak'] for i in range(101)]
        }
    })

# ==============================================================
# --- EXPERT SYSTEM ENGINE (AUTOLEAVE HR) ---
# ==============================================================

RULES = {
    'start': {
        'question': "Pilih jenis cuti yang ingin diajukan:",
        'options': [
            {'label': "Cuti Sakit", 'value': "sakit", 'next': "q_surat_dokter", 'icon': "💊"},
            {'label': "Cuti Tahunan", 'value': "tahunan", 'next': "q_kuota", 'icon': "🌴"},
            {'label': "Cuti Mendesak (Keluarga, dll)", 'value': "mendesak", 'next': "q_alasan_mendesak", 'icon': "⚠️"}
        ]
    },
    'q_surat_dokter': {
        'question': "Apakah Anda memiliki Surat Keterangan Dokter (SKD) yang sah?",
        'options': [
            {'label': "Ya, saya melampirkan SKD", 'value': "ya", 'result': "approved_sakit"},
            {'label': "Tidak, hanya sakit ringan (1 hari)", 'value': "tidak_1hari", 'result': "approved_sakit_1hari"},
            {'label': "Tidak, sakit lebih dari 1 hari", 'value': "tidak", 'result': "rejected_sakit"}
        ]
    },
    'q_alasan_mendesak': {
        'question': "Apa alasan utama cuti mendesak Anda?",
        'options': [
            {'label': "Keluarga inti meninggal / sakit keras", 'value': "keluarga", 'result': "approved_mendesak"},
            {'label': "Menikah / Istri Melahirkan", 'value': "menikah", 'result': "approved_mendesak"},
            {'label': "Alasan personal lainnya", 'value': "lainnya", 'next': "q_backup"}
        ]
    },
    'q_kuota': {
        'question': "Apakah kuota cuti tahunan Anda masih tersedia?",
        'options': [
            {'label': "Ya, masih ada", 'value': "ya", 'next': "q_deadline"},
            {'label': "Tidak / Habis", 'value': "tidak", 'result': "rejected_kuota"}
        ]
    },
    'q_deadline': {
        'question': "Apakah terdapat deadline project / pekerjaan krusial dalam rentang waktu cuti Anda?",
        'options': [
            {'label': "Ya, ada pekerjaan krusial", 'value': "ya", 'next': "q_backup"},
            {'label': "Tidak ada pekerjaan mendesak", 'value': "tidak", 'next': "q_durasi"}
        ]
    },
    'q_durasi': {
        'question': "Berapa lama durasi cuti yang diajukan?",
        'options': [
            {'label': "1 - 5 Hari", 'value': "pendek", 'result': "approved_tahunan"},
            {'label': "Lebih dari 5 Hari Berturut-turut", 'value': "panjang", 'result': "pending_manajer"}
        ]
    },
    'q_backup': {
        'question': "Apakah ada rekan kerja (backup personil) yang bersedia meng-handle pekerjaan Anda?",
        'options': [
            {'label': "Ya, sudah ada backup yang dikonfirmasi", 'value': "ya", 'result': "approved_syarat"},
            {'label': "Belum / Tidak ada backup", 'value': "tidak", 'result': "rejected_operasional"}
        ]
    }
}

CONCLUSIONS = {
    'approved_sakit': {'status': "APPROVED", 'color': "green", 'msg': "Cuti sakit disetujui secara otomatis karena melampirkan Surat Keterangan Dokter."},
    'approved_sakit_1hari': {'status': "APPROVED", 'color': "green", 'msg': "Cuti sakit 1 hari tanpa SKD diizinkan sesuai policy perusahaan."},
    'rejected_sakit': {'status': "REJECTED", 'color': "red", 'msg': "Pengajuan cuti sakit lebih dari 1 hari ditolak sistem karena tidak melampirkan Surat Keterangan Dokter."},
    'approved_mendesak': {'status': "APPROVED", 'color': "green", 'msg': "Cuti mendesak disetujui secara otomatis sesuai hak normatif karyawan."},
    'rejected_kuota': {'status': "REJECTED", 'color': "red", 'msg': "Pengajuan ditolak secara otomatis karena kuota cuti tahunan Anda sudah habis."},
    'approved_tahunan': {'status': "APPROVED", 'color': "green", 'msg': "Cuti tahunan disetujui. Tidak ada konflik deadline dan kuota masih tersedia."},
    'pending_manajer': {'status': "PENDING", 'color': "yellow", 'msg': "Cuti tahunan di atas 5 hari membutuhkan tinjauan manual (Review Manajer). Sistem meneruskan pengajuan ini."},
    'approved_syarat': {'status': "CONDITIONAL", 'color': "blue", 'msg': "Cuti disetujui dengan catatan (Conditional). Walaupun ada alasan personal/deadline, operasional aman karena Anda telah menyediakan rekan backup."},
    'rejected_operasional': {'status': "REJECTED", 'color': "red", 'msg': "Pengajuan ditolak demi keamanan operasional. Terdapat deadline / alasan yang kurang kuat tanpa adanya rekan kerja yang mem-backup pekerjaan Anda."}
}

@app.route('/api/node', methods=['GET'])
def get_node():
    node_id = request.args.get('id', 'start')
    
    if node_id in CONCLUSIONS:
        return jsonify({'type': 'result', 'data': CONCLUSIONS[node_id]})
    if node_id in RULES:
        return jsonify({'type': 'question', 'data': RULES[node_id]})
    return jsonify({'error': 'Node not found'}), 404

@app.route('/api/evaluate', methods=['POST'])
def evaluate():
    data = request.json
    current_node = data.get('current_node')
    selected_value = data.get('selected_value')
    
    if current_node not in RULES:
        return jsonify({'error': 'Invalid node'}), 400
        
    node = RULES[current_node]
    for idx, opt in enumerate(node['options']):
        if str(idx) == str(selected_value):
            if 'result' in opt:
                return jsonify({'type': 'result', 'result_key': opt['result'], 'data': CONCLUSIONS[opt['result']]})
            elif 'next' in opt:
                return jsonify({'type': 'next_question', 'next_node': opt['next'], 'data': RULES[opt['next']]})
                
    return jsonify({'error': 'Invalid option selected'}), 400

# Vercel Serverless requires the `app` instance to be exposed, which we did.
if __name__ == '__main__':
    print("Mengeksekusi Server Vercel API Gabungan (Fuzzy & Pakar) di Port 5000...")
    app.run(debug=True, port=5000)
