import {
  Activity, ArrowRight, BookOpen, BrainCircuit, ChartNoAxesCombined, Check,
  ChevronDown, CircleAlert, Coins, FileCheck2, FlaskConical, GitBranch, ListChecks,
  LoaderCircle, Network, ScanSearch, ShieldCheck, Waypoints,
} from 'lucide-react';

export const stages = {
  supervisor: { label: 'Supervisor', role: 'Research planning', icon: Waypoints, tone: 'blue', model: 'Qwen', description: 'Breaks the business question into targeted research assignments and sends them to the relevant specialists.' },
  market: { label: 'Market', role: 'Demand & competition', icon: ChartNoAxesCombined, tone: 'teal', model: 'Qwen', description: 'Looks for demand signals, competitors, and market conditions using public research sources.' },
  financial: { label: 'Financial', role: 'Costs & economics', icon: Coins, tone: 'orange', model: 'Qwen', description: 'Looks up internal financial and market records and checks relevant public-company benchmarks.' },
  rnd: { label: 'R&D', role: 'Technical readiness', icon: FlaskConical, tone: 'purple', model: 'Qwen', description: 'Investigates engineering dependencies and technical feasibility with product and public research evidence.' },
  internal_strategy: { label: 'Internal Strategy', role: 'Internal knowledge', icon: BookOpen, tone: 'blue', model: 'Qwen', description: 'Searches the indexed internal documents and answers with the excerpts it retrieves.' },
  synthesizer: { label: 'Synthesizer', role: 'Decision draft', icon: BrainCircuit, tone: 'blue', model: 'Gemma', description: 'Combines specialist findings, workbook records, and relationships into a proposed decision.' },
  verify: { label: 'Evidence Verification', role: 'Claim checks', icon: ScanSearch, tone: 'teal', model: 'Gemma', description: 'Checks that source IDs exist, evaluates whether cited excerpts support the claims, and flags gaps or conflicts.' },
  human_review: { label: 'Human Review', role: 'Approval gate', icon: ShieldCheck, tone: 'orange', description: 'Pauses the workflow for a reviewer to approve, reject, or request a revision.' },
  finalize: { label: 'Finalization', role: 'Record decision', icon: FileCheck2, tone: 'purple', description: 'Records the human decision on the verified report.' },
};

export const specialistKeys = ['market', 'financial', 'rnd', 'internal_strategy'];
const statusLabels = { idle: 'Pending', running: 'Running', completed: 'Done', failed: 'Failed', waiting: 'In review', prior: 'Prior draft' };

function StatusMark({ status }) {
  if (status === 'running') return <LoaderCircle size={13} className="spin state-running" />;
  if (status === 'completed') return <Check size={13} className="state-completed" />;
  if (status === 'failed') return <CircleAlert size={13} className="state-failed" />;
  return <span className={'status-dot state-' + status} />;
}

function NodeCard({ stageKey, selected, statuses, select }) {
  const stage = stages[stageKey];
  const status = statuses[stageKey]?.state || 'idle';
  const Icon = stage.icon;
  return (
    <button type="button" className={'node-card' + (selected === stageKey ? ' selected' : '')}
      onClick={() => select(stageKey)} aria-pressed={selected === stageKey}>
      <div className="node-top">
        <span className={'node-icon tone-' + stage.tone}><Icon size={17} strokeWidth={1.9} /></span>
        <span className={'node-status state-' + status}><StatusMark status={status} />{statusLabels[status]}</span>
      </div>
      <strong>{stage.label}</strong>
      <small>{stage.role}</small>
    </button>
  );
}

export function Workflow({ selected, select, statuses }) {
  const props = { selected, select, statuses };
  return (
    <section className="panel workflow-panel" aria-labelledby="workflow-title">
      <div className="panel-header">
        <span className="section-icon"><Network size={19} /></span>
        <div><h2 id="workflow-title">Agent workflow</h2><p>Select an agent to inspect its work.</p></div>
        <span className="workflow-tag"><GitBranch size={14} /> LangGraph</span>
      </div>
      <div className="graph">
        <div className="graph-single"><NodeCard stageKey="supervisor" {...props} /></div>
        <div className="graph-fan fan-out" aria-hidden="true"><i /><i /><i /><i /></div>
        <div className="graph-specialists">
          {specialistKeys.map(key => <NodeCard key={key} stageKey={key} {...props} />)}
        </div>
        <div className="graph-fan fan-in" aria-hidden="true"><i /><i /><i /><i /></div>
        <div className="graph-finish">
          {['synthesizer', 'verify', 'human_review', 'finalize'].map((key, index) =>
            <div className="finish-node" key={key}>
              {index > 0 && <ArrowRight className="finish-arrow" size={14} aria-hidden="true" />}
              <NodeCard stageKey={key} {...props} />
            </div>)}
        </div>
      </div>
      <div className="graph-footer"><span><span className="status-dot state-idle" /> Pending</span><span><span className="status-dot state-running" /> Running</span><span><span className="status-dot state-completed" /> Done</span><span><span className="status-dot state-waiting" /> In review</span></div>
    </section>
  );
}

