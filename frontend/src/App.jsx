
import { useEffect, useState } from "react";
import "./App.css";

const API_BASE_URL = "http://127.0.0.1:8000";

const APPLICATION_STATUSES = [
  "Interested",
  "Applied",
  "Interview",
  "Rejected",
  "Offer",
];

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [backendStatus, setBackendStatus] = useState("Checking...");
  const [keyword, setKeyword] = useState("SAP BTP");
  const [limit, setLimit] = useState(10);

  const [jobs, setJobs] = useState([]);
  const [savedJobs, setSavedJobs] = useState([]);
  const [jobSource, setJobSource] = useState("");

  const [loading, setLoading] = useState(false);
  const [savedLoading, setSavedLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [savingUrl, setSavingUrl] = useState("");
  const [updatingUrl, setUpdatingUrl] = useState("");

  // Applications dashboard filters
  const [applicationFilter, setApplicationFilter] = useState("All");
  const [applicationSearch, setApplicationSearch] = useState("");

  // AI Assistant state
  const [assistantMessages, setAssistantMessages] = useState([
    {
      role: "assistant",
      content:
        "Hello! I'm your CareerPilot AI assistant. I know your career profile and goals. What would you like help with today?",
    },
  ]);

  const [assistantInput, setAssistantInput] = useState("");
  const [assistantLoading, setAssistantLoading] = useState(false);
  const [assistantError, setAssistantError] = useState("");

  // Jobs selected for application preparation
  const [selectedApplicationJobs, setSelectedApplicationJobs] = useState([]);

  useEffect(() => {
    checkBackend();
    loadSavedJobs();
  }, []);

  async function checkBackend() {
    try {
      const response = await fetch(`${API_BASE_URL}/api/health`);

      if (!response.ok) {
        throw new Error("Backend unavailable");
      }

      setBackendStatus("Connected");
    } catch {
      setBackendStatus("Disconnected");
    }
  }

  async function loadSavedJobs() {
    setSavedLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/api/jobs/saved`);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not load saved jobs.");
      }

      setSavedJobs(data.jobs || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavedLoading(false);
    }
  }

  async function searchRemotive(event) {
    event?.preventDefault();

    if (!keyword.trim()) {
      setError("Please enter a job-search keyword.");
      return;
    }

    setLoading(true);
    setError("");
    setNotice("");
    setJobs([]);
    setJobSource("Remotive");

    try {
      const params = new URLSearchParams({
        keyword: keyword.trim(),
        limit: String(limit),
      });

      const response = await fetch(
        `${API_BASE_URL}/api/jobs/remotive?${params.toString()}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not search Remotive jobs.");
      }

      setJobs(data.jobs || []);

      if (!data.jobs?.length) {
        setNotice("No jobs were returned for this search.");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function searchGmail() {
    setLoading(true);
    setError("");
    setNotice("");
    setJobs([]);
    setJobSource("Gmail Job Alerts");

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/jobs/gmail?max_results=${limit}`
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not fetch Gmail job alerts.");
      }

      setJobs(data.jobs || []);

      if (!data.jobs?.length) {
        setNotice("No job alerts were found.");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function saveJob(job) {
    setSavingUrl(job.url);
    setError("");
    setNotice("");

    try {
      const response = await fetch(`${API_BASE_URL}/api/jobs/save`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ job }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not save this job.");
      }

      setNotice(data.message || "Job saved successfully!");

      await loadSavedJobs();
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingUrl("");
    }
  }

  async function updateJobStatus(jobUrl, newStatus) {
    setUpdatingUrl(jobUrl);
    setError("");
    setNotice("");

    try {
      const response = await fetch(`${API_BASE_URL}/api/jobs/status`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          job_url: jobUrl,
          new_status: newStatus,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not update job status.");
      }

      if (data.success === false || data.updated === false) {
        throw new Error(
          data.message || "The job was not found in your tracker."
        );
      }

      setSavedJobs((previousJobs) =>
        previousJobs.map((job) =>
          job.url === jobUrl ? { ...job, status: newStatus } : job
        )
      );

      setNotice(`Status updated to "${newStatus}".`);
    } catch (err) {
      setError(err.message);
      await loadSavedJobs();
    } finally {
      setUpdatingUrl("");
    }
  }

  function openJob(url) {
    if (url) {
      window.open(url, "_blank", "noopener,noreferrer");
    }
  }

  // ==========================================
  // AI ASSISTANT FUNCTIONS
  // ==========================================

  function toggleApplicationSelection(job) {
    if (!job.url) {
      return;
    }

    setSelectedApplicationJobs((previousJobs) => {
      const alreadySelected = previousJobs.some(
        (item) => item.url === job.url
      );

      if (alreadySelected) {
        return previousJobs.filter((item) => item.url !== job.url);
      }

      return [...previousJobs, job];
    });
  }

  async function sendAssistantMessage(message) {
    const userMessage = message.trim();

    if (!userMessage || assistantLoading) {
      return;
    }

    setAssistantMessages((previous) => [
      ...previous,
      {
        role: "user",
        content: userMessage,
      },
    ]);

    setAssistantInput("");
    setAssistantLoading(true);
    setAssistantError("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/assistant/chat`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            message: userMessage,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "The AI assistant could not respond."
        );
      }

      setAssistantMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.response,
          jobs: data.jobs || [],
          action: data.action || "chat",
        },
      ]);
    } catch (err) {
      setAssistantError(err.message);
    } finally {
      setAssistantLoading(false);
    }
  }

  async function startNewAssistantChat() {
    if (assistantLoading) {
      return;
    }

    setAssistantLoading(true);
    setAssistantError("");

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/assistant/reset`,
        {
          method: "POST",
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Could not start a new conversation."
        );
      }

      setAssistantMessages([
        {
          role: "assistant",
          content:
            "Hello! I'm your CareerPilot AI assistant. Your new conversation has started. What would you like to discuss?",
        },
      ]);

      setAssistantInput("");
      setSelectedApplicationJobs([]);
    } catch (err) {
      setAssistantError(err.message);
    } finally {
      setAssistantLoading(false);
    }
  }

  // ==========================================
  // DASHBOARD
  // ==========================================

  function renderDashboard() {
    const appliedCount = savedJobs.filter(
      (job) => job.status === "Applied"
    ).length;

    return (
      <>
        <div className="page-heading">
          <div>
            <p className="eyebrow">OVERVIEW</p>
            <h1>Dashboard</h1>
            <p className="page-subtitle">
              Welcome back! Here's an overview of your job search.
            </p>
          </div>

          <button
            className="primary-button"
            onClick={() => handleNavigation("Find Jobs")}
          >
            + Find Jobs
          </button>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon purple">⌕</div>
            <p>Total Saved Jobs</p>
            <h2>{savedJobs.length}</h2>
            <span>Jobs in your tracker</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon blue">↗</div>
            <p>Jobs Discovered</p>
            <h2>—</h2>
            <span>Search to discover jobs</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon orange">◷</div>
            <p>Applications</p>
            <h2>{appliedCount}</h2>
            <span>Marked as applied</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon green">✦</div>
            <p>Backend Status</p>
            <h2 className="status-value">{backendStatus}</h2>
            <span>FastAPI connection</span>
          </div>
        </div>

        <div className="content-grid">
          <section className="panel welcome-panel">
            <p className="eyebrow">YOUR PERSONAL JOB ASSISTANT</p>
            <h2>Find opportunities that match your skills.</h2>
            <p>
              Search job alerts, discover remote opportunities, compare match
              scores and save interesting jobs in one place.
            </p>

            <button
              className="primary-button"
              onClick={() => handleNavigation("Find Jobs")}
            >
              Explore Jobs
            </button>
          </section>

          <section className="panel quick-panel">
            <h2>Quick actions</h2>

            <button
              className="quick-action"
              onClick={() => handleNavigation("Find Jobs")}
            >
              <span>⌕</span>
              <div>
                <strong>Search for jobs</strong>
                <small>Search Remotive and Gmail alerts</small>
              </div>
              <span className="quick-arrow">→</span>
            </button>

            <button
              className="quick-action"
              onClick={() => handleNavigation("Saved Jobs")}
            >
              <span>☆</span>
              <div>
                <strong>View saved jobs</strong>
                <small>Review your tracked opportunities</small>
              </div>
              <span className="quick-arrow">→</span>
            </button>

            <button
              className="quick-action"
              onClick={() => handleNavigation("Applications")}
            >
              <span>▤</span>
              <div>
                <strong>View applications</strong>
                <small>Monitor your application pipeline</small>
              </div>
              <span className="quick-arrow">→</span>
            </button>

            <button
              className="quick-action"
              onClick={() => handleNavigation("AI Assistant")}
            >
              <span>✳</span>
              <div>
                <strong>Ask AI Assistant</strong>
                <small>Get personalized career guidance</small>
              </div>
              <span className="quick-arrow">→</span>
            </button>
          </section>
        </div>
      </>
    );
  }

  // ==========================================
  // FIND JOBS
  // ==========================================

  function renderFindJobs() {
    return (
      <>
        <div className="page-heading">
          <div>
            <p className="eyebrow">OPPORTUNITIES</p>
            <h1>Find Jobs</h1>
            <p className="page-subtitle">
              Discover jobs from Remotive and your Gmail job alerts.
            </p>
          </div>
        </div>

        <section className="panel search-panel">
          <h2>Search Remotive</h2>

          <form className="search-form" onSubmit={searchRemotive}>
            <div className="search-field">
              <label htmlFor="keyword">Job keyword</label>
              <input
                id="keyword"
                type="text"
                value={keyword}
                onChange={(event) => setKeyword(event.target.value)}
                placeholder="e.g. SAP BTP, Node.js, AI Engineer"
              />
            </div>

            <div className="limit-field">
              <label htmlFor="limit">Results</label>
              <select
                id="limit"
                value={limit}
                onChange={(event) => setLimit(Number(event.target.value))}
              >
                <option value={5}>5 jobs</option>
                <option value={10}>10 jobs</option>
                <option value={20}>20 jobs</option>
              </select>
            </div>

            <button
              className="primary-button search-button"
              type="submit"
              disabled={loading}
            >
              Search Remotive
            </button>
          </form>

          <div className="source-divider">
            <span>OR</span>
          </div>

          <div className="gmail-search-row">
            <div>
              <strong>Gmail Job Alerts</strong>
              <p>Find jobs received from LinkedIn, Naukri and Instahyre.</p>
            </div>

            <button
              className="secondary-button"
              onClick={searchGmail}
              disabled={loading}
            >
              Fetch Gmail Jobs
            </button>
          </div>
        </section>

        {error && <div className="alert error-alert">{error}</div>}
        {notice && <div className="alert success-alert">{notice}</div>}

        {loading && (
          <div className="loading-panel">
            <div className="loader"></div>
            <p>Finding jobs for you...</p>
          </div>
        )}

        {!loading && jobs.length > 0 && (
          <section className="results-section">
            <div className="results-heading">
              <div>
                <p className="eyebrow">SEARCH RESULTS</p>
                <h2>{jobs.length} jobs found</h2>
              </div>
              <span className="source-label">{jobSource}</span>
            </div>

            <div className="job-list">
              {jobs.map((job, index) => {
                const isSaved = savedJobs.some(
                  (savedJob) => savedJob.url === job.url
                );

                return (
                  <article className="job-card" key={job.url || index}>
                    <div className="job-card-top">
                      <div className="company-avatar">
                        {(job.company || "J")
                          .trim()
                          .charAt(0)
                          .toUpperCase()}
                      </div>

                      <div className="job-main-info">
                        <h3>{job.title || "Untitled role"}</h3>
                        <p className="company-name">
                          {job.company || "Company not specified"}
                        </p>

                        <div className="job-meta">
                          <span>
                            ⌖ {job.location || "Location not specified"}
                          </span>

                          {job.salary && <span>{job.salary}</span>}

                          {job.job_type && (
                            <span>{job.job_type.replaceAll("_", " ")}</span>
                          )}
                        </div>
                      </div>

                      <div className="match-score">
                        <strong>
                          {job.final_match_score ?? job.match_score ?? 0}%
                        </strong>
                        <span>Match</span>
                      </div>
                    </div>

                    <div className="job-tags">
                      <span className="source-tag">
                        {job.source || jobSource}
                      </span>

                      {job.matched_role && (
                        <span className="role-tag">{job.matched_role}</span>
                      )}

                      {job.description_available === false && (
                        <span className="description-tag">
                          Description unavailable
                        </span>
                      )}
                    </div>

                    {job.ai_recommendation && (
                      <div className="skills-row">
                        <strong>AI Recommendation:</strong>
                        <span>{job.ai_recommendation}</span>
                      </div>
                    )}

                    {job.matched_skills?.length > 0 && (
                      <div className="skills-row">
                        <strong>Matched skills:</strong>
                        <span>{job.matched_skills.join(", ")}</span>
                      </div>
                    )}

                    {job.description && (
                      <details className="description-details">
                        <summary>View job description</summary>
                        <p>{job.description}</p>
                      </details>
                    )}

                    <div className="job-card-actions">
                      <button
                        className="secondary-button"
                        onClick={() => openJob(job.url)}
                        disabled={!job.url}
                      >
                        View Job ↗
                      </button>

                      <button
                        className="primary-button"
                        onClick={() => saveJob(job)}
                        disabled={
                          !job.url || isSaved || savingUrl === job.url
                        }
                      >
                        {savingUrl === job.url
                          ? "Saving..."
                          : isSaved
                            ? "Saved ✓"
                            : "☆ Save Job"}
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        )}
      </>
    );
  }

  // ==========================================
  // SAVED JOBS
  // ==========================================

  function renderSavedJobs() {
    return (
      <>
        <div className="page-heading">
          <div>
            <p className="eyebrow">YOUR TRACKER</p>
            <h1>Saved Jobs</h1>
            <p className="page-subtitle">
              Manage your saved opportunities and track application progress.
            </p>
          </div>

          <button
            className="secondary-button"
            onClick={loadSavedJobs}
            disabled={savedLoading}
          >
            ↻ Refresh
          </button>
        </div>

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon purple">☆</div>
            <p>Total Saved</p>
            <h2>{savedJobs.length}</h2>
            <span>Tracked opportunities</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon blue">↗</div>
            <p>Applied</p>
            <h2>
              {savedJobs.filter((job) => job.status === "Applied").length}
            </h2>
            <span>Applications submitted</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon orange">◷</div>
            <p>Interviews</p>
            <h2>
              {savedJobs.filter((job) => job.status === "Interview").length}
            </h2>
            <span>Interview opportunities</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon green">★</div>
            <p>Offers</p>
            <h2>
              {savedJobs.filter((job) => job.status === "Offer").length}
            </h2>
            <span>Offers received</span>
          </div>
        </div>

        {error && <div className="alert error-alert">{error}</div>}
        {notice && <div className="alert success-alert">{notice}</div>}

        {savedLoading ? (
          <div className="loading-panel">
            <div className="loader"></div>
            <p>Loading your saved jobs...</p>
          </div>
        ) : savedJobs.length === 0 ? (
          <section className="panel empty-state">
            <div className="empty-icon">☆</div>
            <h2>No saved jobs yet</h2>
            <p>
              Search for opportunities and save jobs you are interested in.
            </p>
            <button
              className="primary-button"
              onClick={() => handleNavigation("Find Jobs")}
            >
              Find Jobs
            </button>
          </section>
        ) : (
          <section className="results-section">
            <div className="results-heading">
              <div>
                <p className="eyebrow">JOB TRACKER</p>
                <h2>{savedJobs.length} saved opportunities</h2>
              </div>
            </div>

            <div className="job-list">
              {savedJobs.map((job, index) => (
                <article
                  className="job-card saved-job-card"
                  key={job.url || index}
                >
                  <div className="job-card-top">
                    <div className="company-avatar">
                      {(job.company || "J")
                        .trim()
                        .charAt(0)
                        .toUpperCase()}
                    </div>

                    <div className="job-main-info">
                      <h3>{job.title}</h3>
                      <p className="company-name">{job.company}</p>

                      <div className="job-meta">
                        <span>
                          ⌖ {job.location || "Location not specified"}
                        </span>
                        <span>{job.source || "Unknown source"}</span>
                        {job.date_added && (
                          <span>Saved: {job.date_added}</span>
                        )}
                      </div>
                    </div>

                    <div className="match-score">
                      <strong>
                        {job.final_match_score ?? job.match_score ?? 0}%
                      </strong>
                      <span>Match</span>
                    </div>
                  </div>

                  <div className="saved-status-row">
                    <label htmlFor={`status-${index}`}>
                      Application status
                    </label>

                    <select
                      id={`status-${index}`}
                      value={job.status || "Interested"}
                      disabled={updatingUrl === job.url}
                      onChange={(event) =>
                        updateJobStatus(job.url, event.target.value)
                      }
                    >
                      {APPLICATION_STATUSES.map((status) => (
                        <option key={status} value={status}>
                          {status}
                        </option>
                      ))}
                    </select>

                    {updatingUrl === job.url && (
                      <span className="updating-label">Updating...</span>
                    )}
                  </div>

                  {job.matched_skills?.length > 0 && (
                    <div className="skills-row">
                      <strong>Matched skills:</strong>
                      <span>{job.matched_skills.join(", ")}</span>
                    </div>
                  )}

                  <div className="job-card-actions">
                    <button
                      className="secondary-button"
                      onClick={() => openJob(job.url)}
                      disabled={!job.url}
                    >
                      View Original Job ↗
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </section>
        )}
      </>
    );
  }

  // ==========================================
  // APPLICATIONS DASHBOARD
  // ==========================================

  function renderApplications() {
    const appliedJobs = savedJobs.filter(
      (job) => job.status !== "Interested"
    );

    const appliedCount = savedJobs.filter(
      (job) => job.status === "Applied"
    ).length;

    const interviewCount = savedJobs.filter(
      (job) => job.status === "Interview"
    ).length;

    const offerCount = savedJobs.filter(
      (job) => job.status === "Offer"
    ).length;

    const rejectedCount = savedJobs.filter(
      (job) => job.status === "Rejected"
    ).length;

    const filteredJobs = appliedJobs.filter((job) => {
      const matchesStatus =
        applicationFilter === "All" ||
        job.status === applicationFilter;

      const searchText = applicationSearch.toLowerCase().trim();

      const matchesSearch =
        (job.title || "").toLowerCase().includes(searchText) ||
        (job.company || "").toLowerCase().includes(searchText);

      return matchesStatus && matchesSearch;
    });

    return (
      <>
        <div className="page-heading">
          <div>
            <p className="eyebrow">APPLICATION MANAGEMENT</p>
            <h1>Applications</h1>
            <p className="page-subtitle">
              Monitor your job application journey in one place.
            </p>
          </div>

          <button
            className="secondary-button"
            onClick={loadSavedJobs}
            disabled={savedLoading}
          >
            ↻ Refresh
          </button>
        </div>

        {error && <div className="alert error-alert">{error}</div>}
        {notice && <div className="alert success-alert">{notice}</div>}

        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon purple">▤</div>
            <p>Total Applications</p>
            <h2>{appliedJobs.length}</h2>
            <span>Excluding Interested jobs</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon blue">↗</div>
            <p>Applied</p>
            <h2>{appliedCount}</h2>
            <span>Applications submitted</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon orange">◷</div>
            <p>Interviews</p>
            <h2>{interviewCount}</h2>
            <span>Interview opportunities</span>
          </div>

          <div className="stat-card">
            <div className="stat-icon green">★</div>
            <p>Offers</p>
            <h2>{offerCount}</h2>
            <span>Offers received</span>
          </div>
        </div>

        <section className="panel pipeline-panel">
          <h2>Application Pipeline</h2>
          <p className="pipeline-subtitle">
            Your saved jobs grouped by their current status.
          </p>

          <div className="pipeline-grid">
            {APPLICATION_STATUSES.map((status) => {
              const count = savedJobs.filter(
                (job) => (job.status || "Interested") === status
              ).length;

              return (
                <button
                  key={status}
                  className={`pipeline-item ${
                    applicationFilter === status ? "selected" : ""
                  }`}
                  onClick={() =>
                    setApplicationFilter(
                      applicationFilter === status ? "All" : status
                    )
                  }
                >
                  <strong>{count}</strong>
                  <span>{status}</span>
                </button>
              );
            })}
          </div>

          <p className="pipeline-subtitle">
            Rejected applications: {rejectedCount}
          </p>
        </section>

        <section className="panel application-list-panel">
          <div className="application-list-heading">
            <div>
              <h2>Application Records</h2>
              <p>Search and filter your tracked opportunities.</p>
            </div>
          </div>

          <div className="application-filters">
            <input
              type="text"
              placeholder="Search job title or company..."
              value={applicationSearch}
              onChange={(event) => setApplicationSearch(event.target.value)}
            />

            <select
              value={applicationFilter}
              onChange={(event) => setApplicationFilter(event.target.value)}
            >
              <option value="All">All statuses</option>

              {APPLICATION_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>
          </div>

          {savedLoading ? (
            <div className="loading-panel">
              <div className="loader"></div>
              <p>Loading applications...</p>
            </div>
          ) : filteredJobs.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">▤</div>
              <h2>No applications found</h2>
              <p>
                Change your filters or update a saved job's status to Applied,
                Interview, Offer or Rejected.
              </p>

              <button
                className="secondary-button"
                onClick={() => {
                  setApplicationFilter("All");
                  setApplicationSearch("");
                }}
              >
                Clear Filters
              </button>
            </div>
          ) : (
            <div className="job-list">
              {filteredJobs.map((job, index) => (
                <article className="job-card" key={job.url || index}>
                  <div className="job-card-top">
                    <div className="company-avatar">
                      {(job.company || "J")
                        .trim()
                        .charAt(0)
                        .toUpperCase()}
                    </div>

                    <div className="job-main-info">
                      <h3>{job.title || "Untitled role"}</h3>
                      <p className="company-name">
                        {job.company || "Company not specified"}
                      </p>

                      <div className="job-meta">
                        <span>
                          ⌖ {job.location || "Location not specified"}
                        </span>
                        <span>{job.source || "Unknown source"}</span>

                        {job.date_added && (
                          <span>Saved: {job.date_added}</span>
                        )}
                      </div>
                    </div>

                    <div className="match-score">
                      <strong>
                        {job.final_match_score ?? job.match_score ?? 0}%
                      </strong>
                      <span>Match</span>
                    </div>
                  </div>

                  <div className="saved-status-row">
                    <label htmlFor={`application-status-${index}`}>
                      Application status
                    </label>

                    <select
                      id={`application-status-${index}`}
                      value={job.status || "Interested"}
                      disabled={updatingUrl === job.url}
                      onChange={(event) =>
                        updateJobStatus(job.url, event.target.value)
                      }
                    >
                      {APPLICATION_STATUSES.map((status) => (
                        <option key={status} value={status}>
                          {status}
                        </option>
                      ))}
                    </select>

                    {updatingUrl === job.url && (
                      <span className="updating-label">Updating...</span>
                    )}
                  </div>

                  {job.matched_skills?.length > 0 && (
                    <div className="skills-row">
                      <strong>Matched skills:</strong>
                      <span>{job.matched_skills.join(", ")}</span>
                    </div>
                  )}

                  <div className="job-card-actions">
                    <button
                      className="secondary-button"
                      onClick={() => openJob(job.url)}
                      disabled={!job.url}
                    >
                      View Original Job ↗
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </>
    );
  }

  // ==========================================
  // AI ASSISTANT - JOB CARD COMPONENT
  // ==========================================

  function renderAssistantJobCard(job, jobIndex) {
    const isSelected = selectedApplicationJobs.some(
      (item) => item.url === job.url
    );

    const score =
      job.final_match_score ??
      job.ai_match_score ??
      job.match_score ??
      0;

    return (
      <article
        className="assistant-job-card"
        key={job.url || jobIndex}
      >
        <div className="assistant-job-card-header">
          <div>
            <h3>{job.title || "Untitled role"}</h3>
            <p>{job.company || "Company unavailable"}</p>
          </div>

          <div className="assistant-job-score">
            <strong>{score}%</strong>
            <span>Match</span>
          </div>
        </div>

        <div className="assistant-job-details">
          <span>
            ⌖ {job.location || "Location unavailable"}
          </span>

          {job.ai_recommendation && (
            <span>{job.ai_recommendation}</span>
          )}
        </div>

        {job.ai_reason && (
          <div className="assistant-job-reason">
            <strong>AI assessment</strong>
            <p>{job.ai_reason}</p>
          </div>
        )}

        {job.ai_matched_skills?.length > 0 && (
          <div className="assistant-job-skills">
            <strong>Matched skills:</strong>
            <p>{job.ai_matched_skills.join(", ")}</p>
          </div>
        )}

        {job.ai_missing_skills?.length > 0 && (
          <div className="assistant-job-skills">
            <strong>Skills to verify:</strong>
            <p>{job.ai_missing_skills.join(", ")}</p>
          </div>
        )}

        {!job.ai_evaluated && (
          <p className="assistant-job-warning">
            AI evaluation unavailable. This result uses preliminary matching
            only.
          </p>
        )}

        {job.description_available === false && (
          <p className="assistant-job-warning">
            Full job description unavailable. Review the original listing
            before deciding whether to apply.
          </p>
        )}

        <div className="assistant-job-actions">
          <button
            className="secondary-button"
            onClick={() => openJob(job.url)}
            disabled={!job.url}
          >
            View Job ↗
          </button>

          <button
            className="primary-button"
            onClick={() => toggleApplicationSelection(job)}
            disabled={!job.url}
          >
            {isSelected ? "✓ Selected" : "Prepare Application"}
          </button>
        </div>
      </article>
    );
  }

  // ==========================================
  // AI ASSISTANT PAGE
  // ==========================================

  function renderAIAssistant() {
    const suggestedPrompts = [
      "Analyze my career profile and experience.",
      "Which job roles should I prioritize?",
      "Which technical skills should I improve?",
      "How can I prepare for a better salary hike?",
      "Fetch the latest jobs from my Gmail and rank them.",
    ];

    return (
      <>
        <div className="page-heading">
          <div>
            <p className="eyebrow">YOUR PERSONAL AI CAREER ADVISOR</p>
            <h1>AI Assistant</h1>
            <p className="page-subtitle">
              Ask questions about your career, skills and job search.
            </p>
          </div>

          <button
            className="secondary-button"
            onClick={startNewAssistantChat}
            disabled={assistantLoading}
          >
            + New Chat
          </button>
        </div>

        <section className="assistant-panel">
          <div className="assistant-header">
            <div className="assistant-avatar">AI</div>

            <div>
              <h2>CareerPilot Assistant</h2>
              <p>
                <span className="assistant-online-dot"></span>
                Powered by Ollama · Llama 3.2
              </p>
            </div>
          </div>

          <div className="assistant-messages">
            {assistantMessages.map((message, index) => (
              <div
                className={`message-row ${
                  message.role === "user" ? "user-message-row" : ""
                }`}
                key={index}
              >
                {message.role === "assistant" && (
                  <div className="message-avatar">AI</div>
                )}

                <div
                  className={`message-bubble ${
                    message.role === "user"
                      ? "user-message"
                      : "assistant-message"
                  }`}
                >
                  <span className="message-sender">
                    {message.role === "user" ? "You" : "CareerPilot"}
                  </span>

                  <p>{message.content}</p>

                  {message.jobs?.length > 0 && (
                    <div className="assistant-job-results">
                      <div className="assistant-job-results-heading">
                        <strong>AI-ranked job opportunities</strong>
                        <span>{message.jobs.length} jobs found</span>
                      </div>

                      {message.jobs.map((job, jobIndex) =>
                        renderAssistantJobCard(job, jobIndex)
                      )}
                    </div>
                  )}
                </div>

                {message.role === "user" && (
                  <div className="message-avatar user-avatar">P</div>
                )}
              </div>
            ))}

            {assistantLoading && (
              <div className="message-row">
                <div className="message-avatar">AI</div>

                <div className="message-bubble assistant-message">
                  <span className="message-sender">CareerPilot</span>

                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            )}

            {assistantError && (
              <div className="assistant-error">
                {assistantError}
              </div>
            )}
          </div>

          {selectedApplicationJobs.length > 0 && (
            <div className="selected-application-panel">
              <div>
                <strong>
                  {selectedApplicationJobs.length} jobs selected
                </strong>
                <p>
                  These jobs are ready for the next application-preparation
                  step. No applications have been submitted.
                </p>
              </div>

              <button
                className="secondary-button"
                onClick={() => setSelectedApplicationJobs([])}
              >
                Clear Selection
              </button>
            </div>
          )}

          {assistantMessages.length === 1 && (
            <div className="suggested-prompts">
              <p>Try asking</p>

              <div className="prompt-list">
                {suggestedPrompts.map((prompt) => (
                  <button
                    key={prompt}
                    className="suggestion-button"
                    disabled={assistantLoading}
                    onClick={() => sendAssistantMessage(prompt)}
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          )}

          <form
            className="assistant-input-area"
            onSubmit={(event) => {
              event.preventDefault();
              sendAssistantMessage(assistantInput);
            }}
          >
            <input
              type="text"
              value={assistantInput}
              onChange={(event) => setAssistantInput(event.target.value)}
              placeholder="Ask CareerPilot anything about your career..."
              disabled={assistantLoading}
            />

            <button
              type="submit"
              className="primary-button assistant-send-button"
              disabled={!assistantInput.trim() || assistantLoading}
            >
              {assistantLoading ? "Thinking..." : "Send ↑"}
            </button>
          </form>

          <p className="assistant-disclaimer">
            CareerPilot AI can make mistakes. Review important career
            decisions before acting on its suggestions.
          </p>
        </section>
      </>
    );
  }

  // ==========================================
  // PLACEHOLDER PAGES
  // ==========================================

  function renderPlaceholder(title, description) {
    return (
      <div className="page-heading">
        <div>
          <p className="eyebrow">PERSONAL JOB SEARCH AGENT</p>
          <h1>{title}</h1>
          <p className="page-subtitle">{description}</p>
        </div>
      </div>
    );
  }

  // ==========================================
  // NAVIGATION
  // ==========================================

  function handleNavigation(page) {
    setActivePage(page);
    setError("");
    setNotice("");

    if (page === "Saved Jobs" || page === "Applications") {
      loadSavedJobs();
    }
  }

  function renderContent() {
    switch (activePage) {
      case "Dashboard":
        return renderDashboard();

      case "Find Jobs":
        return renderFindJobs();

      case "Saved Jobs":
        return renderSavedJobs();

      case "Job Matches":
        return renderPlaceholder(
          "Job Matches",
          "Review opportunities based on your career profile."
        );

      case "Applications":
        return renderApplications();

      case "AI Assistant":
        return renderAIAssistant();

      case "Settings":
        return renderPlaceholder(
          "Settings",
          "Manage your job-search preferences."
        );

      default:
        return renderDashboard();
    }
  }

  // ==========================================
  // SIDEBAR MENU
  // ==========================================

  const menuItems = [
    { name: "Dashboard", icon: "▦" },
    { name: "Find Jobs", icon: "⌕" },
    { name: "Job Matches", icon: "✧" },
    { name: "Saved Jobs", icon: "☆" },
    { name: "Applications", icon: "▤" },
    { name: "AI Assistant", icon: "✳" },
    { name: "Settings", icon: "⚙" },
  ];

  // ==========================================
  // MAIN UI
  // ==========================================

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-logo">AI</div>

          <div>
            <h2>CareerPilot</h2>
            <span>Personal Job Agent</span>
          </div>
        </div>

        <p className="sidebar-label">WORKSPACE</p>

        <nav className="sidebar-nav">
          {menuItems.map((item) => (
            <button
              key={item.name}
              className={`nav-item ${
                activePage === item.name ? "active" : ""
              }`}
              onClick={() => handleNavigation(item.name)}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="connection-indicator">
            <span
              className={`connection-dot ${
                backendStatus === "Connected" ? "online" : "offline"
              }`}
            ></span>

            <div>
              <strong>Backend</strong>
              <small>{backendStatus}</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <span>Personal AI Job Search Agent</span>

          <button className="profile-circle" title="Profile">
            P
          </button>
        </header>

        <div className="page-content">{renderContent()}</div>
      </main>
    </div>
  );
}

export default App;
