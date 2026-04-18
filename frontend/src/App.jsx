import React, { useEffect, useMemo, useState } from "react";
import {
  askAnswer,
  getAdminStats,
  getAdminTopics,
  getHealth,
  getRecentArtifacts,
  getSourceCatalog,
  ingestTopic,
  inspectIndex,
  searchQuery,
} from "./api";
import "./styles.css";

const DATASET_TYPES = [
  { key: "markdown", label: "Markdown", icon: "MD", desc: "Readable .md files with source metadata." },
  { key: "structured_tables", label: "Tables", icon: "TB", desc: "CSV rows and columns for documents and chunks." },
  { key: "semi_structured", label: "JSON / Logs", icon: "JS", desc: "JSON payloads for documents, chunks, and manifests." },
  { key: "unstructured", label: "Unstructured", icon: "UN", desc: "Plain corpus exports for NLP training flows." },
  { key: "text", label: "Text", icon: "TX", desc: "Clean .txt assets separated by document." },
  { key: "image", label: "Image", icon: "IM", desc: "Open media metadata and image manifests." },
  { key: "audio", label: "Audio", icon: "AU", desc: "Open audio metadata manifests." },
  { key: "video", label: "Video", icon: "VI", desc: "Video metadata manifests where available." },
  { key: "time_series", label: "Time-Series", icon: "TS", desc: "Timeline-style CSV outputs." },
  { key: "graph", label: "Graph", icon: "GR", desc: "Nodes and edges connecting topics and sources." },
];

const GROUP_LABELS = {
  markdown: "Markdown",
  structured_tables: "Structured Tables",
  semi_structured: "Semi-Structured",
  unstructured: "Unstructured",
  text: "Text",
  image: "Image",
  audio: "Audio",
  video: "Video",
  time_series: "Time-Series",
  graph: "Graph",
  raw: "Raw",
  chunks: "Chunks",
  index: "Index",
  index_map: "Index Map",
  other: "Other",
};

const QUICK_TOPICS = ["Python programming", "Machine Learning", "Spanish language", "Climate change", "Data visualization"];

const NAV_ITEMS = [
  { key: "collect", label: "Collect", deck: "Dataset builder" },
  { key: "search", label: "Search", deck: "Retrieval lab" },
  { key: "chat", label: "Chat", deck: "RAG answer" },
  { key: "admin", label: "Admin", deck: "Ops board" },
  { key: "sources", label: "Sources", deck: "Real APIs" },
];

function groupLabel(name) {
  return GROUP_LABELS[name] || name.replaceAll("_", " ");
}

function formatBytes(value = 0) {
  if (!value) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let size = value;
  let unit = 0;
  while (size >= 1024 && unit < units.length - 1) {
    size /= 1024;
    unit += 1;
  }
  return `${size.toFixed(size >= 10 || unit === 0 ? 0 : 1)} ${units[unit]}`;
}

function statusClass(health) {
  if (!health) return "is-unknown";
  return health.ready ? "is-online" : "is-warn";
}

function Sidebar({ activeTab, setActiveTab, stats, health }) {
  return (
    <aside className="side-rail">
      <div className="brand-block">
        <div className="brand-mark">DC</div>
        <div>
          <h1>Collector Studio</h1>
          <p>Real data pipelines for AI training sets.</p>
        </div>
      </div>
      <nav className="nav-stack" aria-label="Dashboard sections">
        {NAV_ITEMS.map((item, index) => (
          <button className={`nav-card ${activeTab === item.key ? "active" : ""}`} key={item.key} onClick={() => setActiveTab(item.key)} type="button">
            <span className="nav-index">0{index + 1}</span>
            <span>
              <strong>{item.label}</strong>
              <small>{item.deck}</small>
            </span>
          </button>
        ))}
      </nav>
      <div className="connection-card">
        <span className={`status-dot ${statusClass(health)}`} />
        <div>
          <strong>{health?.ready ? "Backend connected" : "Checking backend"}</strong>
          <p>{stats?.total_topics ?? 0} topics, {stats?.chunk_count ?? 0} chunks</p>
        </div>
      </div>
    </aside>
  );
}

