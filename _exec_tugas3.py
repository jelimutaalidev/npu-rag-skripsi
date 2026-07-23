"""Tugas 3: Re-run 9 eval queries — chunk_size=2000, k=3.
Resume-aware: partial state stores actual data → only retry missing agentic runs.
"""
import os, sys, json, time, re, atexit, httpx

# ── Resolve paths relative to THIS script, not CWD ──
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _SCRIPT_DIR)
os.chdir(_SCRIPT_DIR)  # so relative paths in imports (src/, data/) resolve correctly

sys.stdout.reconfigure(encoding='utf-8')
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"

from dotenv import load_dotenv
load_dotenv(os.path.join(_SCRIPT_DIR, '.env'))
from src.ingest import load_chroma
from src.agentic_rag import build_agentic_rag
from src.conventional_rag import conventional_rag
from langchain_groq import ChatGroq
from langchain_core.rate_limiters import InMemoryRateLimiter
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn, TimeRemainingColumn
from rich.text import Text
from rich import box

console = Console()

K_VAL = 3
RISK_IDXS = {2, 6}
OUT_DIR = os.path.join(_SCRIPT_DIR, 'data', 'results', 'chunk2000')
STATE_FILE = os.path.join(OUT_DIR, 'state.json')
RESULTS_FILE = os.path.join(OUT_DIR, 'results.json')
os.makedirs(OUT_DIR, exist_ok=True)
MAX_RETRIES = 15

_current_partial = None
_results = []
_completed = set()
_partial_data = {}  # idx → {bl_result, agent_results, runs_done}


def _save_state(partial=None):
    payload = {'completed': sorted(_completed)}
    if partial:
        payload['partial'] = partial
    tmp = STATE_FILE + '.tmp'
    json.dump(payload, open(tmp, 'w', encoding='utf-8'))
    os.replace(tmp, STATE_FILE)

