from flask import Flask, render_template, request, jsonify
import networkx as nx
import matplotlib.pyplot as plt
import base64, io, heapq

app = Flask(__name__)

def build_graph(edges):
    G = {}
    for e in edges:
        u, v, w = e['node1'], e['node2'], float(e['weight'])
        G.setdefault(u, []).append((v, w))
        G.setdefault(v, []).append((u, w))
    return G

def draw_graph(G_nx, highlight_edges=None):
    pos = nx.spring_layout(G_nx, seed=42)
    plt.figure(figsize=(6,5))
    nx.draw(G_nx, pos, with_labels=True, node_color="#4f46e5",
            node_size=700, font_color="white", font_size=10)
    edge_labels = nx.get_edge_attributes(G_nx, 'weight')
    nx.draw_networkx_edge_labels(G_nx, pos, edge_labels=edge_labels)
    if highlight_edges:
        nx.draw_networkx_edges(G_nx, pos, edgelist=highlight_edges, width=3, edge_color="limegreen")
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')

def prim_steps_custom(adj, start):
    if start not in adj:
        return [], 0.0
    visited = set()
    min_heap = []
    steps = []
    visited.add(start)
    for nbr, w in adj[start]:
        heapq.heappush(min_heap, (w, start, nbr))
    while min_heap:
        w, u, v = heapq.heappop(min_heap)
        if v in visited:
            continue
        visited.add(v)
        steps.append((u, v, w))
        for nbr, nw in adj.get(v, []):
            if nbr not in visited:
                heapq.heappush(min_heap, (nw, v, nbr))
    total = sum(e[2] for e in steps)
    return steps, total

def boruvka_ordered_edges(edges):
    G_nx = nx.Graph()
    for e in edges:
        G_nx.add_edge(e['node1'], e['node2'], weight=float(e['weight']))
    mst_edges = list(nx.minimum_spanning_edges(G_nx, algorithm='boruvka', data=True))
    ordered = [(u, v, d['weight']) for (u, v, d) in mst_edges]
    total = sum(d['weight'] for (_, _, d) in mst_edges)
    return ordered, total, G_nx

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/next_step', methods=['POST'])
def next_step():
    data = request.get_json()
    edges = data.get('edges', [])
    algo = data.get('algo', 'prim')
    start = data.get('startNode', '')
    step = int(data.get('step', 0))
    if algo == 'prim':
        adj = build_graph(edges)
        accepted_edges, total = prim_steps_custom(adj, start)
        if step < 0:
            partial = []
        else:
            partial = accepted_edges[:step+1]
        G_nx = nx.Graph()
        for e in edges:
            G_nx.add_edge(e['node1'], e['node2'], weight=float(e['weight']))
        highlight = [(u, v) for (u, v, w) in partial]
        current_total = sum(w for (_, _, w) in partial)
        img = draw_graph(G_nx, highlight_edges=highlight)
        return jsonify({'image': img, 'totalWeight': current_total})
    elif algo == 'boruvka':
        ordered, full_total, G_nx = boruvka_ordered_edges(edges)
        partial = ordered[:step+1] if step >= 0 else []
        highlight = [(u, v) for (u, v, w) in partial]
        current_total = sum(w for (_, _, w) in partial)
        img = draw_graph(G_nx, highlight_edges=highlight)
        return jsonify({'image': img, 'totalWeight': current_total})
    else:
        return jsonify({'error': 'Unsupported algorithm'}), 400

@app.route('/final_mst', methods=['POST'])
def final_mst():
    data = request.get_json()
    edges = data.get('edges', [])
    algo = data.get('algo', 'prim')
    start = data.get('startNode', '')
    G_nx = nx.Graph()
    for e in edges:
        G_nx.add_edge(e['node1'], e['node2'], weight=float(e['weight']))
    if algo == 'prim':
        adj = build_graph(edges)
        accepted_edges, total = prim_steps_custom(adj, start)
        highlight = [(u, v) for (u, v, w) in accepted_edges]
        img = draw_graph(G_nx, highlight_edges=highlight)
        return jsonify({'image': img, 'totalWeight': total})
    elif algo == 'boruvka':
        ordered, total, G_nx_local = boruvka_ordered_edges(edges)
        highlight = [(u, v) for (u, v, w) in ordered]
        img = draw_graph(G_nx_local, highlight_edges=highlight)
        return jsonify({'image': img, 'totalWeight': total})
    else:
        return jsonify({'error': 'Unsupported algorithm'}), 400

if __name__ == '__main__':
    app.run(debug=True)