function TopBar({ activeTab, stats, health, onRefresh }) {
  const active = NAV_ITEMS.find((item) => item.key === activeTab) || NAV_ITEMS[0];
  return (
    <header className="top-bar">
      <div>
        <span className="eyebrow">{active.deck}</span>
        <h2>{active.label}</h2>
      </div>
      <div className="top-actions">
        <span className="metric-pill">{stats?.total_topics ?? 0} topics</span>
        <span className="metric-pill">{stats?.index_file_count ?? 0} indexes</span>
        <span className={`metric-pill ${statusClass(health)}`}>{health?.ready ? "API live" : "API pending"}</span>
        <button className="ghost-button" onClick={onRefresh} type="button">Refresh</button>
      </div>
    </header>
  );
}

function DatasetToggle({ item, selected, onToggle }) {
  return (
    <button className={`dataset-tile ${selected ? "selected" : ""}`} onClick={() => onToggle(item.key)} type="button">
      <span className="dataset-code">{item.icon}</span>
      <strong>{item.label}</strong>
      <small>{item.desc}</small>
    </button>
  );
}

function CollectView({ topic, setTopic, datasetTypes, toggleDatasetType, selectAllTypes, clearTypes, selectedSources, loading, handleCollect }) {
  return (
    <section className="collect-layout view-enter">
      <div className="launch-pad">
        <span className="eyebrow">Launch builder</span>
        <h3>Tell the pipeline what to gather.</h3>
        <label className="input-field">
          <span>Topic</span>
          <input value={topic} onChange={(event) => setTopic(event.target.value)} placeholder="Climate change" />
        </label>
        <div className="quick-palette">
          {QUICK_TOPICS.map((item) => <button key={item} onClick={() => setTopic(item)} type="button">{item}</button>)}
        </div>
        <div className="launch-summary">
          <div><strong>{datasetTypes.length}</strong><span>dataset types</span></div>
          <div><strong>{selectedSources.length}</strong><span>matching sources</span></div>
        </div>
        <button className="primary-button full" onClick={handleCollect} disabled={loading || datasetTypes.length === 0} type="button">Run real ingestion</button>
      </div>
      <div className="dataset-console">
        <div className="section-head compact">
          <div>
            <span className="eyebrow">Output matrix</span>
            <h3>Select one or many dataset targets</h3>
          </div>
          <div className="button-pair"><button onClick={selectAllTypes} type="button">Select all</button><button onClick={clearTypes} type="button">Clear</button></div>
        </div>
        <div className="dataset-grid-figma">
          {DATASET_TYPES.map((item) => <DatasetToggle key={item.key} item={item} selected={datasetTypes.includes(item.key)} onToggle={toggleDatasetType} />)}
        </div>
      </div>
      <div className="source-preview">
        <span className="eyebrow">Matched real sources</span>
        <div className="source-chip-cloud">
          {selectedSources.length ? selectedSources.slice(0, 10).map((source) => <span className="source-chip" key={source.key}>{source.name}</span>) : <p className="muted">Choose dataset types to preview available sources.</p>}
        </div>
      </div>
    </section>
  );
}

function SearchView({ topic, setTopic, query, setQuery, loading, handleSearch, searchResults }) {
  return (
    <section className="search-lab view-enter">
      <div className="search-command">
        <span className="eyebrow">Retrieval lab</span>
        <h3>Search the vector index.</h3>
        <label className="input-field"><span>Topic scope</span><input value={topic} onChange={(event) => setTopic(event.target.value)} /></label>
        <label className="input-field"><span>Semantic query</span><textarea value={query} onChange={(event) => setQuery(event.target.value)} /></label>
        <button className="primary-button" onClick={handleSearch} disabled={loading} type="button">Run semantic search</button>
      </div>
      <div className="result-stage">
        <div className="rank-ruler"><span>Most relevant</span><span>Top K</span></div>
        {searchResults.length ? searchResults.map((result, index) => (
          <article className="search-result" key={result.chunk_id}>
            <div className="rank-badge">#{index + 1}</div>
            <div>
              <div className="row"><h3>{result.title}</h3><span className="metric-pill">{Number(result.score).toFixed(3)}</span></div>
              <p>{result.snippet}</p>
              <code>{result.url}</code>
            </div>
          </article>
        )) : <div className="empty-card">Search results will appear as ranked evidence cards.</div>}
      </div>
    </section>
  );
}

