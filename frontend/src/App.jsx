
import { useEffect, useState } from 'react';
import './App.css';

const API_URL = 'http://127.0.0.1:8000';
const PAGE_SIZE = 20;

const navigation = [
  { name: 'Overview', icon: '◫' },
  { name: 'AI Assistant', icon: '✧' },
  { name: 'Document Explorer', icon: '▤' },
  { name: 'Lifecycle Tracking', icon: '↻' },
  { name: 'Policy Impact', icon: '⌁' },
  { name: 'Alerts & Monitoring', icon: '♧' },
  { name: 'Evaluation & Deployment', icon: '◉' },
];

function PageIntro({ eyebrow, title, description, children }) {
  return (
    <div className="page-intro">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {children}
    </div>
  );
}

function Overview({ apiStatus, setActivePage }) {
  return (
    <section className="page-content">
      <PageIntro
        eyebrow="REGULATORY INTELLIGENCE WORKSPACE"
        title="RBI & SEBI Regulatory RAG"
        description="Monitor regulatory publications, explore source documents and ask evidence-grounded questions."
      >
        <span className={`status-pill ${apiStatus === 'Online' ? 'success' : 'pending'}`}>
          API {apiStatus}
        </span>
      </PageIntro>

      <div className="welcome-banner">
        <div>
          <p className="eyebrow">WELCOME</p>
          <h2>Your regulatory knowledge workspace</h2>
          <p>Search available regulatory content and inspect the evidence behind answers.</p>
          <button className="primary-button" onClick={() => setActivePage('AI Assistant')}>
            Open AI Assistant
          </button>
        </div>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon blue">▤</div>
          <p>DOCUMENT EXPLORER</p>
          <h3>Connected</h3>
          <small>Live database listing</small>
        </div>
        <div className="stat-card">
          <div className="stat-icon purple">↻</div>
          <p>LIFECYCLE TRACKING</p>
          <h3>Preview</h3>
          <small>Legal lifecycle verification pending</small>
        </div>
        <div className="stat-card">
          <div className="stat-icon green">⌁</div>
          <p>POLICY IMPACT</p>
          <h3>Preview</h3>
          <small>Human review required</small>
        </div>
        <div className="stat-card">
          <div className="stat-icon orange">♧</div>
          <p>ALERTS</p>
          <h3>Preview</h3>
          <small>Scheduler integration pending</small>
        </div>
      </div>

      <div className="data-panel">
        <div className="panel-heading">
          <div>
            <h3>Workspace modules</h3>
            <p>Open a module to inspect its current interface and integration status.</p>
          </div>
        </div>

        <div className="module-grid">
          {navigation.slice(1).map(item => (
            <button
              className="module-card"
              key={item.name}
              onClick={() => setActivePage(item.name)}
            >
              <span>{item.icon}</span>
              <strong>{item.name}</strong>
              <small>Open module →</small>
            </button>
          ))}
        </div>
      </div>

      <div className="info-note">
        <strong>Prototype notice</strong>
        <span>
          This is a research and educational prototype. It is not legal,
          financial or regulatory compliance advice. Lifecycle classifications
          and policy-impact findings require authoritative verification and human review.
        </span>
      </div>
    </section>
  );
}

