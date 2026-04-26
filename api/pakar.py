from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app) # Enable CORS for all routes

# --- KNOWLEDGE BASE & RULE ENGINE (Forward Chaining) ---

RULES = {
    'start': {
        'question': "Pilih jenis cuti yang ingin diajukan:",
        'options': [
            {'label': "Cuti Sakit", 'value': "sakit", 'next': "q_surat_dokter", 'icon': "💊"},
            {'label': "Cuti Tahunan", 'value': "tahunan", 'next': "q_kuota", 'icon': "🌴"},
            {'label': "Cuti Mendesak (Keluarga, dll)", 'value': "mendesak", 'next': "q_alasan_mendesak", 'icon': "⚠️"}
        ]
    },
    
    # --- BRANCH SAKIT ---
    'q_surat_dokter': {
        'question': "Apakah Anda memiliki Surat Keterangan Dokter (SKD) yang sah?",
        'options': [
            {'label': "Ya, saya melampirkan SKD", 'value': "ya", 'result': "approved_sakit"},
            {'label': "Tidak, hanya sakit ringan (1 hari)", 'value': "tidak_1hari", 'result': "approved_sakit_1hari"},
            {'label': "Tidak, sakit lebih dari 1 hari", 'value': "tidak", 'result': "rejected_sakit"}
        ]
    },

    # --- BRANCH MENDESAK ---
    'q_alasan_mendesak': {
        'question': "Apa alasan utama cuti mendesak Anda?",
        'options': [
            {'label': "Keluarga inti meninggal / sakit keras", 'value': "keluarga", 'result': "approved_mendesak"},
            {'label': "Menikah / Istri Melahirkan", 'value': "menikah", 'result': "approved_mendesak"},
            {'label': "Alasan personal lainnya", 'value': "lainnya", 'next': "q_backup"}
        ]
    },

    # --- BRANCH TAHUNAN ---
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
    
    # --- COMMON NODES ---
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
        return jsonify({
            'type': 'result',
            'data': CONCLUSIONS[node_id]
        })
        
    if node_id in RULES:
        return jsonify({
            'type': 'question',
            'data': RULES[node_id]
        })
        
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
                return jsonify({
                    'type': 'result',
                    'result_key': opt['result'],
                    'data': CONCLUSIONS[opt['result']]
                })
            elif 'next' in opt:
                return jsonify({
                    'type': 'next_question',
                    'next_node': opt['next'],
                    'data': RULES[opt['next']]
                })
                
    return jsonify({'error': 'Invalid option selected'}), 400

if __name__ == '__main__':
    print("Mengeksekusi Server API Pakar di Port 5002...")
    app.run(debug=True, port=5002)