def _save_results():
    tmp = RESULTS_FILE + '.tmp'
    json.dump(_results, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    os.replace(tmp, RESULTS_FILE)

def _atexit_save():
    if _current_partial or _completed:
        _save_state(_current_partial)
        _save_results()

atexit.register(_atexit_save)


def check_complete(idx: int, answer: str):
    checks = {
        0: ['cdu'],
        1: ['2,85'],
        2: ['reguler', 'blended', 'internasional'],
        3: ['12 semester'],
        4: ['a', 'b', 'c', 'uts', 'uas'],
        5: ['sertifikat', 'kegiatan ilmiah'],
        6: ['rcsu', 'iro', 'imigrasi'],
        7: ['2 tahun', '30 sks'],
        8: ['144 sks', '138 sks', 'bahasa inggris'],
    }
    required = checks.get(idx)
    if required is None:
        return False, [f'unknown_idx_{idx}']
    a = answer.lower()
    missing = [kw for kw in required if kw not in a]
    return len(missing) == 0, missing


def make_partial_bl(idx, bl):
    c, m = check_complete(idx, bl['answer'])
    return {
        'answer': bl['answer'],
        'sources': bl['sources'],
        'contexts': bl.get('contexts', []),
        'complete': c,
        'missing_keywords': m,
    }

def make_partial_ar(idx, ar):
    c, m = check_complete(idx, ar['answer'])
    return {
        'run': ar['run'],
        'answer': ar['answer'],
        'iterations': ar['iterations'],
        'previous_queries': ar['previous_queries'],
        'sub_questions': ar['sub_questions'],
        'sub_answers': ar['sub_answers'],
        'main_intent': ar['main_intent'],
        'contexts': ar.get('contexts', []),
        'complete': c,
        'missing_keywords': m,
    }


def call_with_tpd_retry(fn, progress_desc, progress_task, progress_obj, *args, **kwargs):
    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            return fn(*args, **kwargs)
        except (httpx.HTTPError, httpx.TimeoutException, httpx.ConnectError, httpx.RemoteProtocolError) as he:
            last_err = str(he)
        except Exception as e:
            last_err = str(e)
            if '429' not in last_err and 'rate_limit' not in last_err.lower():
                raise
        m = re.search(r'in (\d+)m([\d.]+)s', last_err)
        wait = int(m.group(1)) * 60 + float(m.group(2)) + 5 if m else min(30 * (2 ** attempt), 300)
        progress_obj.update(progress_task, description=f'{progress_desc} ⏳ retry in {wait:.0f}s...')
        time.sleep(wait)
    raise RuntimeError(f'Failed after {MAX_RETRIES} retries: {last_err}')


def make_status_bar(complete, iterations=None):
    t = Text('PASS', style='bold green') if complete else Text('FAIL', style='bold red')
    if iterations is not None:
        t.append(f' ({iterations} iters)', style='dim')
    return t


def welcome_banner():
    panel = Panel(
        Text.from_markup(
            '[bold]Konfigurasi[/]\n'
            f'  chunk_size = 2000\n'
            f'  k          = {K_VAL}\n'
            f'  model      = openai/gpt-oss-120b\n'
            f'  TPD retry  = ya (max {MAX_RETRIES}x, pars dari error msg)\n\n'
            '[bold]Resume logic[/]\n'
            '  Baseline: tidak diulang (deterministik)\n'
            '  Agentic : hanya kerjakan sisa run yang belum selesai\n'
        ),
        title='[bold]TUGAS 3[/]',
        border_style='blue',
        padding=(1, 2),
    )
    console.print(panel)


# ══════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════

welcome_banner()

# ── Load saved state ──
if os.path.exists(STATE_FILE):
    try:
        state = json.load(open(STATE_FILE, 'r', encoding='utf-8'))
    except (json.JSONDecodeError, ValueError, KeyError) as exc:
        console.print(f'[yellow]⚠  Corrupt state.json ({exc}) — starting fresh[/]')
        state = {'completed': [], 'partial': None}
    _completed = set(state.get('completed', []))
    partial_prev = state.get('partial')
    if os.path.exists(RESULTS_FILE):
        try:
            _results = json.load(open(RESULTS_FILE, 'r', encoding='utf-8'))
        except (json.JSONDecodeError, ValueError) as exc:
            console.print(f'[yellow]⚠  Corrupt results.json ({exc}) — starting empty[/]')
            _results = []
        # Remove malformed rows. Partial idx cleanup happens below.
        _results = [r for r in _results if r.get('idx') is not None]
        # Also remove duplicates within _results (keep last occurrence)
        seen = {}
        for r in _results:
            seen[r['idx']] = r
        _results = [seen[k] for k in sorted(seen)]

    if partial_prev and 'baseline_result' in partial_prev:
        pi = partial_prev['idx']
        _partial_data[pi] = {
            'bl_result': partial_prev['baseline_result'],
            'agent_results': partial_prev.get('agentic_results', []),
            'runs_done': partial_prev.get('agentic_runs_done', 0),
        }
        # Remove stale _results for this idx (will be rebuilt)
        _results = [r for r in _results if r.get('idx') != pi]

        runs_total = 3 if pi in RISK_IDXS else 1
        remaining = max(0, runs_total - _partial_data[pi]['runs_done'])
        console.print(
            f'[yellow]Resume:[/] {len(_completed)}/9 completed ({sorted(_completed)})\n'
            f'  [dim]IDX {pi}: baseline + {_partial_data[pi]["runs_done"]}/{runs_total} agentic saved → '
            f'sisa {remaining} agentic run{"s" if remaining > 1 else ""}[/]'
        )
    else:
        msg = f'[yellow]Resume: {len(_completed)}/9 completed ({sorted(_completed)})[/]'
        if partial_prev:
            msg += ' [dim](partial state lama — akan ulang dari awal)[/]'
        console.print(msg)
else:
    console.print('[green]Start fresh[/]')

# ── Setup ──
vs = load_chroma()
retriever = vs.as_retriever(search_kwargs={'k': K_VAL})
rpm = InMemoryRateLimiter(requests_per_second=30/60, check_every_n_seconds=0.1, max_bucket_size=30)
llm = ChatGroq(model='openai/gpt-oss-120b', temperature=0, rate_limiter=rpm)
agent_fn = build_agentic_rag(retriever, llm)

qs = []
with open('data/eval/eval_questions.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        qs.append(json.loads(line.strip()))

# ── Build pending tasks (only count remaining work) ──
tasks = []
for idx in range(9):
    if idx in _completed:
        continue
    saved = _partial_data.get(idx)
    if saved:
        remaining_runs = max(0, (3 if idx in RISK_IDXS else 1) - saved['runs_done'])
        tasks.append({'idx': idx, 'agent_runs': 3 if idx in RISK_IDXS else 1,
                      'skip_baseline': True, 'runs_done': saved['runs_done'],
                      'total_runs': remaining_runs})
    else:
        agent_runs = 3 if idx in RISK_IDXS else 1
        tasks.append({'idx': idx, 'agent_runs': agent_runs,
                      'skip_baseline': False, 'runs_done': 0,
                      'total_runs': 1 + agent_runs})

total_tasks = sum(t['total_runs'] for t in tasks)
console.print(f'\n[bold]Sisa:[/] {len(tasks)} idx ({total_tasks} runs)\n')

# ── Execution ──
progress = Progress(
    SpinnerColumn(),
    TextColumn('[progress.description]{task.description}'),
    BarColumn(),
    TextColumn('[progress.percentage]{task.percentage:>3.0f}%'),
    TimeElapsedColumn(),
    TimeRemainingColumn(),
    console=console,
)

with progress:
    main_task = progress.add_task('[cyan]Total progress', total=total_tasks)

    for tinfo in tasks:
        idx = tinfo['idx']
        q = qs[idx]
        question = q['question']
        gt = q['ground_truth']
        is_risk = idx in RISK_IDXS
        short_q = question[:65]
        saved = _partial_data.get(idx)

        console.print(f'\n[bold cyan]── ╳ IDX {idx}[/] [{"RISK" if is_risk else "SAFE"}] — {short_q}...')

        # ── BASELINE (skip if saved) ──
        if saved:
            bl_result = saved['bl_result']
            b_complete = bl_result['complete']
            b_missing = bl_result['missing_keywords']
            agent_results = list(saved['agent_results'])
            runs_done = saved['runs_done']
            console.print(f'  [dim]Baseline restored from state ({len(agent_results)} agentic runs)[/]')
        else:
            run_label = f'IDX {idx} baseline'
            baseline = call_with_tpd_retry(conventional_rag, run_label, main_task, progress, question, retriever, llm)
            b_complete, b_missing = check_complete(idx, baseline['answer'])
            bl_result = make_partial_bl(idx, baseline)
            bl_result['contexts'] = baseline['contexts']  # full for final
            agent_results = []
            runs_done = 0
            b_icon = Text('BASELINE', style='bold cyan')
            b_bar = make_status_bar(b_complete)
            console.print(f'  {b_icon}  {b_bar}  {f"(missing: {b_missing})" if not b_complete else ""}')
            progress.advance(main_task)

        # ── Save partial (baseline done, 0 agentic done) ──
        _current_partial = {
            'idx': idx, 'baseline_done': True,
            'baseline_result': make_partial_bl(idx, bl_result),
            'agentic_runs_done': runs_done,
            'agentic_results': [make_partial_ar(idx, ar) for ar in agent_results],
        }
        _save_state(_current_partial)

        # ── AGENTIC (skip runs already done) ──
        for run_i in range(runs_done, tinfo['agent_runs']):
            run_label = f'IDX {idx} agentic #{run_i+1}'
            t0 = time.time()
            agent = call_with_tpd_retry(agent_fn, run_label, main_task, progress, question)
            elapsed = time.time() - t0
            a_complete, a_missing = check_complete(idx, agent['answer'])
            ar = {
                'run': run_i + 1,
                'answer': agent['answer'],
                'iterations': agent['iterations'],
                'previous_queries': agent['previous_queries'],
                'sub_questions': agent['sub_questions'],
                'sub_answers': agent['sub_answers'],
                'main_intent': agent['main_intent'],
                'contexts': agent['contexts'],
                'complete': a_complete,
                'missing_keywords': a_missing,
            }
            agent_results.append(ar)

            a_icon = Text(f'AGENTIC #{run_i+1}', style='bold magenta')
            a_bar = make_status_bar(a_complete, agent['iterations'])
            queries_short = [qry[:40] for qry in agent['previous_queries']]
            console.print(f'  {a_icon}  {a_bar}  [{elapsed:.0f}s]  queries: {queries_short}')
            progress.advance(main_task)

            # Save partial after each agentic run
            _current_partial = {
                'idx': idx, 'baseline_done': True,
                'baseline_result': make_partial_bl(idx, bl_result),
                'agentic_runs_done': run_i + 1,
                'agentic_results': [make_partial_ar(idx, ar) for ar in agent_results],
            }
            _save_state(_current_partial)

        # ── Index fully completed ──
        row = {
            'idx': idx, 'question': question, 'ground_truth': gt,
            'k': K_VAL, 'is_risk': is_risk,
            'baseline': bl_result, 'agentic_runs': agent_results,
        }
        _results.append(row)
        _completed.add(idx)
        _partial_data.pop(idx, None)
        _current_partial = None
        _save_state()
        _save_results()

        b_badge = '[green]PASS[/]' if b_complete else '[red]FAIL[/]'
        a_badges = ' '.join('[green]PASS[/]' if ar['complete'] else '[red]FAIL[/]' for ar in agent_results)
        a_iters = ','.join(str(ar['iterations']) for ar in agent_results)
        console.print(f'  [dim]→ B={b_badge}  A={a_badges}  iters=[{a_iters}][/]')

# ── FINAL SUMMARY ──
console.print('\n\n')
table = Table(
    title=f'Final Summary — k={K_VAL}, chunk_size=2000, {len(_results)} queries',
    box=box.SIMPLE_HEAVY, title_style='bold',
)
table.add_column('IDX', style='cyan')
table.add_column('Baseline', justify='center')
table.add_column('Agentic', justify='center')
table.add_column('Iters', justify='center')
table.add_column('Diff', justify='center', style='bold')

for r in _results:
    idx = r['idx']
    b_ok = r['baseline']['complete']
    a_res = r['agentic_runs']
    a_oks = sum(1 for ar in a_res if ar['complete'])
    a_total = len(a_res)
    a_iters = ','.join(str(ar['iterations']) for ar in a_res)
    if not b_ok and a_oks > 0:
        diff = 'Agentic > Baseline'
    elif not b_ok and a_oks == 0:
        diff = 'Both fail'
    elif b_ok and a_oks > 0:
        diff = 'Both succeed'
    else:
        diff = 'Baseline > Agentic'
    table.add_row(str(idx), 'PASS' if b_ok else 'FAIL', f'{a_oks}/{a_total}', a_iters, diff)

console.print(table)

gap = sum(1 for r in _results if not r['baseline']['complete']
          and any(ar['complete'] for ar in r['agentic_runs']))
both_fail = sum(1 for r in _results if not r['baseline']['complete']
                and not any(ar['complete'] for ar in r['agentic_runs']))
both_succeed = sum(1 for r in _results if r['baseline']['complete']
                   and any(ar['complete'] for ar in r['agentic_runs']))
console.print(f'\n[bold]Agentic > Baseline:[/] {gap}/9  '
              f'[bold]Both succeed:[/] {both_succeed}/9  '
              f'[bold]Both fail:[/] {both_fail}/9')
console.print(f'\n[dim]Results: {RESULTS_FILE}[/]')