function Assistant({ question, setQuestion, loading, ask, response, error }) {
  return (
    <section className="page-content">
      <PageIntro
        eyebrow="ASK REGULATORY AI"
        title="AI Assistant"
        description="Ask a question about the currently indexed RBI and SEBI material."
      />

      <div className="assistant-layout">
        <div className="data-panel chat-panel">
          <div className="panel-heading">
            <div>
              <h3>Regulatory Q&A</h3>
              <p>Evidence-grounded response from the local RAG pipeline</p>
            </div>
          </div>

          <label htmlFor="question">Your question</label>

          <textarea
            id="question"
            value={question}
            onChange={e => setQuestion(e.target.value)}
            placeholder="Ask a question about RBI or SEBI regulations..."
            rows={4}
          />

          <button
            className="primary-button"
            disabled={loading || !question.trim()}
            onClick={ask}
          >
            {loading ? 'Searching...' : 'Ask question'}
          </button>

          {error && <p className="error-message">{error}</p>}

          {response && (
            <div className="answer-panel">
              <h3>Answer</h3>
              <div className="answer-text">{response.answer}</div>

              {response.sources?.length > 0 && (
                <>
                  <h4>Retrieved sources</h4>
                  {response.sources.map((source, index) => (
                    <div
                      className="source-row"
                      key={`${source.chunk_id || source.document}-${index}`}
                    >
                      <strong>{source.source || 'Source'}</strong>
                      <span>
                        {source.document || 'Document'} · Page {source.page ?? '—'}
                      </span>
                      <small>
                        Similarity: {source.similarity_score ?? 'Not supplied'}
                      </small>
                    </div>
                  ))}
                </>
              )}

              {response.disclaimer && (
                <p className="disclaimer">{response.disclaimer}</p>
              )}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

function DocumentExplorer() {
  const [documents, setDocuments] = useState([]);
  const [totalDocuments, setTotalDocuments] = useState(0);
  const [search, setSearch] = useState('');
  const [regulator, setRegulator] = useState('all');
  const [processingStatus, setProcessingStatus] = useState('all');
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const controller = new AbortController();

    async function loadDocuments() {
      setLoading(true);
      setError('');

      try {
        const params = new URLSearchParams({
          limit: String(PAGE_SIZE),
          offset: String(offset),
        });

        if (regulator !== 'all') {
          params.set('regulator', regulator);
        }

        if (processingStatus !== 'all') {
          params.set('processing_status', processingStatus);
        }

        if (search.trim()) {
          params.set('search', search.trim());
        }

        const result = await fetch(
          `${API_URL}/api/documents?${params.toString()}`,
          { signal: controller.signal }
        );

        if (!result.ok) {
          const errorData = await result.json().catch(() => ({}));
          throw new Error(
            errorData.detail || `Request failed (${result.status})`
          );
        }

        const data = await result.json();

        if (!Array.isArray(data.items)) {
          throw new Error('Unexpected response format from document API.');
        }

        setDocuments(data.items);
        setTotalDocuments(Number(data.total) || 0);
      } catch (err) {
        if (err.name !== 'AbortError') {
          setError(err.message || 'Unable to load documents.');
          setDocuments([]);
          setTotalDocuments(0);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadDocuments();

    return () => controller.abort();
  }, [search, regulator, processingStatus, offset]);

  function formatDate(value) {
    if (!value) return 'Not available';

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleString();
  }

  function formatStatus(status) {
    if (!status) return 'Unknown';

    return status.replaceAll('_', ' ');
  }

  function resetFilters() {
    setSearch('');
    setRegulator('all');
    setProcessingStatus('all');
    setOffset(0);
  }

  const currentPage = Math.floor(offset / PAGE_SIZE) + 1;
  const totalPages = Math.max(1, Math.ceil(totalDocuments / PAGE_SIZE));

  return (
    <section className="page-content">
      <PageIntro
        eyebrow="DOCUMENT MANAGEMENT"
        title="Document Explorer"
        description="Explore indexed RBI and SEBI documents, filter records and inspect source metadata."
      >
        <span className="status-pill success">Live API integration</span>
      </PageIntro>

      <div className="data-panel">
        <div className="panel-heading">
          <div>
            <h3>Document search</h3>
            <p>Search and filter records from the regulatory database.</p>
          </div>
          <span className="status-pill success">
            {totalDocuments} documents
          </span>
        </div>

        <input
          className="module-input"
          type="text"
          value={search}
          onChange={e => {
            setSearch(e.target.value);
            setOffset(0);
          }}
          placeholder="Search document title, summary or item ID"
        />

        <div className="filter-row">
          <select
            value={regulator}
            onChange={e => {
              setRegulator(e.target.value);
              setOffset(0);
            }}
          >
            <option value="all">All regulators</option>
            <option value="RBI">RBI</option>
            <option value="SEBI">SEBI</option>
          </select>

          <select
            value={processingStatus}
            onChange={e => {
              setProcessingStatus(e.target.value);
              setOffset(0);
            }}
          >
            <option value="all">All processing statuses</option>
            <option value="discovered">Discovered</option>
            <option value="downloaded">Downloaded</option>
            <option value="embedded">Embedded</option>
            <option value="attachment_blocked">Attachment blocked</option>
          </select>

          <button className="primary-button" onClick={resetFilters}>
            Clear filters
          </button>
        </div>

        {loading && (
          <div className="empty-state">
            <strong>Loading regulatory documents...</strong>
            <p>Retrieving records from the backend.</p>
          </div>
        )}

        {!loading && error && (
          <div className="empty-state">
            <strong>Unable to load documents</strong>
            <p>{error}</p>
            <button
              className="primary-button"
              onClick={() => setOffset(current => current)}
            >
              Retry
            </button>
          </div>
        )}

        {!loading && !error && documents.length === 0 && (
          <div className="empty-state">
            <strong>No documents found</strong>
            <p>Try changing your search term or filters.</p>
          </div>
        )}

        {!loading && !error && documents.length > 0 && (
          <>
            <div style={{ marginTop: '22px' }}>
              {documents.map(document => (
                <div
                  className="check-row"
                  key={document.id}
                  style={{
                    alignItems: 'flex-start',
                    padding: '18px 0',
                    gap: '16px',
                  }}
                >
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div
                      style={{
                        display: 'flex',
                        gap: '8px',
                        alignItems: 'center',
                        flexWrap: 'wrap',
                        marginBottom: '8px',
                      }}
                    >
                      <span className="status-pill success">
                        {document.source || 'Unknown regulator'}
                      </span>
                      <span className="status-pill pending">
                        {formatStatus(document.processing_status)}
                      </span>
                    </div>

                    <strong>{document.title || 'Untitled document'}</strong>

                    <p style={{ margin: '8px 0', overflowWrap: 'anywhere' }}>
                      {document.summary_preview || 'No summary available.'}
                    </p>

                    <small>
                      Published: {formatDate(document.published_at)}
                    </small>

                    <br />

                    <small>
                      Discovered: {formatDate(document.discovered_at)}
                    </small>

                    <br />

                    <small>
                      Type: {document.document_type || 'Not classified'}
                    </small>

                    {document.link && (
                      <p style={{ marginTop: '8px' }}>
                        <a
                          href={document.link}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          Open original source ↗
                        </a>
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div
              className="filter-row"
              style={{
                justifyContent: 'space-between',
                alignItems: 'center',
                marginTop: '20px',
              }}
            >
              <button
                className="primary-button"
                disabled={offset === 0 || loading}
                onClick={() => setOffset(value => Math.max(0, value - PAGE_SIZE))}
              >
                Previous
              </button>

              <span>
                Page {currentPage} of {totalPages}
              </span>

              <button
                className="primary-button"
                disabled={offset + PAGE_SIZE >= totalDocuments || loading}
                onClick={() => setOffset(value => value + PAGE_SIZE)}
              >
                Next
              </button>
            </div>
          </>
        )}
      </div>
    </section>
  );
}

function LifecycleTracking() {
  const [items, setItems] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [regulator, setRegulator] = useState('all');
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState(null);
  const [status, setStatus] = useState('active');
  const [evidenceUrl, setEvidenceUrl] = useState('');
  const [reviewer, setReviewer] = useState('');
  const [reviewNotes, setReviewNotes] = useState('');
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  async function loadLifecycle() {
    setLoading(true);
    setError('');

    try {
      const [listResponse, summaryResponse] = await Promise.all([
        fetch(`${API_URL}/api/lifecycle`),
        fetch(`${API_URL}/api/lifecycle/summary`),
      ]);

      if (!listResponse.ok || !summaryResponse.ok) {
        throw new Error('Lifecycle API request failed.');
      }

      const listData = await listResponse.json();
      const summaryData = await summaryResponse.json();

      setItems(listData.items || []);
      setSummary(summaryData);
    } catch (err) {
      setError(err.message || 'Unable to load lifecycle information.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadLifecycle();
  }, []);

  const filteredItems = items.filter(item => {
    const matchesRegulator =
      regulator === 'all' || item.source === regulator;

    const query = search.toLowerCase();
    const matchesSearch =
      (item.title || '').toLowerCase().includes(query) ||
      (item.item_id || '').toLowerCase().includes(query);

    return matchesRegulator && matchesSearch;
  });

  function openReview(item) {
    setSelected(item);
    setStatus(item.lifecycle_status || 'active');
    setEvidenceUrl(item.evidence_url || '');
    setReviewer(item.reviewer || '');
    setReviewNotes(item.review_notes || '');
    setMessage('');
  }

  async function saveReview(event) {
    event.preventDefault();

    if (!selected || !evidenceUrl.trim() || !reviewer.trim()) {
      setMessage('Evidence URL and reviewer name are required.');
      return;
    }

    setSaving(true);
    setMessage('');

    try {
      const method = selected.lifecycle_status ? 'PUT' : 'POST';

      const response = await fetch(
        method === 'PUT'
          ? `${API_URL}/api/lifecycle/${selected.document_id}`
          : `${API_URL}/api/lifecycle`,
        {
          method,
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            document_id: selected.document_id,
            lifecycle_status: status,
            evidence_url: evidenceUrl.trim(),
            reviewer: reviewer.trim(),
            review_notes: reviewNotes.trim(),
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to save review.');
      }

      setSelected(null);
      setMessage('Lifecycle review saved successfully.');
      await loadLifecycle();
    } catch (err) {
      setMessage(err.message || 'Unable to save review.');
    } finally {
      setSaving(false);
    }
  }

  const counts = summary?.counts || {};

  return (
    <section className="page-content">
      <PageIntro
        eyebrow="REGULATORY STATUS"
        title="Lifecycle Tracking"
        description="Review RBI and SEBI regulatory lifecycle information using official evidence and human verification."
      >
        <span className="status-pill success">Live API integration</span>
      </PageIntro>

      <div className="stats-grid">
        {['active', 'amended', 'repealed', 'superseded'].map(key => (
          <div className="stat-card" key={key}>
            <p>{key.toUpperCase()}</p>
            <h3>{counts[key] ?? '—'}</h3>
            <small>Human-verified records</small>
          </div>
        ))}
        <div className="stat-card">
          <p>UNVERIFIED</p>
          <h3>{summary?.unverified ?? '—'}</h3>
          <small>Awaiting official review</small>
        </div>
      </div>

      <div className="data-panel">
        <div className="panel-heading">
          <div>
            <h3>Regulatory documents</h3>
            <p>
              {summary
                ? `${summary.total_documents} total documents · ${summary.verified} verified`
                : 'Loading document information'}
            </p>
          </div>
          <button className="primary-button" onClick={loadLifecycle}>
            Refresh
          </button>
        </div>

        <div className="filter-row">
          <input
            className="module-input"
            placeholder="Search document title or ID"
            value={search}
            onChange={event => setSearch(event.target.value)}
          />
          <select
            value={regulator}
            onChange={event => setRegulator(event.target.value)}
          >
            <option value="all">All regulators</option>
            <option value="RBI">RBI</option>
            <option value="SEBI">SEBI</option>
          </select>
        </div>

        {loading && <p>Loading lifecycle records...</p>}
        {error && <p className="error-message">{error}</p>}
        {message && <p>{message}</p>}

        {!loading && !error && filteredItems.length === 0 && (
          <p>No matching documents found.</p>
        )}

        {!loading && filteredItems.map(item => (
          <div className="document-row" key={item.document_id}>
            <div>
              <span className="status-pill">
                {item.source}
              </span>
              <h4>{item.title}</h4>
              <p>Document ID: {item.document_id}</p>
              <p>
                Lifecycle status:{' '}
                <strong>
                  {item.lifecycle_status
                    ? item.lifecycle_status.toUpperCase()
                    : 'UNVERIFIED'}
                </strong>
              </p>
              {item.verified_at && (
                <small>Reviewed: {item.verified_at}</small>
              )}
              <p>
                <a href={item.link} target="_blank" rel="noreferrer">
                  Open official document
                </a>
              </p>
            </div>
            <button
              className="primary-button"
              onClick={() => openReview(item)}
            >
              {item.lifecycle_status ? 'Edit review' : 'Review'}
            </button>
          </div>
        ))}
      </div>

      {selected && (
        <div className="data-panel">
          <h3>Human lifecycle review</h3>
          <p>
            Verify the document against an official RBI or SEBI source
            before saving a classification.
          </p>

          <form onSubmit={saveReview}>
            <label>Lifecycle status</label>
            <select
              value={status}
              onChange={event => setStatus(event.target.value)}
            >
              <option value="active">Active</option>
              <option value="amended">Amended</option>
              <option value="repealed">Repealed</option>
              <option value="superseded">Superseded</option>
            </select>

            <label>Official evidence URL</label>
            <input
              className="module-input"
              type="url"
              required
              value={evidenceUrl}
              onChange={event => setEvidenceUrl(event.target.value)}
              placeholder="https://..."
            />

            <label>Reviewer name</label>
            <input
              className="module-input"
              required
              value={reviewer}
              onChange={event => setReviewer(event.target.value)}
            />

            <label>Review notes</label>
            <textarea
              className="module-input"
              value={reviewNotes}
              onChange={event => setReviewNotes(event.target.value)}
              placeholder="Record the official evidence and reasoning"
            />

            <button
              className="primary-button"
              type="submit"
              disabled={saving}
            >
              {saving ? 'Saving...' : 'Save verified review'}
            </button>
            <button
              type="button"
              className="secondary-button"
              onClick={() => setSelected(null)}
            >
              Cancel
            </button>
          </form>
        </div>
      )}

      <p>
        Legal lifecycle classifications require official source verification
        and human review. Ingestion status does not establish legal status.
      </p>
    </section>
  );
}

function PolicyImpact() {
  const API_URL = 'http://127.0.0.1:8000';

  const [policies, setPolicies] = useState([]);
  const [selectedPolicyId, setSelectedPolicyId] = useState('');
  const [matches, setMatches] = useState([]);
  const [loading, setLoading] = useState(false);
  const [matching, setMatching] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [version, setVersion] = useState('1.0');
  const [owner, setOwner] = useState('');
  const [department, setDepartment] = useState('');

  const [selectedReview, setSelectedReview] = useState(null);
  const [assessment, setAssessment] = useState('needs_more_information');
  const [reviewer, setReviewer] = useState('');
  const [reviewNotes, setReviewNotes] = useState('');

  async function readResponse(response) {
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || 'Request failed.');
    }

    return data;
  }

  async function loadPolicies() {
    setLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_URL}/api/policy-impact/policies`);
      const data = await readResponse(response);

      setPolicies(data.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadReviews(policyId) {
    if (!policyId) return;

    try {
      const response = await fetch(
        `${API_URL}/api/policy-impact/policies/${policyId}/reviews`
      );

      const data = await readResponse(response);
      setMatches(data.items || []);
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadPolicies();
  }, []);

  async function registerPolicy() {
    setError('');
    setMessage('');

    if (!title.trim() || content.trim().length < 20) {
      setError('Enter a policy title and at least 20 characters of policy content.');
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/api/policy-impact/policies`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title,
          content,
          version,
          owner,
          department
        })
      });

      const data = await readResponse(response);

      setMessage(`Policy registered successfully. Policy ID: ${data.policy_id}`);
      setSelectedPolicyId(String(data.policy_id));
      setTitle('');
      setContent('');
      setVersion('1.0');
      setOwner('');
      setDepartment('');
      setMatches([]);
      setSelectedReview(null);

      await loadPolicies();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function runMatching() {
    if (!selectedPolicyId) {
      setError('Please register or select an internal policy first.');
      return;
    }

    setMatching(true);
    setError('');
    setMessage('');
    setSelectedReview(null);

    try {
      const response = await fetch(
        `${API_URL}/api/policy-impact/policies/${selectedPolicyId}/match`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            top_k: 5,
            source: 'all'
          })
        }
      );

      const data = await readResponse(response);

      await loadReviews(selectedPolicyId);

      setMessage(
        `Matching completed. ${data.match_count} regulatory passages found.`
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setMatching(false);
    }
  }

  async function saveReview() {
    if (!selectedReview || !reviewer.trim()) {
      setError('Select a matched passage and enter the reviewer name.');
      return;
    }

    setSaving(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch(
        `${API_URL}/api/policy-impact/reviews/${selectedReview.id}`,
        {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            assessment,
            reviewer,
            review_notes: reviewNotes
          })
        }
      );

      await readResponse(response);

      setMessage('Human review decision saved successfully.');
      setSelectedReview(null);
      await loadReviews(selectedPolicyId);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  function selectPolicy(value) {
    setSelectedPolicyId(value);
    setMatches([]);
    setSelectedReview(null);
    setError('');
    setMessage('');

    if (value) {
      loadReviews(value);
    }
  }

  return (
    <section className="page-content">
      <PageIntro
        eyebrow="INTERNAL POLICY REVIEW"
        title="Policy Impact"
        description="Compare internal policies with RBI and SEBI regulatory passages and record human-reviewed impact assessments."
      >
        <span className="status-pill">Live API integration</span>
      </PageIntro>

      {error && (
        <div className="info-note">
          <strong>Request error</strong>
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="info-note">
          <strong>Success</strong>
          <span>{message}</span>
        </div>
      )}

      <div className="data-panel">
        <div className="panel-heading">
          <div>
            <h3>Register internal policy</h3>
            <p>Add policy content for regulatory comparison.</p>
          </div>
        </div>

        <label>Policy title</label>
        <input
          className="module-input"
          value={title}
          onChange={e => setTitle(e.target.value)}
          placeholder="Enter internal policy name"
        />

        <label>Policy content</label>
        <textarea
          className="module-input"
          rows={6}
          value={content}
          onChange={e => setContent(e.target.value)}
          placeholder="Paste the internal policy content here..."
        />

        <label>Version</label>
        <input
          className="module-input"
          value={version}
          onChange={e => setVersion(e.target.value)}
        />

        <label>Policy owner</label>
        <input
          className="module-input"
          value={owner}
          onChange={e => setOwner(e.target.value)}
          placeholder="Risk Management"
        />

        <label>Department</label>
        <input
          className="module-input"
          value={department}
          onChange={e => setDepartment(e.target.value)}
          placeholder="Treasury"
        />

        <button
          className="primary-button"
          onClick={registerPolicy}
          disabled={loading}
        >
          {loading ? 'Processing...' : 'Register Internal Policy'}
        </button>
      </div>

      <div className="data-panel">
        <div className="panel-heading">
          <div>
            <h3>Regulatory comparison</h3>
            <p>Select a registered policy to find relevant regulatory passages.</p>
          </div>
        </div>

        <label>Select internal policy</label>
        <select
          className="module-input"
          value={selectedPolicyId}
          onChange={e => selectPolicy(e.target.value)}
        >
          <option value="">Choose a policy</option>
          {policies.map(policy => (
            <option key={policy.id} value={policy.id}>
              {policy.title} — ID {policy.id}
            </option>
          ))}
        </select>

        <button
          className="primary-button"
          onClick={runMatching}
          disabled={!selectedPolicyId || matching}
        >
          {matching ? 'Searching regulatory passages...' : 'Find Regulatory Matches'}
        </button>

        <p>
          <strong>Registered policies:</strong> {policies.length}
        </p>
        <p>
          <strong>Matched passages:</strong> {matches.length}
        </p>
      </div>

      {matches.length > 0 && (
        <div className="data-panel">
          <div className="panel-heading">
            <div>
              <h3>Potential regulatory matches</h3>
              <p>Ranked by semantic similarity. Human verification is required.</p>
            </div>
          </div>

          {matches.map(item => (
            <div className="document-row" key={item.id}>
              <div>
                <strong>{item.source} — {item.document_name}</strong>
                <p>Page: {item.page_number ?? 'Not available'}</p>
                <p>
                  Similarity score: {(item.similarity_score * 100).toFixed(2)}%
                </p>
                <p>
                  Assessment: {item.assessment.replaceAll('_', ' ').toUpperCase()}
                </p>
                <p>{item.matched_text}</p>

                <button
                  className="secondary-button"
                  onClick={() => {
                    setSelectedReview(item);
                    setAssessment(item.assessment);
                    setReviewer(item.reviewer || '');
                    setReviewNotes(item.review_notes || '');
                    setError('');
                  }}
                >
                  Review this match
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedReview && (
        <div className="data-panel">
          <div className="panel-heading">
            <div>
              <h3>Human impact review</h3>
              <p>Record the reviewer's assessment for this regulatory passage.</p>
            </div>
          </div>

          <label>Assessment</label>
          <select
            className="module-input"
            value={assessment}
            onChange={e => setAssessment(e.target.value)}
          >
            <option value="potential_impact">Potential impact</option>
            <option value="no_potential_impact">No potential impact</option>
            <option value="needs_more_information">Needs more information</option>
          </select>

          <label>Reviewer name</label>
          <input
            className="module-input"
            value={reviewer}
            onChange={e => setReviewer(e.target.value)}
            placeholder="Enter reviewer name"
          />

          <label>Review notes</label>
          <textarea
            className="module-input"
            rows={4}
            value={reviewNotes}
            onChange={e => setReviewNotes(e.target.value)}
            placeholder="Explain the review decision and supporting reasoning..."
          />

          <button
            className="primary-button"
            onClick={saveReview}
            disabled={saving}
          >
            {saving ? 'Saving...' : 'Save Review Decision'}
          </button>

          <button
            className="secondary-button"
            onClick={() => setSelectedReview(null)}
          >
            Cancel
          </button>
        </div>
      )}

      <div className="info-note">
        <strong>Human review required</strong>
        <span>
          Semantic similarity identifies research leads only. It does not prove
          applicability, regulatory impact or compliance. Review the original
          regulatory source and internal policy before making decisions.
        </span>
      </div>
    </section>
  );
}

function AlertsMonitoring() {
  const [feeds, setFeeds] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  const API_URL = 'http://127.0.0.1:8000';

  async function loadMonitoring() {
    const [statusResponse, summaryResponse] = await Promise.all([
      fetch(`${API_URL}/api/monitoring/status`),
      fetch(`${API_URL}/api/monitoring/summary`)
    ]);

    if (!statusResponse.ok || !summaryResponse.ok) {
      throw new Error('Unable to retrieve monitoring data from backend.');
    }

    const statusData = await statusResponse.json();
    const summaryData = await summaryResponse.json();

    setFeeds(statusData.feeds || []);
    setSummary(summaryData);
  }

  useEffect(() => {
    let cancelled = false;

    async function initialLoad() {
      try {
        await loadMonitoring();
      } catch (err) {
        if (!cancelled) {
          setError(err.message);
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    initialLoad();

    return () => {
      cancelled = true;
    };
  }, []);

  async function checkFeeds() {
    setChecking(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch(
        `${API_URL}/api/monitoring/check`,
        { method: 'POST' }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'RSS check failed.');
      }

      await loadMonitoring();

      const successful = Object.values(data.results || {})
        .filter(item => item.status === 'success').length;

      setMessage(
        `Feed check completed. ${successful} feed(s) checked successfully.`
      );
    } catch (err) {
      setError(err.message || 'Unable to check regulatory feeds.');
    } finally {
      setChecking(false);
    }
  }

  function formatDate(value) {
    if (!value) return 'Not checked yet';

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleString();
  }

  function statusLabel(status) {
    if (status === 'success') return 'Successful';
    if (status === 'error') return 'Failed';
    return 'Pending';
  }

  return (
    <section className="page-content">
      <PageIntro
        eyebrow="MONITORING"
        title="Alerts & Monitoring"
        description="Monitor RBI and SEBI RSS feed checks, document discovery and ingestion status."
      >
        <span className="status-pill">
          Backend connected
        </span>
      </PageIntro>

      {error && (
        <div className="info-note">
          <strong>Monitoring error</strong>
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="info-note">
          <strong>Check completed</strong>
          <span>{message}</span>
        </div>
      )}

      <div className="data-panel">
        <div className="panel-heading">
          <div>
            <h3>Feed monitoring overview</h3>
            <p>Live information retrieved from the regulatory database</p>
          </div>

          <button
            className="primary-button"
            onClick={checkFeeds}
            disabled={checking || loading}
          >
            {checking ? 'Checking feeds...' : 'Check feeds now'}
          </button>
        </div>

        {loading ? (
          <div className="empty-state">
            Loading monitoring information...
          </div>
        ) : (
          <>
            <div className="stats-grid">
              <div className="stat-card">
                <p>TOTAL FEEDS</p>
                <h3>{summary?.total_feeds ?? 0}</h3>
                <small>Configured regulator feeds</small>
              </div>

              <div className="stat-card">
                <p>SUCCESSFUL FEEDS</p>
                <h3>{summary?.successful_feeds ?? 0}</h3>
                <small>Latest check successful</small>
              </div>

              <div className="stat-card">
                <p>NEW DOCUMENTS</p>
                <h3>{summary?.total_discovered ?? 0}</h3>
                <small>Discovered in latest checks</small>
              </div>

              <div className="stat-card">
                <p>FAILED FEEDS</p>
                <h3>{summary?.failed_feeds ?? 0}</h3>
                <small>Latest check failed</small>
              </div>
            </div>

            <div className="panel-heading">
              <div>
                <h3>Regulatory feed status</h3>
                <p>Latest recorded results for each regulator</p>
              </div>
            </div>

            {feeds.map(feed => (
              <div className="document-row" key={feed.source}>
                <div>
                  <strong>{feed.source} RSS Feed</strong>
                  <small>
                    Last checked: {formatDate(feed.last_checked_at)}
                  </small>
                  <small>
                    Last successful check: {formatDate(feed.last_success_at)}
                  </small>
                  <small>
                    New: {feed.discovered_count} | Duplicates: {feed.duplicate_count} | Filtered: {feed.filtered_count}
                  </small>
                  {feed.error_message && (
                    <small>Error: {feed.error_message}</small>
                  )}
                  <small>
                    <a
                      href={feed.feed_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      View RSS feed
                    </a>
                  </small>
                </div>

                <span
                  className={`status-pill ${
                    feed.status === 'success'
                      ? 'success'
                      : feed.status === 'error'
                        ? 'pending'
                        : 'pending'
                  }`}
                >
                  {statusLabel(feed.status)}
                </span>
              </div>
            ))}
          </>
        )}
      </div>

      <div className="data-panel">
        <div className="panel-heading">
          <div>
            <h3>Scheduled monitoring and notifications</h3>
            <p>Operational capabilities that require separate verification</p>
          </div>
        </div>

        <div className="check-row">
          <div>
            <strong>Manual RSS feed checking</strong>
            <small>Connected to the FastAPI monitoring endpoint</small>
          </div>
          <span className="status-pill">Available</span>
        </div>

        <div className="check-row">
          <div>
            <strong>Automatic scheduled polling</strong>
            <small>Scheduler process and recurring execution not yet verified</small>
          </div>
          <span className="status-pill pending">Not verified</span>
        </div>

        <div className="check-row">
          <div>
            <strong>Email and notification delivery</strong>
            <small>No notification provider or delivery workflow connected</small>
          </div>
          <span className="status-pill pending">Not connected</span>
        </div>

        <div className="info-note">
          <strong>Research prototype disclaimer</strong>
          <span>
            RSS discovery and document ingestion do not establish legal
            applicability, regulatory compliance or official lifecycle status.
            Human verification is required.
          </span>
        </div>
      </div>
    </section>
  );
}

function EvaluationDeployment() {
  const API_URL = 'http://127.0.0.1:8000';

  const [report, setReport] = useState(null);
  const [readiness, setReadiness] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');

  async function loadData() {
    const [reportResponse, readinessResponse] = await Promise.all([
      fetch(`${API_URL}/api/evaluation/report`),
      fetch(`${API_URL}/api/deployment/readiness`)
    ]);

    if (!reportResponse.ok) {
      throw new Error('Unable to load the evaluation report.');
    }

    if (!readinessResponse.ok) {
      throw new Error('Unable to load deployment readiness.');
    }

    const reportData = await reportResponse.json();
    const readinessData = await readinessResponse.json();

    setReport(reportData.report);
    setReadiness(readinessData);
  }

  useEffect(() => {
    let cancelled = false;

    async function initialLoad() {
      try {
        await loadData();
      } catch (err) {
        if (!cancelled) setError(err.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    initialLoad();

    return () => {
      cancelled = true;
    };
  }, []);

  async function runEvaluation() {
    setRunning(true);
    setError('');
    setMessage('');

    try {
      const response = await fetch(
        `${API_URL}/api/evaluation/run`,
        { method: 'POST' }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Evaluation failed.');
      }

      setReport(data.report);
      await loadData();

      setMessage('Retrieval evaluation completed successfully.');
    } catch (err) {
      setError(err.message || 'Unable to run evaluation.');
    } finally {
      setRunning(false);
    }
  }

  function percentage(value) {
    if (value === null || value === undefined) return '—';
    return `${(value * 100).toFixed(2)}%`;
  }

  function formatDate(value) {
    if (!value) return 'Not available';

    const date = new Date(value);

    return Number.isNaN(date.getTime())
      ? value
      : date.toLocaleString();
  }

  return (
    <section className="page-content">
      <PageIntro
        eyebrow="QUALITY & OPERATIONS"
        title="Evaluation & Deployment"
        description="Review retrieval evaluation metrics, individual test cases and basic technical readiness checks."
      >
        <span className="status-pill">
          Backend connected
        </span>
      </PageIntro>

      {error && (
        <div className="info-note">
          <strong>Evaluation error</strong>
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="info-note">
          <strong>Evaluation completed</strong>
          <span>{message}</span>
        </div>
      )}

      {loading ? (
        <div className="data-panel">
          <div className="empty-state">
            Loading evaluation and deployment information...
          </div>
        </div>
      ) : (
        <>
          <div className="data-panel">
            <div className="panel-heading">
              <div>
                <h3>Retrieval evaluation</h3>
                <p>Actual results from the saved evaluation report</p>
              </div>

              <button
                className="primary-button"
                onClick={runEvaluation}
                disabled={running}
              >
                {running ? 'Running evaluation...' : 'Run evaluation'}
              </button>
            </div>

            {report ? (
              <>
                <div className="stats-grid">
                  <div className="stat-card">
                    <p>MEAN PRECISION@K</p>
                    <h3>{percentage(report.mean_precision_at_k)}</h3>
                    <small>Retrieval relevance</small>
                  </div>

                  <div className="stat-card">
                    <p>MEAN RECALL@K</p>
                    <h3>{percentage(report.mean_recall_at_k)}</h3>
                    <small>Relevant document coverage</small>
                  </div>

                  <div className="stat-card">
                    <p>MEAN RECIPROCAL RANK</p>
                    <h3>{percentage(report.mean_reciprocal_rank)}</h3>
                    <small>First relevant result ranking</small>
                  </div>

                  <div className="stat-card">
                    <p>TEST CASES</p>
                    <h3>{report.test_cases ?? 0}</h3>
                    <small>Evaluation questions</small>
                  </div>
                </div>

                <div className="check-row">
                  <div>
                    <strong>Evaluation dataset</strong>
                    <small>{report.dataset_chunks} indexed chunks at evaluation time</small>
                  </div>
                  <span className="status-pill">
                    Top K: {report.top_k}
                  </span>
                </div>

                <div className="check-row">
                  <div>
                    <strong>Last evaluation</strong>
                    <small>{formatDate(report.evaluated_at)}</small>
                  </div>
                </div>

                <div className="panel-heading">
                  <div>
                    <h3>Individual test results</h3>
                    <p>Document-level retrieval performance by question</p>
                  </div>
                </div>

                {(report.results || []).map((item, index) => (
                  <div className="document-row" key={`${item.regulator}-${index}`}>
                    <div>
                      <strong>{item.regulator} — Test {index + 1}</strong>
                      <small>{item.question}</small>
                      <small>
                        Expected: {(item.expected_documents || []).join(', ')}
                      </small>
                      <small>
                        Retrieved: {(item.retrieved_documents || []).join(', ') || 'None'}
                      </small>
                      <small>
                        Precision: {percentage(item.precision_at_k)}
                        {' | '}
                        Recall: {percentage(item.recall_at_k)}
                        {' | '}
                        MRR: {percentage(item.reciprocal_rank)}
                      </small>
                    </div>

                    <span className="status-pill">
                      {item.retrieved_documents?.some(
                        document => item.expected_documents?.includes(document)
                      ) ? 'Relevant found' : 'No relevant match'}
                    </span>
                  </div>
                ))}
              </>
            ) : (
              <div className="empty-state">
                No saved evaluation report is available.
              </div>
            )}
          </div>

          <div className="data-panel">
            <div className="panel-heading">
              <div>
                <h3>Deployment readiness checks</h3>
                <p>Basic technical checks from the backend</p>
              </div>
            </div>

            {readiness && (
              <>
                <div className="stats-grid">
                  <div className="stat-card">
                    <p>AVAILABLE CHECKS</p>
                    <h3>{readiness.available_checks}</h3>
                    <small>Checks currently available</small>
                  </div>

                  <div className="stat-card">
                    <p>MISSING CHECKS</p>
                    <h3>{readiness.missing_checks}</h3>
                    <small>Checks requiring attention</small>
                  </div>
                </div>

                {(readiness.checks || []).map(check => (
                  <div className="check-row" key={check.name}>
                    <div>
                      <strong>{check.name}</strong>
                      <small>{check.details}</small>
                    </div>

                    <span className="status-pill">
                      {check.status}
                    </span>
                  </div>
                ))}

                <div className="info-note">
                  <strong>Production readiness: Not established</strong>
                  <span>{readiness.disclaimer}</span>
                </div>
              </>
            )}
          </div>
        </>
      )}
    </section>
  );
}





function ModulePage({ page }) {
  const configs = {
    'Lifecycle Tracking': [
      'REGULATORY STATUS',
      'Lifecycle Tracking',
      'Review regulatory lifecycle information such as active, amended, repealed and superseded.',
    ],
    'Policy Impact': [
      'INTERNAL POLICY REVIEW',
      'Policy Impact',
      'Prepare an impact-review workflow for assessing which internal policies may need human review.',
    ],
    'Alerts & Monitoring': [
      'MONITORING',
      'Alerts & Monitoring',
      'Review regulator feed monitoring and alert configuration status.',
    ],
    'Evaluation & Deployment': [
      'QUALITY & OPERATIONS',
      'Evaluation & Deployment',
      'Track retrieval quality, answer grounding, regression tests and deployment readiness.',
    ],
  };

  const [eyebrow, title, description] = configs[page];

  return (
    <section className="page-content">
      <PageIntro
        eyebrow={eyebrow}
        title={title}
        description={description}
      >
        <span className="status-pill pending">Backend integration pending</span>
      </PageIntro>

      {page === 'Lifecycle Tracking' && (
        <>
          <div className="stats-grid">
            {['Active', 'Amended', 'Repealed', 'Superseded'].map((status, index) => (
              <div className="stat-card" key={status}>
                <div className="stat-icon blue">
                  {['●', '↻', '×', '⇢'][index]}
                </div>
                <p>{status.toUpperCase()}</p>
                <h3>Not verified</h3>
                <small>No validated lifecycle count available</small>
              </div>
            ))}
          </div>

          <div className="empty-state">
            <strong>No verified lifecycle records available</strong>
            <p>
              Ingestion status (downloaded, embedded or blocked) is not the same
              as legal lifecycle status. Official source verification and
              amendment relationships are still required.
            </p>
          </div>
        </>
      )}

      {page === 'Policy Impact' && (
        <div className="data-panel">
          <div className="panel-heading">
            <div>
              <h3>Policy impact review workspace</h3>
              <p>Draft-only interface; no policy changes are made.</p>
            </div>
          </div>

          <label>Internal policy name</label>
          <input
            className="module-input"
            placeholder="Enter an internal policy name"
          />

          <label>Regulatory document or change</label>
          <textarea
            className="module-input"
            rows={3}
            placeholder="Describe the regulatory change to review"
          />

          <div className="info-note">
            <strong>Human review required</strong>
            <span>
              Any suggested impact is preliminary. A qualified reviewer must
              verify the source, applicability and internal policy before action.
            </span>
          </div>
        </div>
      )}

      {page === 'Alerts & Monitoring' && (
        <div className="data-panel">
          <div className="panel-heading">
            <div>
              <h3>Feed monitoring configuration</h3>
              <p>Configuration preview only</p>
            </div>
          </div>

          {['RBI RSS feed', 'SEBI RSS feed'].map(name => (
            <div className="check-row" key={name}>
              <div>
                <strong>{name}</strong>
                <small>Feed polling and end-to-end alert delivery not verified</small>
              </div>
              <span className="status-pill pending">Pending</span>
            </div>
          ))}

          <div className="empty-state">
            <strong>Alert delivery is not connected</strong>
            <p>
              This screen does not claim that scheduled monitoring or
              notifications are active.
            </p>
          </div>
        </div>
      )}

      {page === 'Evaluation & Deployment' && (
        <>
          <div className="stats-grid">
            {[
              ['RAG EVALUATION', 'Pending', 'No measured score displayed'],
              ['TEST SUITE', 'Pending', 'Run tests before release'],
              ['CONTAINERIZATION', 'Pending', 'Docker setup not verified'],
              ['DEPLOYMENT', 'Local', 'Current development environment'],
            ].map(([name, value, detail], index) => (
              <div className="stat-card" key={name}>
                <div className={`stat-icon ${['blue', 'purple', 'green', 'orange'][index]}`}>
                  {['◉', '✓', '⌘', '◎'][index]}
                </div>
                <p>{name}</p>
                <h3>{value}</h3>
                <small>{detail}</small>
              </div>
            ))}
          </div>

          <div className="data-panel">
            <div className="panel-heading">
              <div>
                <h3>Readiness checklist</h3>
                <p>These are tracked tasks, not completed test results.</p>
              </div>
            </div>

            {[
              ['Backend and frontend integration', 'Verify all API routes and UI flows'],
              ['Retrieval evaluation', 'Measure relevance and answer grounding'],
              ['Regression tests', 'Run reproducible test suite'],
              ['Documentation', 'Record setup, limitations and evidence'],
              ['Deployment checks', 'Verify container and deployment configuration'],
            ].map(([name, detail]) => (
              <div className="check-row" key={name}>
                <div>
                  <strong>{name}</strong>
                  <small>{detail}</small>
                </div>
                <span className="status-pill pending">Pending</span>
              </div>
            ))}
          </div>
        </>
      )}

      <div className="info-note">
        <strong>Implementation status</strong>
        <span>
          This page is currently a frontend interface. Its backend functionality
          has not yet been implemented or validated. Do not use it as a source
          of legal or compliance determinations.
        </span>
      </div>
    </section>
  );
}

export default function App() {
  const [activePage, setActivePage] = useState('Overview');
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState(null);
  const [error, setError] = useState('');
  const [apiStatus, setApiStatus] = useState('Checking');

  useEffect(() => {
    let cancelled = false;

    fetch(`${API_URL}/health`)
      .then(result => {
        if (!result.ok) throw new Error('Backend unavailable');
        if (!cancelled) setApiStatus('Online');
      })
      .catch(() => {
        if (!cancelled) setApiStatus('Offline');
      });

    return () => {
      cancelled = true;
    };
  }, []);

  async function ask() {
    setLoading(true);
    setError('');
    setResponse(null);

    try {
      const result = await fetch(`${API_URL}/api/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      });

      if (!result.ok) {
        const data = await result.json().catch(() => ({}));
        throw new Error(data.detail || `Request failed (${result.status})`);
      }

      setResponse(await result.json());
    } catch (err) {
      setError(err.message || 'Unable to contact the backend.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">R</div>
          <div>
            <strong>RegulaAI</strong>
            <small>RBI & SEBI INTELLIGENCE</small>
          </div>
        </div>

        <nav className="side-nav">
          {navigation.map(item => (
            <button
              key={item.name}
              className={activePage === item.name ? 'nav-item active' : 'nav-item'}
              onClick={() => setActivePage(item.name)}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span className={`status-dot ${apiStatus === 'Online' ? 'online' : ''}`}></span>
          <span>Backend {apiStatus}</span>
          <small>Research prototype</small>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <span className="topbar-label">WORKSPACE</span>
            <strong>{activePage}</strong>
          </div>
          <span className="topbar-tag">RBI · SEBI</span>
        </header>

        {activePage === 'Overview' && (
          <Overview
            apiStatus={apiStatus}
            setActivePage={setActivePage}
          />
        )}

        {activePage === 'AI Assistant' && (
          <Assistant
            question={question}
            setQuestion={setQuestion}
            loading={loading}
            ask={ask}
            response={response}
            error={error}
          />
        )}

        {activePage === 'Document Explorer' && <DocumentExplorer />}
        {activePage === 'Lifecycle Tracking' && <LifecycleTracking />}
                    {activePage === 'Policy Impact' && <PolicyImpact />}
                    {activePage === 'Alerts & Monitoring' && <AlertsMonitoring />}
                    {activePage === 'Evaluation & Deployment' && <EvaluationDeployment />}

       {!['Overview', 'AI Assistant', 'Document Explorer', 'Lifecycle Tracking', 'Policy Impact','Alerts & Monitoring','Evaluation & Deployment'].includes(activePage) && (
          <ModulePage key={activePage} page={activePage} />
        )}
      </main>
    </div>
  );
}
