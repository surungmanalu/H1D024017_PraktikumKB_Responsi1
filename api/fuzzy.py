from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app) # Enable CORS for all routes

# --- FUZZY LOGIC ENGINE ---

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

def evaluate_rules(k, h):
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
    
    rules, agg = evaluate_rules(kinerja, kehadiran)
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

if __name__ == '__main__':
    print("Mengeksekusi Server API Fuzzy di Port 5001...")
    app.run(debug=True, port=5001)
