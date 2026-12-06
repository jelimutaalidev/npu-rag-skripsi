import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

d = json.load(open('data/results/results_FINAL.json', encoding='utf-8'))

print('=== ITERATION DATA ===')
for i in range(9):
    q = d['agentic']['questions'][i]
    iters = q.get('iterations', 'N/A')
    print(f'idx={i}: iterations={iters}')

print()
print('=== BASELINE OVERALL METRICS ===')
print(json.dumps(d['baseline']['overall_metrics'], indent=2))

print()
print('=== AGENTIC OVERALL METRICS ===')
print(json.dumps(d['agentic']['overall_metrics'], indent=2))

print()
print('=== FAITHFULNESS PER CATEGORY (bar chart data) ===')
cats = {0:'S1',1:'S1',2:'S1',3:'S2',4:'S2',5:'S2',6:'S3',7:'S3',8:'S3'}
for cat in ['S1','S2','S3']:
    idxs = [k for k,v in cats.items() if v==cat]
    b = sum(d['baseline']['questions'][i]['ragas']['faithfulness'] for i in idxs) / len(idxs)
    a_vals = []
    for i in idxs:
        val = d['agentic']['questions'][i]['ragas']['faithfulness']
        if isinstance(val, dict):
            a_vals.append(val['mean'])
        else:
            a_vals.append(val)
    a = sum(a_vals) / len(a_vals)
    print(f'{cat}: baseline={b:.3f}, agentic={a:.3f}, delta={a-b:+.3f}')

print()
print('=== METRICS COMPARISON (overall bar chart) ===')
metrics = ['faithfulness', 'answer_relevancy', 'context_precision', 'context_recall']
for m in metrics:
    b = d['baseline']['overall_metrics'][m]
    a = d['agentic']['overall_metrics'][m]
    print(f'{m}: baseline={b:.3f}, agentic={a:.3f}, delta={a-b:+.3f}')