function clock(timestamp) {
  return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function ActivityEntry({ event }) {
  if (event.type === 'model') {
    return <details className="model-event">
      <summary><span>{event.model} response <small>· {event.seconds}s</small></span><ChevronDown size={14} /></summary>
      <pre>{event.output}</pre>
    </details>;
  }
  const stageMessage = { running: 'Started', completed: 'Completed', waiting: 'Waiting for reviewer', failed: 'Failed' }[event.state];
  const message = event.type === 'stage' ? [stageMessage, event.message].filter(Boolean).join(' — ') : event.message.replace(/^\[[^\]]+\]\s*/, '');
  return <div className="activity-entry"><span className={'event-dot ' + (event.level === 'warning' || event.state === 'failed' ? 'event-warning' : '')} />
    <p>{message}{event.seconds !== undefined && <small> · {event.seconds}s</small>}</p><time>{clock(event.created_at)}</time>
  </div>;
}

export function Inspector({ selected, statuses, detail, events, onReport, onEvidence }) {
  const [stage, state] = [stages[selected], detail?.state || {}];
  const Icon = stage.icon;
  const status = statuses[selected]?.state || 'idle';
  const stageEvents = events.filter(event => event.stage === selected);
  const assignments = (state.sub_questions || []).filter(item => item.agent === selected || selected === 'supervisor');
  const findings = state[selected + '_findings'];
  const evidence = state[selected + '_evidence'] || [];
  const [draft, verification] = [state.draft, state.verification];
  return (
    <aside className="panel inspector" aria-labelledby="inspector-title">
      <div className="panel-header inspector-header"><span className="section-icon"><Activity size={18} /></span><div><h2 id="inspector-title">Agent inspector</h2><p>Tasks, findings, and activity</p></div></div>
      <div className="inspector-body">
        <div className="inspector-agent">
          <span className={'inspector-icon tone-' + stage.tone}><Icon size={22} /></span>
          <div><h3>{stage.label}</h3><span>{stage.model ? stage.model + ' · Local model' : stage.role}</span></div>
          <span className={'badge state-' + status}><StatusMark status={status} /> {statusLabels[status]}</span>
        </div>
        <p className="inspector-description">{stage.description}</p>
        {assignments.length > 0 && <div className="inspector-block"><h4>{selected === 'supervisor' ? 'Research assignments' : 'Assigned research'}</h4>
          {assignments.map((item, index) => <p key={index} className="assignment">{selected === 'supervisor' && <strong>{stages[item.agent]?.label || item.agent} · </strong>}{item.text}</p>)}</div>}
        {findings && <div className="inspector-block"><h4>Findings</h4><p className="output">{findings.findings || 'No findings were produced.'}</p>
          {findings.data_gaps && findings.data_gaps.trim().toLowerCase() !== 'none' && <p className="gap">{findings.data_gaps}</p>}
          {evidence.length > 0 && <details className="sources"><summary>{evidence.length} collected excerpts</summary>{evidence.map((item, index) => <div key={index}><strong>{item.source}</strong><p>{item.excerpt}</p></div>)}</details>}</div>}
        {selected === 'synthesizer' && draft && <div className="inspector-block"><h4>Draft rationale</h4><p>{draft.rationale}</p><button className="link-button" onClick={onReport}>Open report <ArrowRight size={14} /></button></div>}
        {selected === 'verify' && verification && <div className="inspector-block"><h4>Verification results</h4><p>{verification.supported_ids?.length || 0} supported · {verification.unverified_ids?.length || 0} unverified</p><button className="link-button" onClick={onEvidence}>Browse evidence <ArrowRight size={14} /></button></div>}
        {(selected === 'human_review' || selected === 'finalize') && state.final_report && <div className="inspector-block"><h4>{state.human_decision ? 'Review recorded' : 'Decision report'}</h4><button className="link-button" onClick={onReport}>Open report <ArrowRight size={14} /></button></div>}
        <div className="inspector-block agent-activity">
          <h4><ListChecks size={15} /> Activity <span>{stageEvents.length}</span></h4>
          {stageEvents.length === 0 ? <p className="muted">Activity will appear when this stage runs.</p> :
            <div className="activity-list">{[...stageEvents].reverse().map(event => <ActivityEntry key={event.id} event={event} />)}</div>}
        </div>
      </div>
    </aside>
  );
}