function ChatView({ topic, setTopic, question, setQuestion, loading, handleAsk, answer }) {
  return (
    <section className="chat-workbench view-enter">
      <div className="prompt-panel">
        <span className="eyebrow">RAG workspace</span>
        <h3>Ask the collected corpus.</h3>
        <label className="input-field"><span>Topic scope</span><input value={topic} onChange={(event) => setTopic(event.target.value)} /></label>
        <label className="input-field"><span>Question</span><textarea value={question} onChange={(event) => setQuestion(event.target.value)} /></label>
        <button className="primary-button" onClick={handleAsk} disabled={loading} type="button">Generate cited answer</button>
      </div>
      <div className="answer-panel">
        {answer ? (
          <>
            <div className="answer-bubble">
              <span className="eyebrow">Answer</span>
              <p>{answer.answer}</p>
              <div className="row-wrap"><span className="metric-pill">confidence {Number(answer.confidence).toFixed(2)}</span><span className="metric-pill">{answer.source_count} citations</span></div>
            </div>
            <div className="citation-strip">
              {answer.citations.map((citation, index) => <article key={citation.chunk_id}><strong>{index + 1}. {citation.title}</strong><p>{citation.snippet}</p><code>{citation.url}</code></article>)}
            </div>
          </>
        ) : <div className="empty-card tall">Your answer and cited evidence will appear here.</div>}
      </div>
    </section>
  );
}

function AdminView({ adminTopics, selectedIndex, loading, handleInspect, refreshAdmin }) {
  return (
    <section className="ops-board view-enter">
      <div className="ops-head">
        <div><span className="eyebrow">Corpus operations</span><h3>Inspect generated datasets and indexes.</h3></div>
        <button className="ghost-button" onClick={refreshAdmin} disabled={loading} type="button">Refresh board</button>
      </div>
      <div className="topic-masonry">
        {adminTopics.length ? adminTopics.map((item) => (
          <article className="topic-operation" key={item.topic}>
            <div className="row"><h3>{item.topic}</h3><button onClick={() => handleInspect(item.topic)} type="button">Inspect</button></div>
            <div className="topic-stats"><span>{item.document_count} docs</span><span>{item.chunk_count} chunks</span><span>{item.markdown_file_count} md</span></div>
            <div className="artifact-groups">
              {Object.entries(item.artifact_groups || {}).slice(0, 8).map(([groupName, artifacts]) => <span key={`${item.topic}-${groupName}`}>{groupLabel(groupName)} <b>{artifacts.length}</b></span>)}
            </div>
          </article>
        )) : <div className="empty-card">No topics indexed yet.</div>}
      </div>
      <aside className="index-drawer">
        {selectedIndex ? <><span className="eyebrow">Index inspection</span><h3>{selectedIndex.topic}</h3><p>{selectedIndex.vector_count} vectors, dimension {selectedIndex.dimension || "unknown"}, {formatBytes(selectedIndex.size_bytes)}</p>{selectedIndex.sample_chunks.map((chunk) => <div className="sample-row" key={chunk.chunk_id}><strong>{chunk.title}</strong><code>{chunk.document_url}</code></div>)}</> : <div className="empty-card">Select a topic to inspect FAISS index details.</div>}
      </aside>
    </section>
  );
}

