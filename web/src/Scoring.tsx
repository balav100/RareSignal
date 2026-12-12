import {useRef, useState} from 'react';
import {ArrowDownToLine, FileUp, Play} from 'lucide-react';
import {request, type Model, type UploadResult} from './api';

export function Scoring({model, percentile}: {model: Model; percentile: number}) {
  const [output, setOutput] = useState<UploadResult>();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [filename, setFilename] = useState('');
  const upload = useRef<HTMLInputElement>(null);

  async function score(file?: File) {
    setBusy(true);
    setError('');
    try {
      let source: Blob;
      if (file) {
        if (!file.name.toLowerCase().endsWith('.csv') || file.size > 1_500_000) throw new Error('Choose a CSV of at most 1.5 MB.');
        source = file;
      } else {
        const sample = await fetch('/api/sample.csv', {signal: AbortSignal.timeout(15_000)});
        if (!sample.ok) throw new Error('Could not load the measured examples.');
        source = await sample.blob();
      }
      const query = new URLSearchParams({model, percentile: String(percentile)});
      const result = await request<UploadResult>('score?' + query, {
        method: 'POST', headers: {'Content-Type':'text/csv'}, body: source,
      });
      setFilename(file?.name ?? 'Scania test examples');
      setOutput(result);
    } catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  function save() {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([JSON.stringify(output, null, 2)], {type:'application/json'}));
    link.download = 'raresignal-scores.json';
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  return <section className="scoring" aria-labelledby="score-title" id="score">
    <header className="section-head"><div><h2 id="score-title">Score telemetry rows</h2><p>Uses {model} at the {percentile.toFixed(1)}th validation percentile.</p></div>
      <div className="actions"><button className="primary" disabled={busy} onClick={() => void score()}><Play size={15}/> Score sample</button>
        <button className="outline" disabled={busy} onClick={() => upload.current?.click()}><FileUp size={15}/> Upload CSV</button>
        <input type="file" aria-label="Choose compatible telemetry CSV" accept=".csv,text/csv" ref={upload} hidden
          onChange={event => {const file = event.target.files?.[0]; event.target.value = ''; if (file) void score(file);}}/>
      </div>
    </header>
    <p className="format-note">Use the sample header and supply up to 2,000 rows. <a href="/api/sample.csv">Download sample CSV <ArrowDownToLine size={14}/></a></p>
    {busy && <p role="status" className="message">Scoring telemetry…</p>}
    {error && <p role="alert" className="message error">{error}</p>}
    {output && <>
      <div className="section-head results-head"><div><h3>{filename}</h3><p>{output.results.filter(row => row.flagged).length} of {output.results.length} flagged · {output.model} · {output.percentile}th percentile</p></div>
        <button className="outline" onClick={save}><ArrowDownToLine size={14}/> Export scores</button></div>
      <div className="table-scroll"><table><thead><tr><th>Row</th><th>Score</th><th>Decision</th><th>Missing fields</th><th>Largest observed sensor deviations</th></tr></thead>
        <tbody>{output.results.map((row,index) => <tr key={index}><th scope="row">{index+1}</th><td>{row.score.toPrecision(4)}</td>
          <td className={row.flagged ? 'highlight' : undefined}>{row.flagged ? 'Flagged' : 'Below threshold'}</td><td>{row.missing}</td>
          <td>{row.deviations.map(item => `${item.sensor}: ${item.scaled_deviation.toFixed(2)}`).join(' · ')}</td></tr>)}</tbody>
      </table></div>
    </>}
  </section>;
}
