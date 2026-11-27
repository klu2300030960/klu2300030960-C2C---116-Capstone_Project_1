import {useState, useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import {calculate, Inputs, levels, Level} from './risk';
import './style.css';

interface EventData extends Inputs {
  risk_score:number; risk_level:Level; timestamp:string; recommended_action:string;
}
interface Stats {
  total_events:number; anomalies:number; critical_events:number; risk_distribution:Record<Level, number>;
}
const example: Inputs = {handshake_gap:53.56,tx_rate:411.47,rx_rate:286.07,packet_rate:22.68,anomaly:false};
const fields = {handshake_gap:'Handshake gap',tx_rate:'Transmit rate',rx_rate:'Receive rate',packet_rate:'Packet rate'} as const;
type Field = keyof typeof fields;
const keys = Object.keys(fields) as Field[];

async function read<T>(path:string): Promise<T> {
  const response = await fetch(path, {cache:'no-store'});
  if (!response.ok) throw Error('Check that FastAPI is running on port 8000, then click Refresh.');
  return await response.json();
}

function Calculator({initial, source}:{initial:Inputs;source:string}) {
  const [values,setValues] = useState<Record<Field,string>>(() => Object.fromEntries(keys.map(k=>[k,String(initial[k])])) as Record<Field,string>);
  const [flag,setFlag] = useState(initial.anomaly);
  const valid = keys.every(k => values[k].trim() !== '' && Number.isFinite(Number(values[k])) && Number(values[k]) >= 0);
  const numbers = Object.fromEntries(keys.map(k => [k,Number(values[k])])) as Record<Field,number>;
  const result = calculate({...numbers,anomaly:flag});
  return <section><h2>Risk calculator</h2><p>{source} Edit any input to try a scenario locally.</p>
    <div className="inputs">{keys.map(k=><label key={k}>{fields[k]}<input type="number" min="0" step="any" value={values[k]} onChange={e=>setValues({...values,[k]:e.target.value})}/></label>)}</div>
    <label className="check"><input type="checkbox" checked={flag} onChange={e=>setFlag(e.target.checked)}/> Isolation Forest flagged an anomaly</label>
    {valid ? <div className="result"><strong>{result.score} / 100 · {result.level}</strong><p>Handshake {result.handshake.toFixed(2)} + traffic {result.traffic.toFixed(2)} + packets {result.packets.toFixed(2)}. Base score {result.base}.{flag && ' Anomaly minimum applies at 75.'}</p></div> : <p>Enter a nonnegative number in every field.</p>}
  </section>;
}

function Trend({events}:{events:EventData[]}) {
  const data = events.slice(-20);
  const x = (i:number)=>48+i*554/Math.max(1,data.length-1);
  const y = (score:number)=>151-score*1.32;
  return <section><h2>Risk trend</h2><p>Last 20 simulations run on this page, in click order.</p>
    {data.length ? <svg viewBox="0 0 640 185" role="img" aria-label={'Simulation scores in order: '+data.map(e=>e.risk_score).join(', ')}>
      {[0,50,100].map(v=><g key={v}><text x="3" y={y(v)+4}>{v}</text><line x1="44" x2="610" y1={y(v)} y2={y(v)}/></g>)}
      <polyline points={data.map((e,i)=>x(i)+','+y(e.risk_score)).join(' ')} />
      {data.map((e,i)=><circle key={i} cx={x(i)} cy={y(e.risk_score)} r="4"><title>{e.timestamp} · {e.risk_score}/100</title></circle>)}
      <text x="44" y="178">Earlier</text><text x="607" y="178" textAnchor="end">Later</text>
    </svg> : <div className="empty">Run a simulation to plot its score.</div>}</section>;
}

function App(){
  const [stats,S]=useState<Stats|null>(null);
  const [events,E]=useState<EventData[]>([]);
  const [busy,B]=useState(true);
  const [error,F]=useState('');
  async function update(mode?:'normal'|'anomaly'){
    B(true); F('');
    let recorded=false;
    try {
      if(mode){
        const event=await read<EventData>('/api/analyze/'+mode);
        if(!Number.isFinite(event.risk_score) || !levels.includes(event.risk_level)) throw Error('Unexpected event response from FastAPI.');
        E(previous=>[...previous.slice(-19),event]); recorded=true;
      }
      const next=await read<Stats>('/api/stats');
      if(!next.risk_distribution || !levels.every(k=>Number.isFinite(next.risk_distribution[k]))) throw Error('Unexpected statistics response from FastAPI.');
      S(next);
    } catch(err){F((recorded?'Simulation returned. Statistics refresh failed. ':'')+(err instanceof Error?err.message:'Request failed.'))}
    finally{B(false)}
  }
  useEffect(()=>{void update()},[]);
  const latest=events[events.length-1];
  const cards=[['Stored events',stats?.total_events],['Detected anomalies',stats?.anomalies],['Critical events',stats?.critical_events],['Anomaly rate',stats ? (stats.total_events ? (100*stats.anomalies/stats.total_events).toFixed(1) : '0')+'%':undefined]];
  return <main><header><p className="eyebrow">Adaptive VPN / Simulated telemetry</p><h1>VPN risk dashboard</h1></header>
    <nav aria-label="Simulation controls"><button disabled={busy} onClick={()=>update('normal')}>Simulate normal activity</button><button disabled={busy} onClick={()=>update('anomaly')}>Simulate suspicious activity</button><button disabled={busy} onClick={()=>update()}>Refresh statistics</button></nav>
    {busy && <p role="status">Reading from FastAPI…</p>}{error && <p role="alert">{error}</p>}
    <div className="cards">{cards.map(([label,value])=><section key={label}><small>{label}</small><strong>{value??'—'}</strong></section>)}</div>
    <div className="graphs"><section><h2>Risk distribution</h2><p>Counts in the backend history window (up to 500 events).</p>{levels.map(level=>{
      const n=stats?.risk_distribution[level];
      return <div className="row" key={level}><span>{level}</span><div className="track"><i className={level} style={{width:(stats?.total_events?100*(n??0)/stats.total_events:0)+'%'}}/></div><b>{n??'—'}</b></div>
    })}</section><Trend events={events}/></div>
    {latest && <section className="latest"><div><small>Last simulation on this page</small><h2>{latest.risk_score} / 100 · {latest.risk_level}</h2></div><div><small>Recommended action</small><p>{latest.recommended_action}</p></div></section>}
    <Calculator key={latest ? JSON.stringify(latest) : 'example'} initial={latest??example} source={latest?'Starting values come from the last simulation. FastAPI scores before rounding its displayed inputs.':'Starting values come from your screenshot.'}/>
  </main>
}
createRoot(document.getElementById('root')!).render(<App/>);