function SourcesView({ sourceCatalog }) {
  const sources = sourceCatalog.sources || [];
  const active = sources.filter((source) => source.collector);
  const token = sources.filter((source) => source.requires_key);
  const planned = sources.filter((source) => !source.collector && !source.requires_key);
  return (
    <section className="source-atlas view-enter">
      <div className="atlas-hero">
        <span className="eyebrow">Real source atlas</span>
        <h3>Public APIs mapped to dataset types.</h3>
        <div className="atlas-metrics"><span>{active.length} wired</span><span>{planned.length} planned</span><span>{token.length} need token</span></div>
      </div>
      <div className="source-grid">
        {sources.map((source) => (
          <article className={`source-card ${source.collector ? "wired" : source.requires_key ? "token" : "planned"}`} key={source.key}>
            <div className="row"><h3>{source.name}</h3><span>{source.collector ? "wired" : source.requires_key ? "token" : "planned"}</span></div>
            <p>{source.notes}</p>
            <div className="row-wrap">{source.data_types.map((type) => <b key={`${source.key}-${type}`}>{groupLabel(type)}</b>)}</div>
            <code>{source.url}</code>
          </article>
        ))}
      </div>
    </section>
  );
}

function ActivityRail({ status, error, loading, datasetTypes, recentArtifacts, health }) {
  return (
    <aside className="activity-rail">
      <div className="runtime-card">
        <div className="row"><span className={`status-dot ${statusClass(health)}`} /><strong>{health?.ready ? "Backend connected" : "Backend pending"}</strong></div>
        {loading ? <div className="progress-track"><span /></div> : null}
        <p className={error ? "error" : "success"}>{error || status}</p>
        <small>Selected: {datasetTypes.length ? datasetTypes.join(", ") : "none"}</small>
      </div>
      <div className="recent-card">
        <span className="eyebrow">Recent artifacts</span>
        {recentArtifacts.length ? recentArtifacts.slice(0, 7).map((artifact) => <article key={artifact.path}><strong>{artifact.artifact_type}</strong><span>{artifact.topic || "global"}</span><code>{artifact.related_name}</code><small>{formatBytes(artifact.size_bytes)}</small></article>) : <p className="muted">No artifacts yet.</p>}
      </div>
    </aside>
  );
}

