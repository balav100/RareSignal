import {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Activity, ArrowRight, ArrowUpRight, SlidersHorizontal} from 'lucide-react';
import {int, modelNames, pc, request, type Benchmark, type Model} from './api';
import {PRChart} from './PRChart';
import {Scoring} from './Scoring';
import './style.css';

function Workspace({benchmark}: {benchmark: Benchmark}) {
  const [model, setModel] = useState<Model>('Random Forest');
  const [percentile, setPercentile] = useState(benchmark['Random Forest'].cost_percentile);
  const report = benchmark[model];
  const operating = report.operating_points[Math.round(percentile*2)];
  return <main className="layout" id="main">
    <header className="header">
      <div><div className="eyebrow"><Activity size={15}/> Scania APS benchmark</div><h1>Rare event lab<span>.</span></h1>
        <p>Compare four detectors and examine what an operating threshold costs.</p></div>
      <section className="prevalence"><strong>{pc.format(benchmark.population.baseline_ap)}</strong><span>Failures in the test set</span>
        <small>{int.format(benchmark.population.positive)} of {int.format(benchmark.population.test)} observations</small></section>
    </header>
    <div className="workspace-grid">
      <section className="report">
        <div className="section-head"><div><h2>Precision–recall</h2><p>Official held-out Scania test set</p></div></div>
        <PRChart benchmark={benchmark} model={model}/>
        <div className="table-scroll leaderboard"><table><thead><tr><th>Detector</th><th>Avg. precision</th><th>Bootstrap interval</th></tr></thead>
          <tbody>{modelNames.map(name => <tr key={name} className={name === model ? 'active-model' : undefined}>
            <th scope="row"><button onClick={() => {setModel(name);setPercentile(benchmark[name].cost_percentile);}} aria-pressed={name === model}>{name}</button></th>
            <td>{benchmark[name].average_precision.toFixed(3)}</td><td>{benchmark[name].ap_interval.map(value => value.toFixed(3)).join('–')}</td>
          </tr>)}</tbody>
        </table></div>
      </section>
      <section className="report threshold">
        <div className="section-head"><div><h2>Operating point</h2><p>{model}</p></div><SlidersHorizontal size={20}/></div>
        <div className="threshold-body">
          <label htmlFor="threshold">Validation score percentile <output htmlFor="threshold">{percentile.toFixed(1)}</output></label>
          <input id="threshold" type="range" min={0} max={100} step={0.5} value={percentile} onChange={event => setPercentile(Number(event.target.value))}/>
          <div className="actions presets"><button className="outline" onClick={() => setPercentile(report.cost_percentile)}>Lowest validation cost</button>
            <button className="outline" onClick={() => setPercentile(report.f1_percentile)}>Best validation F1</button></div>
          <dl className="operating"><div><dt>Precision</dt><dd>{pc.format(operating.precision)}</dd></div>
            <div><dt>Recall</dt><dd>{pc.format(operating.recall)}</dd></div>
            <div><dt>F1</dt><dd>{operating.f1.toFixed(3)}</dd></div>
            <div><dt>Benchmark cost</dt><dd>{int.format(operating.cost)}</dd></div>
          </dl>
          <div className="confusion">
            <div><span>Detected failures</span><strong>{int.format(operating.tp)}</strong></div>
            <div><span>Missed failures</span><strong className="highlight">{int.format(operating.fn)}</strong></div>
            <div><span>False alerts</span><strong>{int.format(operating.fp)}</strong></div>
            <div><span>Correct clears</span><strong>{int.format(operating.tn)}</strong></div>
          </div>
          <p className="format-note">Cost weights are {benchmark.population.miss_cost} per missed failure and {benchmark.population.false_alert_cost} per false alert. Metrics describe the held-out test set.</p>
        </div>
      </section>
    </div>
    <Scoring model={model} percentile={percentile}/>
  </main>;
}

function App() {
  const [overview, setOverview] = useState(location.hash === '#overview');
  const [benchmark, setBenchmark] = useState<Benchmark>();
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const sync = () => {setOverview(location.hash === '#overview'); window.scrollTo(0,0);};
    window.addEventListener('hashchange',sync);
    return () => window.removeEventListener('hashchange',sync);
  }, []);
  useEffect(() => {
    const abort = new AbortController();
    setError('');
    request<Benchmark>('benchmark',{signal:abort.signal}).then(setBenchmark)
      .catch(failure => {if (!abort.signal.aborted) setError((failure as Error).message);});
    return () => abort.abort();
  }, [attempt]);
  return <><a className="skip" href="#main">Skip to content</a><nav><div className="layout navigation">
    <a className="brand" href="#overview"><img src="/logo.svg" alt="" width={37} height={37}/>RareSignal</a>
    <div className="nav-links"><a href="#workspace" aria-current={overview ? undefined : 'page'}>Detection lab</a><a href="#overview" aria-current={overview ? 'page' : undefined}>Overview</a></div>
    <a href="/docs" className="api">API <ArrowUpRight size={14}/></a>
  </div></nav>
  {overview ? <main className="layout overview" id="main"><header className="header"><div className="eyebrow"><Activity size={15}/> Rare event detection</div>
    <h1>Find the failures hidden in routine telemetry<span>.</span></h1>
    <p>Use the Scania air pressure system benchmark to compare supervised and novelty detectors, then score compatible measurements at a selected operating point.</p>
    <a className="primary" href="#workspace">Open the detection lab <ArrowRight size={15}/></a></header>
    <div className="preview"><img src="/workspace.png" alt="RareSignal showing precision–recall models and threshold controls"/></div></main> :
    benchmark ? <Workspace benchmark={benchmark}/> : <main className="layout state" id="main">{error ?
      <div role="alert">{error} <button className="outline" onClick={() => setAttempt(attempt+1)}>Retry</button></div> :
      <p role="status">Loading the detector benchmark…</p>}</main>}
    <footer className="layout"><span>RareSignal</span><a href="https://doi.org/10.24432/C51S51">UCI Scania dataset <ArrowUpRight size={13}/></a></footer>
  </>;
}

createRoot(document.getElementById('root')!).render(<App/>);
