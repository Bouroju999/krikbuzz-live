import React,{useEffect,useState,useRef} from "react";import{createRoot}from"react-dom/client";import{Activity,Trophy,MessageCircle,Brain,Radio,ChevronRight,Send, Zap,Shield,Menu,RefreshCw}from"lucide-react";import"./style.css";
const API=import.meta.env.VITE_API_URL||"http://localhost:8000";const WS=API.replace(/^http/,"ws")+"/ws?matchId=demo";
function LiveCricbuzz(){
const[data,setData]=useState(null),[status,setStatus]=useState(null),[selected,setSelected]=useState(null),[scorecard,setScorecard]=useState(null),[commentary,setCommentary]=useState(null),[error,setError]=useState(""),[loading,setLoading]=useState(false),[filter,setFilter]=useState("Live"),[detailTab,setDetailTab]=useState("Scorecard");
const api=import.meta.env.VITE_API_URL||"http://localhost:8000";
const matches=Array.isArray(data?.matches)?data.matches:Object.values(data?.series||{}).flatMap(s=>s.matches||[]);
const getTeams=m=>[m.team1||m.teams?.[0]||{},m.team2||m.teams?.[1]||{}];
const teamName=t=>t.short_name||t.shortName||t.name||t.team_name||"TBC";
const formatInn=x=>[x.runs??x.score??x.totalRuns,x.wickets??x.wkts,x.overs!=null?x.overs+" ov":null].filter(v=>v!==null&&v!==undefined).join("/");
 const teamScore=(t,m,side)=>{const inns=Array.isArray(t.innings)?t.innings:[];if(inns.length)return inns.map(formatInn).filter(Boolean).join("  ");const direct=t.score??t.score_text??t.scoreText??m[side+"Score"]??m[side+"_score"];if(typeof direct==="string"||typeof direct==="number")return String(direct);if(direct&&typeof direct==="object")return formatInn(direct)||[direct.runs,direct.wickets,direct.overs!=null?direct.overs+" ov":null].filter(v=>v!==null&&v!==undefined).join("/");return "—";};
const matchStatus=m=>String(m.status||m.state||m.match_status||"Upcoming");
const isLive=m=>/live|in progress|innings|stumps|break/i.test(matchStatus(m));
async function load(){
 try{
  const sr=await fetch(api+"/api/cricbuzz/status"),st=await sr.json();setStatus(st);
  if(!st.configured){setError("Add APISH_API_KEY in Render to connect the live cricket feed.");return}
  const r=await fetch(api+"/api/cricbuzz/matches/live"),d=await r.json();
  if(!r.ok)throw Error(d.detail||d.error||"Could not load live matches");
  const list=Array.isArray(d)?d:(d.matches||d.matchDetails||[]);
  setData({matches:list});setError("");
 }catch(e){setError(e.message)}
}
async function openMatch(m){
 const id=m.match_id??m.matchId??m.id;
 setSelected(m);setScorecard(null);setCommentary(null);setDetailTab("Scorecard");setLoading(true);
 if(!id){setError("This match does not include a match ID.");setLoading(false);return}
 try{
  const [sr,cr]=await Promise.all([fetch(api+"/api/cricbuzz/matches/"+encodeURIComponent(id)+"/scorecard"),fetch(api+"/api/cricbuzz/matches/"+encodeURIComponent(id)+"/commentary")]);
  const [sd,cd]=await Promise.all([sr.json(),cr.json()]);
  if(!sr.ok)throw Error(sd.detail||sd.error||"Scorecard unavailable");
  setScorecard(sd);setCommentary(cr.ok?cd:null);
  if(!cr.ok)setError(cd.detail||"Commentary is temporarily unavailable.");
 }catch(e){setError(e.message)}
 finally{setLoading(false)}
}
useEffect(()=>{load();const t=setInterval(load,30000);return()=>clearInterval(t)},[]);
useEffect(()=>{const close=e=>{if(e.key==="Escape")setSelected(null)};window.addEventListener("keydown",close);return()=>window.removeEventListener("keydown",close)},[]);
const shown=matches.filter(m=>filter==="All"||(filter==="Live"&&isLive(m))||(filter==="Upcoming"&&!isLive(m)));
const innings=scorecard?.innings||scorecard?.scorecard?.innings||[];
const commItems=commentary?.items||commentary?.commentary||commentary?.comments||commentary?.commentaryList||[];
return <div className="flash-page">
 <header className="flash-header"><a className="flash-brand" href="/" aria-label="Krikbuzz Live home"><span className="flash-logo">K</span><span>KRiK<span>BUZZ</span></span><small>LIVE</small></a><nav className="flash-nav"><a className="active" href="#live">Scores</a><a href="https://www.cricbuzz.com/cricket-schedule/series" target="_blank" rel="noreferrer">Schedule</a><a href="https://www.cricbuzz.com/cricket-scorecard-archives" target="_blank" rel="noreferrer">Archives</a><a href="https://www.cricbuzz.com/cricket-news" target="_blank" rel="noreferrer">News</a><a href="https://www.cricbuzz.com/cricket-series" target="_blank" rel="noreferrer">Series</a><a href="https://www.cricbuzz.com/cricket-team" target="_blank" rel="noreferrer">Teams</a><a href="https://www.cricbuzz.com/cricket-videos" target="_blank" rel="noreferrer">Videos</a><a href="https://www.cricbuzz.com/cricket-stats/rankings" target="_blank" rel="noreferrer">Rankings</a></nav><a className="flash-source" href="https://www.cricbuzz.com/cricket-match/live-scores" target="_blank" rel="noreferrer">Open Cricbuzz ↗</a></header>
 <div className="flash-subnav"><span>CRICKET</span><span>›</span><b>LIVE SCORES</b><a href="https://www.cricbuzz.com/cricket-match/live-scores" target="_blank" rel="noreferrer">Cricbuzz live scores ↗</a></div>
 <main className="flash-main" id="live">
  <div className="flash-heading"><div><div className="flash-kicker">CRICKET CENTRE</div><h1>Live cricket scores</h1><p>Every match. Every run. Updated automatically.</p></div><div className="flash-live-indicator"><i/> LIVE DATA <button onClick={load} title="Refresh scores"><RefreshCw size={15}/></button></div></div>
  <div className="flash-toolbar"><div className="flash-filters">{["All","Live","Upcoming"].map(x=><button className={filter===x?"selected":""} onClick={()=>setFilter(x)}>{x}</button>)}</div><a href="https://www.cricbuzz.com/cricket-match/live-scores" target="_blank" rel="noreferrer">More cricket scores ↗</a></div>
  {error&&<div className="flash-alert">{error}</div>}
  {!error&&!matches.length&&<div className="flash-empty">{status?.configured?"No live matches returned right now. Check Upcoming or refresh later.":"Waiting for the live cricket feed to connect."}</div>}
  <div className="flash-matchlist">{shown.map((m,i)=>{const [t1,t2]=getTeams(m);const id=m.match_id??m.matchId??m.id??i;const live=isLive(m);return <button className="flash-match" key={id} onClick={()=>openMatch(m)}>
   <div className="flash-match-meta"><span>{m.series_name||m.seriesName||m.series||"International cricket"}</span><span className={live?"flash-live-tag":""}>{live?"● LIVE":matchStatus(m)}</span></div>
   <div className="flash-match-body"><div className="flash-team"><b>{teamName(t1)}</b><strong>{teamScore(t1,m,"team1")}</strong></div><div className="flash-team"><b>{teamName(t2)}</b><strong>{teamScore(t2,m,"team2")}</strong></div></div>
   <div className="flash-match-foot"><span>{m.description||m.matchDesc||m.format||"Cricket match"}</span><span>{m.venue?.ground||m.venue||""}</span><span className="flash-open">Match details <ChevronRight size={14}/></span></div>
   <div className="flash-result">{matchStatus(m)}</div>
  </button>})}</div>
  <section className="flash-link-hub"><div><h3>Explore Cricbuzz</h3><p>Quick access to cricket coverage and reference pages.</p></div><div className="flash-footer-links"><a href="https://www.cricbuzz.com/cricket-match/live-scores" target="_blank" rel="noreferrer">Live scores ↗</a><a href="https://www.cricbuzz.com/cricket-schedule/upcoming-series/international" target="_blank" rel="noreferrer">International schedule ↗</a><a href="https://www.cricbuzz.com/cricket-scorecard-archives" target="_blank" rel="noreferrer">Scorecard archives ↗</a><a href="https://www.cricbuzz.com/cricket-news" target="_blank" rel="noreferrer">Latest news ↗</a><a href="https://www.cricbuzz.com/cricket-news/editorial/stats-analysis" target="_blank" rel="noreferrer">Stats & analysis ↗</a><a href="https://www.cricbuzz.com/cricket-series" target="_blank" rel="noreferrer">All series ↗</a><a href="https://www.cricbuzz.com/cricket-team" target="_blank" rel="noreferrer">Teams ↗</a><a href="https://www.cricbuzz.com/cricket-videos" target="_blank" rel="noreferrer">Videos & highlights ↗</a><a href="https://www.cricbuzz.com/cricket-stats/rankings" target="_blank" rel="noreferrer">Player & team rankings ↗</a><a href="https://www.cricbuzz.com/cricket-photo-gallery" target="_blank" rel="noreferrer">Photo gallery ↗</a><a href="https://www.cricbuzz.com/cricket-stats" target="_blank" rel="noreferrer">Records & statistics ↗</a><a href="https://www.cricbuzz.com/cricket-stats/points-table/test/icc-world-test-championship" target="_blank" rel="noreferrer">World Test Championship ↗</a><a href="https://www.cricbuzz.com/cricket-series/auctions" target="_blank" rel="noreferrer">Auction tracker ↗</a><a href="https://www.cricbuzz.com/mobileapps" target="_blank" rel="noreferrer">Cricbuzz apps ↗</a></div></section>
 </main>
 {selected&&<div className="flash-overlay" onMouseDown={e=>{if(e.target===e.currentTarget)setSelected(null)}}><section className="flash-modal" role="dialog" aria-modal="true" aria-label="Match details">
  <div className="flash-modal-head"><div><small>{selected.series_name||selected.seriesName||selected.series||"CRICKET MATCH"}</small><h2>{selected.description||selected.matchDesc||"Match centre"}</h2></div><button className="flash-close" onClick={()=>setSelected(null)} aria-label="Close popup">×</button></div>
  <div className="flash-modal-status">{matchStatus(selected)}</div>
  <div className="flash-modal-tabs">{["Scorecard","Commentary","Info"].map(x=><button className={detailTab===x?"selected":""} onClick={()=>setDetailTab(x)}>{x}</button>)}</div>
  <div className="flash-modal-content">{loading?<div className="flash-empty">Loading match details…</div>:detailTab==="Scorecard"?(
   innings.length?innings.map((inn,i)=><div className="flash-innings"><div className="flash-innings-title"><b>{inn.batting_team?.name||inn.battingTeam||"Innings "+(i+1)}</b><strong>{inn.score??inn.runs??0}/{inn.wickets??0} <small>({inn.overs??"—"} ov)</small></strong></div><div className="flash-table-head"><span>Batter</span><span>R</span><span>B</span><span>4s</span><span>6s</span><span>SR</span></div>{(inn.batting||inn.batsmen||[]).map(p=><div className="flash-table-row"><b>{p.name||p.batsman||"Batter"}</b><span>{p.runs??p.score??0}</span><span>{p.balls??0}</span><span>{p.fours??0}</span><span>{p.sixes??0}</span><span>{p.strike_rate??p.sr??"—"}</span></div>)}</div>):<div className="flash-empty">{scorecard?"Scorecard details are not available in the returned response.":"Scorecard is loading or not available."}</div>
  ):detailTab==="Commentary"?<div className="flash-commentary">{commItems.length?commItems.slice(0,30).map((item,i)=><div className="flash-commentary-row"><b>{item.over??item.overNumber??i+1}</b><p>{item.text||item.html||item.commentary||item.over_summary||JSON.stringify(item)}</p></div>):<div className="flash-empty">Commentary is not available yet.</div>}</div>:<div className="flash-info"><p><b>Venue:</b> {selected.venue?.ground||selected.venue||"Not provided"}</p><p><b>Match:</b> {selected.description||selected.matchDesc||"—"}</p><p><b>Status:</b> {matchStatus(selected)}</p><a href="https://www.cricbuzz.com/cricket-match/live-scores" target="_blank" rel="noreferrer">Open live scores on Cricbuzz ↗</a></div>}</div>
  <div className="flash-modal-foot"><span>Data via API.SH · independent Cricbuzz data provider</span><a href="https://www.cricbuzz.com/cricket-match/live-scores" target="_blank" rel="noreferrer">Open Cricbuzz ↗</a></div>
 </section></div>}
</div>
}
function App(){return <LiveCricbuzz/>;}
createRoot(document.getElementById("root")).render(<App/>);