export default function App() {
  const [topic, setTopic] = useState("Python programming");
  const [datasetTypes, setDatasetTypes] = useState(["markdown", "text", "semi_structured"]);
  const [query, setQuery] = useState("What are Python decorators?");
  const [question, setQuestion] = useState("Explain Python decorators with practical examples.");
  const [activeTab, setActiveTab] = useState("collect");
  const [status, setStatus] = useState("Ready to collect, search, answer, and inspect real pipelines.");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [searchResults, setSearchResults] = useState([]);
  const [answer, setAnswer] = useState(null);
  const [adminStats, setAdminStats] = useState(null);
  const [adminTopics, setAdminTopics] = useState([]);
  const [recentArtifacts, setRecentArtifacts] = useState([]);
  const [selectedIndex, setSelectedIndex] = useState(null);
  const [sourceCatalog, setSourceCatalog] = useState({ sources: [], grouped_by_type: {} });
  const [health, setHealth] = useState(null);

  const selectedSources = useMemo(() => {
    const sources = sourceCatalog.sources || [];
    return sources.filter((source) => source.data_types?.some((type) => datasetTypes.includes(type)));
  }, [datasetTypes, sourceCatalog]);

  useEffect(() => {
    refreshDashboard();
  }, []);

  function toggleDatasetType(key) {
    setDatasetTypes((current) => current.includes(key) ? current.filter((item) => item !== key) : [...current, key]);
  }

  function selectAllTypes() {
    setDatasetTypes(DATASET_TYPES.map((item) => item.key));
  }

  function clearTypes() {
    setDatasetTypes([]);
  }

  async function refreshDashboard() {
    setError("");
    const [healthResult, statsResult, topicsResult, artifactsResult, sourcesResult] = await Promise.allSettled([
      getHealth(),
      getAdminStats(12),
      getAdminTopics(),
      getRecentArtifacts(10),
      getSourceCatalog(),
    ]);
    if (healthResult.status === "fulfilled") setHealth(healthResult.value);
    if (statsResult.status === "fulfilled") setAdminStats(statsResult.value);
    if (topicsResult.status === "fulfilled") setAdminTopics(topicsResult.value.topics ?? []);
    if (artifactsResult.status === "fulfilled") setRecentArtifacts(artifactsResult.value ?? []);
    if (sourcesResult.status === "fulfilled") setSourceCatalog(sourcesResult.value);
    const failed = [healthResult, statsResult, topicsResult, artifactsResult, sourcesResult].find((item) => item.status === "rejected");
    if (failed) setError(failed.reason?.message || "Could not reach one backend endpoint.");
  }

  async function handleCollect() {
    setLoading(true);
    setError("");
    setStatus(`Collecting "${topic}" from real sources as ${datasetTypes.join(", ") || "default dataset types"}.`);
    try {
      const result = await ingestTopic(topic, datasetTypes);
      setStatus(`Collected ${result.collected_documents} documents, indexed ${result.chunks} chunks, generated ${Object.keys(result.generated_artifacts || {}).length} artifact groups.`);
      await refreshDashboard();
      setActiveTab("admin");
    } catch (err) {
      setError(err.message);
      setStatus("Collection failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSearch() {
    setLoading(true);
    setError("");
    setStatus(`Searching "${query}" in ${topic}.`);
    try {
      const result = await searchQuery(query, topic, 6);
      setSearchResults(result.results ?? []);
      setStatus(`Found ${result.results?.length ?? 0} relevant chunks.`);
    } catch (err) {
      setError(err.message);
      setSearchResults([]);
    } finally {
      setLoading(false);
    }
  }

  async function handleAsk() {
    setLoading(true);
    setError("");
    setStatus(`Generating cited answer for "${question}".`);
    try {
      const result = await askAnswer(question, topic, 5);
      setAnswer(result);
      setStatus(`Answer generated with ${result.source_count} cited sources.`);
    } catch (err) {
      setError(err.message);
      setAnswer(null);
    } finally {
      setLoading(false);
    }
  }

  async function handleInspect(topicSlug) {
    setLoading(true);
    setError("");
    try {
      const result = await inspectIndex(topicSlug);
      setSelectedIndex(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="studio-shell">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} stats={adminStats} health={health} />
      <section className="workspace">
        <TopBar activeTab={activeTab} stats={adminStats} health={health} onRefresh={refreshDashboard} />
        <div className="workspace-grid">
          <div className="view-slot">
            {activeTab === "collect" ? <CollectView topic={topic} setTopic={setTopic} datasetTypes={datasetTypes} toggleDatasetType={toggleDatasetType} selectAllTypes={selectAllTypes} clearTypes={clearTypes} selectedSources={selectedSources} loading={loading} handleCollect={handleCollect} /> : null}
            {activeTab === "search" ? <SearchView topic={topic} setTopic={setTopic} query={query} setQuery={setQuery} loading={loading} handleSearch={handleSearch} searchResults={searchResults} /> : null}
            {activeTab === "chat" ? <ChatView topic={topic} setTopic={setTopic} question={question} setQuestion={setQuestion} loading={loading} handleAsk={handleAsk} answer={answer} /> : null}
            {activeTab === "admin" ? <AdminView adminTopics={adminTopics} selectedIndex={selectedIndex} loading={loading} handleInspect={handleInspect} refreshAdmin={refreshDashboard} /> : null}
            {activeTab === "sources" ? <SourcesView sourceCatalog={sourceCatalog} /> : null}
          </div>
          <ActivityRail status={status} error={error} loading={loading} datasetTypes={datasetTypes} recentArtifacts={recentArtifacts} health={health} />
        </div>
      </section>
    </main>
  );
}
