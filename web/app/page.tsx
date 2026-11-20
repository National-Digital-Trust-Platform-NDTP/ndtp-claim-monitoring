import {getDashboard} from '../lib/data';
import type {Cluster,Anomaly,Explanation} from '../lib/data';
export const dynamic='force-dynamic';
function short(s:string, max=155){return s.length>max?s.slice(0,max).trimEnd()+'…':s}
function date(s:string){return new Date(s).toLocaleString('en-GB',{dateStyle:'medium',timeStyle:'short',timeZone:'UTC'})+' UTC'}
function Metric({label,value,hint}:{label:string;value:string|number;hint:string}){return <article className="metric"><p className="eyebrow">{label}</p><div className="metric-value">{value}</div><p className="muted">{hint}</p></article>}
function ClusterCard({cluster,anomaly,explanation}:{cluster:Cluster;anomaly?:Anomaly;explanation?:Explanation}){
 return <details className="cluster-card">
  <summary><div className="cluster-primary"><div className="cluster-tags"><span className="pill">Cluster {cluster.cluster_id}</span>{cluster.is_spike&&<span className="pill warning">Activity spike</span>}</div><h3>{short(cluster.representative_text,175)}</h3><span className="muted">{cluster.sources.join(' · ') || 'Unknown source'}</span></div><div className="cluster-side"><strong>{cluster.size}</strong><span className="muted">items</span><span aria-hidden="true">⌄</span></div></summary>
  <div className="cluster-body">{anomaly&&<div className="insight"><strong>Volume anomaly · z = {anomaly.z_score.toFixed(2)}</strong><p>{anomaly.reason}</p><p className="muted">Latest evaluated bucket: {date(anomaly.bucket_start)}</p></div>}
  {explanation?.top_words?.length>0&&<div className="insight"><strong>Words associated with flagged activity (LIME)</strong><div className="words">{explanation.top_words.filter(x=>x[1]>0).map(([w,v],i)=><span className="pill" key={i}>{w} {v.toFixed(2)}</span>)}</div></div>}
  <h4>Sample source items</h4><ul className="samples">{cluster.sample_claims.map((s,i)=><li key={i}>{s.url?.startsWith('https://')||s.url?.startsWith('http://')?<a href={s.url} target="_blank" rel="noopener noreferrer">{short(s.text,220)}</a>:short(s.text,220)}<span className="muted">{s.source}</span></li>)}</ul>
  </div></details>
}
export default async function Home({searchParams}:{searchParams:Promise<{view?:string}>}){
 const {view}=await searchParams;
 let result;
 try{result=await getDashboard()}catch(e){return <main className="wrap"><h1>NDTP Claim Monitoring</h1><section className="panel"><h2>Dashboard connection unavailable</h2><p>Check the server-side DATABASE_URL and PostgreSQL permissions.</p><pre>{process.env.NODE_ENV==='development'?String(e):'Database query failed'}</pre></section></main>}
 const {count,snapshot}=result;
 const clusters=snapshot?.clusters??[], anomalies=snapshot?.anomalies??[], explanations=snapshot?.explanations??[];
 const filtered=view==='spikes'?clusters.filter(c=>c.is_spike):clusters;
 return <main className="wrap">
  <header className="header"><div className="brand"><span className="logo">◈</span><div><strong>NDTP</strong><small>National Digital Trust Platform</small></div></div><span className="header-status"><span className="dot"/>Research prototype</span></header>
  <div className="intro"><div><p className="eyebrow accent">PUBLIC INFORMATION INTELLIGENCE</p><h1>Claim Monitoring <span>Overview</span></h1><p className="subhead">An exploratory view of related discussions and unusual changes in mention volume.</p></div><div className="updated">{snapshot?<>Analysis updated<br/><strong>{date(snapshot.created_at)}</strong></>:<>Analysis not published<br/><strong>Run the Python analysis job</strong></>}</div></div>
  <div className="metrics"><Metric label="Database items" value={count.toLocaleString()} hint="Live count from Supabase"/><Metric label="Detected clusters" value={clusters.length.toLocaleString()} hint="Latest saved analysis"/><Metric label="Volume anomalies" value={anomalies.length.toLocaleString()} hint="Z-score above threshold"/><Metric label="Items analyzed" value={(snapshot?.analyzed_count??0).toLocaleString()} hint="Most recent analysis window"/></div>
  <section className="section"><div className="section-heading"><div><p className="eyebrow accent">ANALYSIS RESULTS</p><h2>Related claim clusters</h2><p className="muted">Groups generated with TF-IDF cosine similarity. Not a truth assessment.</p></div><div className="tabs"><a className={view!=='spikes'?'selected':''} href="/">All clusters</a><a className={view==='spikes'?'selected':''} href="/?view=spikes">Flagged only</a></div></div>
   {snapshot? filtered.length?<div className="clusters">{filtered.slice(0,50).map(c=><ClusterCard key={c.cluster_id} cluster={c} anomaly={anomalies.find(a=>a.cluster_id===c.cluster_id)} explanation={explanations.find(e=>e.cluster_id===c.cluster_id)}/>)}</div>:<div className="empty">No clusters match this view.</div>:<div className="empty">No saved analysis yet. Run <code>python scripts/publish_analysis.py</code> and refresh.</div>}
   {filtered.length>50&&<p className="muted footnote">Showing the 50 largest matching clusters.</p>}
  </section>
  <section className="section"><div className="section-heading"><div><p className="eyebrow accent">UNUSUAL ACTIVITY</p><h2>Detected volume spikes</h2></div></div>
  {anomalies.length?<div className="anomaly-list">{anomalies.slice(0,20).map(a=><article className="anomaly" key={a.cluster_id}><div className="z">z {a.z_score.toFixed(2)}</div><div><strong>{short(a.representative_text,130)}</strong><p>{a.reason}</p><small>{date(a.bucket_start)} · {a.bucket_count} mentions in latest bucket</small></div></article>)}</div>:<div className="empty">No statistically flagged spikes in the latest snapshot. This does not mean there are no misleading claims.</div>}
  </section><footer>NDTP research prototype · Automated clustering and volume anomalies support human review; they do not verify factual accuracy.</footer>
 </main>
}
