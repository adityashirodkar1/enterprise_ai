import { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpen, ChevronRight, CircleAlert,
  Command, FileText, GitFork, Layers3, LoaderCircle,
  MessageSquare, Network, Plus, Search, ShieldCheck, X,
} from 'lucide-react';
import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Inspector, Workflow } from './workflow';
import './styles.css';

const sample = 'Should NexusWorks enter the European market with Azure Agent?';
const activeStates = new Set(['queued', 'running']);
const statuses = {
  queued: 'Queued', running: 'In progress', review: 'Awaiting review',
  completed: 'Completed', failed: 'Failed',
};
const tabs = [
  ['workflow', 'Workflow', Network],
  ['report', 'Decision report', FileText],
  ['evidence', 'Evidence', BookOpen],
];

async function api(path, options) {
  const response = await fetch('/api' + path, {
    ...options,
    headers: { ...(options?.body ? { 'Content-Type': 'application/json' } : {}), ...options?.headers },
  });
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(typeof data.detail === 'string' ? data.detail : 'The request could not be completed.');
    error.status = response.status;
    throw error;
  }
  return data;
}

function statusText(run) {
  const decision = run?.state?.human_decision;
  return run?.status === 'completed' && decision ? decision[0].toUpperCase() + decision.slice(1) : statuses[run?.status] || 'Ready';
}

function RunBadge({ run }) {
  return <span className={'run-badge run-' + (run?.status || 'ready')}><i />{statusText(run)}</span>;
}

function Sidebar() {
  return (
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark"><GitFork size={22} strokeWidth={2.3} /></span><div>DecisionGraph <b>AI</b><span>Research & decisions</span></div></div>
        <div className="side-workspace"><span className="workspace-logo">N</span><div><strong>NexusWorks</strong><small>Company workspace</small></div></div>
        <div className="sidebar-bottom"><div className="runtime"><span className="runtime-icon"><Layers3 size={17} /></span><div><strong>Local inference</strong><small>Qwen & Gemma</small></div></div></div>
      </aside>
  );
}

function Composer({ question, setQuestion, onSubmit, busy }) {
  const input = useRef(null);
  return (
    <section className="composer" aria-labelledby="composer-title">
      <div className="composer-pattern" aria-hidden="true"><span /><span /><span /><span /></div>
      <div className="composer-content">
        <div className="composer-heading">
          <span className="composer-icon"><Command size={20} /></span>
          <div><h2 id="composer-title">Start an investigation</h2><p>Ask a technology or SaaS question for the research team to investigate.</p></div>
        </div>
        <form onSubmit={onSubmit}>
          <label className="sr-only" htmlFor="question">Business question</label>
          <div className="question-box">
            <textarea ref={input} id="question" rows="2" maxLength="3000" value={question} onChange={event => setQuestion(event.target.value)}
              placeholder="What decision are you evaluating?"
              onKeyDown={event => { if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') event.currentTarget.form.requestSubmit(); }} />
            <div className="composer-actions">
              <span className="shortcut"><kbd>Ctrl</kbd> <kbd>↵</kbd></span>
              <button type="submit" className="button primary" disabled={busy || !question.trim()}>
                {busy ? <LoaderCircle className="spin" size={16} /> : <ArrowRight size={16} />} Run investigation
              </button>
            </div>
          </div>
          <button className="example" type="button" onClick={() => { setQuestion(sample); input.current.focus(); }}>
            <span>Try an example</span> European launch for Azure Agent <ArrowUpRight size={13} />
          </button>
        </form>
      </div>
    </section>
  );
}

function ReviewForm({ detail, onReview, busy }) {
  const [editing, setEditing] = useState(false);
  const [feedback, setFeedback] = useState('');
  const review = detail?.review;
  if (!review || detail.status !== 'review') return null;
  return (
    <section className="review-form">
      <div className="review-heading"><span className="tone-orange node-icon"><ShieldCheck size={18} /></span><div><h3>Human review</h3>
        <p>Draft {review.revision_count + 1}. {review.max_revisions - review.revision_count} revision requests remaining.</p></div></div>
      {editing && <div className="feedback"><label htmlFor="feedback">Revision feedback</label><textarea id="feedback" maxLength="3000" value={feedback} onChange={event => setFeedback(event.target.value)} placeholder="What should the team recheck?" /></div>}
      {review.error && <p role="alert" className="error-text">{review.error}</p>}
      <div className="review-actions">
        {review.choices.includes('needs_revision') && (
          editing ? <><button className="button secondary" onClick={() => setEditing(false)}>Cancel</button>
            <button className="button primary" disabled={busy || !feedback.trim()} onClick={() => onReview('needs_revision', feedback)}>Send revision request</button></>
          : <button className="button secondary" disabled={busy} onClick={() => setEditing(true)}>Request revision</button>
        )}
        {!editing && <><button className="button danger" disabled={busy} onClick={() => onReview('rejected')}>Reject</button>
          <button className="button primary" disabled={busy} onClick={() => onReview('approved')}>Approve report</button></>}
      </div>
    </section>
  );
}

function Report({ detail, onReview, busy }) {
  const report = detail?.review?.report || detail?.state?.final_report;
  function download() {
    const url = URL.createObjectURL(new Blob([report], { type: 'text/markdown;charset=utf-8' }));
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'decisiongraph-report.md';
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <section className="panel report">
    <div className="panel-header"><span className="section-icon"><FileText size={19} /></span><div><h2>Decision report</h2><p>Recommendation, findings, and cited evidence</p></div>
      {report && <button className="button secondary panel-action" onClick={download}><ArrowDownToLine size={16} /> Download</button>}</div>
    {report ? <><article className="markdown"><Markdown remarkPlugins={[remarkGfm]}>{report}</Markdown></article>
      <ReviewForm key={(detail?.review?.revision_count ?? '') + detail?.status} detail={detail} onReview={onReview} busy={busy} />
    </> : <div className="empty-panel"><FileText size={29} /><h3>No report yet</h3><p>The report will appear after synthesis and evidence verification.</p></div>}
  </section>;
}

function Evidence({ detail }) {
  const [filter, setFilter] = useState('');
  const evidence = Object.entries(detail?.state?.evidence || {});
  const relationships = detail?.state?.relationships || [];
  const needle = filter.trim().toLowerCase();
  const sources = evidence.filter(([key, item]) => (key + ' ' + item.source + ' ' + item.excerpt).toLowerCase().includes(needle));
  return <section className="panel evidence-panel">
    <div className="panel-header"><span className="section-icon"><BookOpen size={19} /></span><div><h2>Evidence library</h2><p>{evidence.length} source excerpts · {relationships.length} workbook relationships</p></div></div>
    {evidence.length > 0 ? <>
      <label className="evidence-search"><Search size={18} /><input type="search" value={filter} onChange={event => setFilter(event.target.value)} placeholder="Find an evidence ID, source, or term" /></label>
      <div className="evidence-list">{sources.length === 0 && <p>No sources match your search.</p>}
        {sources.map(([key, item]) => {
          const url = item.source.match(/https?:\/\/[^\s]+$/)?.[0];
          const title = url ? item.source.replace(/\s+·\s+https?:\/\/[^\s]+$/, '') : item.source;
          return <details key={key}><summary><span className="source-id">{key}</span><strong>{title}</strong><ChevronRight size={16} /></summary>
            {url && <a href={url} rel="noreferrer" target="_blank">Open source <ArrowUpRight size={13} /></a>}<p>{item.excerpt}</p></details>;
        })}</div></> : <div className="empty-panel"><BookOpen size={28} /><h3>No evidence yet</h3><p>Source excerpts will appear here as the report takes shape.</p></div>}
    {relationships.length > 0 && <details className="relations"><summary>Workbook relationships ({relationships.length})</summary>
      <ul>{relationships.map((edge, index) => <li key={index}>{edge.from.label} <span>{edge.relationship}</span> {edge.to.label}<small>{edge.source}</small></li>)}</ul></details>}
  </section>;
}

function App() {
  const [runId, setRunId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [events, setEvents] = useState([]);
  const [tab, setTab] = useState('workflow');
  const [selected, select] = useState('supervisor');
  const [question, setQuestion] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [connecting, setConnecting] = useState(true);

  function showRun(id) {
    setTab('workflow');
    select('supervisor');
    setError('');
    setDetail(null);
    setEvents([]);
    setRunId(id);
  }

  useEffect(() => {
    let live = true;
    const url = new URL(window.location.href);
    if (url.searchParams.has('run')) {
      url.searchParams.delete('run');
      window.history.replaceState(null, '', url);
    }
    api('/current')
      .then(result => { if (live) setRunId(result.id); })
      .catch(() => { if (live) setError('DecisionGraph API is unavailable. Start the workspace server and reload.'); })
      .finally(() => { if (live) setConnecting(false); });
    return () => { live = false; };
  }, []);

  useEffect(() => {
    if (!runId) return;
    let stopped = false;
    let timer;
    let cursor = 0;
    async function poll() {
      try {
        const next = await api('/runs/' + encodeURIComponent(runId) + '?after=' + cursor);
        if (stopped) return;
        if (next.events.length) {
          cursor = next.events.at(-1).id;
          setEvents(previous => {
            const merged = new Map(previous.map(event => [event.id, event]));
            for (const event of next.events) merged.set(event.id, event);
            return [...merged.values()];
          });
        }
        setDetail(next);
        if (activeStates.has(next.status)) timer = setTimeout(poll, 1250);
      } catch (failure) {
        if (stopped) return;
        if (failure.status === 404) {
          showRun(null);
          return;
        }
        setError(failure.message);
        timer = setTimeout(poll, 3500);
      }
    }
    poll();
    return () => { stopped = true; clearTimeout(timer); };
  }, [runId, refresh]);

  async function act(path, body, onSuccess, method = 'POST') {
    setBusy(true);
    setError('');
    try {
      const result = await api(path, { method, body: body ? JSON.stringify(body) : undefined });
      onSuccess(result);
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }

  function startOver() {
    const reset = () => { setQuestion(''); showRun(null); };
    if (runId) act('/runs/' + runId, null, reset, 'DELETE');
    else reset();
  }

  function submit(event) {
    event.preventDefault();
    if (!question.trim() || busy) return;
    act('/runs', { question }, result => { setQuestion(''); showRun(result.id); });
  }
  function review(decision, feedback = '') {
    act('/runs/' + runId + '/review', { decision, feedback }, () => {
      setDetail(previous => ({ ...previous, status: 'queued', review: null }));
      if (decision === 'needs_revision') setTab('workflow');
      setRefresh(value => value + 1);
    });
  }

  function inspect(stage) {
    select(stage);
    if (window.matchMedia('(max-width: 1060px)').matches) {
      const behavior = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth';
      document.getElementById('inspector-title')?.scrollIntoView({ block: 'start', behavior });
    }
  }

  const focused = detail?.state || {};
  const revision = focused.revision_count || 0;
  const stageStatuses = Object.fromEntries(events.filter(event => event.type === 'stage').map(event => [
    event.stage, event.revision < revision && ['completed', 'waiting'].includes(event.state)
      ? { ...event, state: 'prior' }
      : event,
  ]));
  if (detail?.status === 'review' && !stageStatuses.human_review) stageStatuses.human_review = { state: 'waiting' };
  const pending = detail && activeStates.has(detail.status);
  const unavailable = detail?.status === 'failed';
  return (
    <div className="shell">
      <Sidebar />
      <div className="frame">
        <header className="topbar">
          <span className="brand-mark mobile-brand" aria-hidden="true"><GitFork size={17} /></span>
          <div className="breadcrumbs"><span>NexusWorks</span><ChevronRight size={14} /><strong>Research workspace</strong></div>
          <button className="button top-new" onClick={startOver} disabled={busy || connecting} aria-label="New investigation"><Plus size={17} /> <span>New investigation</span></button>
        </header>
        <main>
          <div className="page-heading"><div>
            <h1>{runId ? 'Investigation' : 'Research workspace'}</h1>
            <p>Coordinate research, inspect evidence, and review strategic decisions.</p>
          </div><RunBadge run={detail} /></div>
          {error && <div className="error-banner" role="alert"><CircleAlert size={18} /><span>{error}</span><button className="icon-button" onClick={() => setError('')} aria-label="Dismiss error"><X size={17} /></button></div>}
          {runId ? <section className="run-overview panel">
            <div className="run-question"><span className="composer-icon"><MessageSquare size={19} /></span><div>
              <p>Business question</p><h2>{detail?.question || 'Loading investigation…'}</h2>
            </div></div>
            {pending && <span className="run-progress"><LoaderCircle size={16} className="spin" /> {detail.status === 'queued' ? 'Waiting for the local model worker' : 'Research in progress'}</span>}
            {detail?.status === 'review' && <button className="button primary" onClick={() => setTab('report')}>Review draft <ArrowRight size={16} /></button>}
            {unavailable && <button className="button secondary" disabled={busy} onClick={() => act('/runs/' + runId + '/retry', null, () => setRefresh(value => value + 1))}>Resume investigation</button>}
            {detail?.error && <p className="error-text">{detail.error}</p>}
          </section> : <Composer question={question} setQuestion={setQuestion} onSubmit={submit} busy={busy || connecting} />}
          <nav className="tabs" aria-label="Investigation views">
            {tabs.map(([key, label, Icon]) => <button key={key} aria-current={key === tab ? 'page' : undefined} onClick={() => setTab(key)}>
              <Icon size={17} />{label}{key === 'evidence' && focused.evidence && <span>{Object.keys(focused.evidence).length}</span>}
            </button>)}
            {runId && detail && <small>Draft {(focused.revision_count || 0) + 1}</small>}
          </nav>
          {tab === 'workflow' && <div className="workspace-grid">
            <Workflow selected={selected} select={inspect} statuses={stageStatuses} />
            <Inspector selected={selected} statuses={stageStatuses} detail={detail} events={events}
              onReport={() => setTab('report')} onEvidence={() => setTab('evidence')} />
          </div>}
          {tab === 'report' && <Report detail={detail} onReview={review} busy={busy} />}
          {tab === 'evidence' && <Evidence key={runId || 'empty'} detail={detail} />}
        </main>
      </div>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);
