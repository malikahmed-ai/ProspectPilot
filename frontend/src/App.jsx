import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  Bell,
  BriefcaseBusiness,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  FileText,
  Filter,
  Globe,
  LayoutDashboard,
  Menu,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Target,
  Users,
  X,
  Zap,
  ExternalLink,
  AlertCircle,
  Copy,
  RefreshCw,
  Eye,
  ChartNoAxesCombined,
  LogOut,
  Trash2,
} from "lucide-react";

import {
  analyzeBusiness,
  getReports,
  getCurrentUser,
  deleteReport,
} from "./services/api";
import { exportResearchReport } from "./services/pdfExport";
import AuthPage from "./components/AuthPage";

/* =========================================================
   PROSPECTPILOT
   Main application component
========================================================= */

const NAVIGATION = [
  {
    section: "WORKSPACE",
    items: [
      { name: "Dashboard", icon: LayoutDashboard },
      { name: "Research Business", icon: Search },
      { name: "Leads", icon: Users },
      { name: "Reports", icon: FileText },
    ],
  },
  {
    section: "PREFERENCES",
    items: [
      { name: "Settings", icon: Settings },
    ],
  },
];

const EMPTY_STATS = [
  {
    title: "Businesses Researched",
    value: "0",
    change: "Start your first research",
    icon: Globe,
    color: "teal",
  },
  {
    title: "Verified Opportunities",
    value: "0",
    change: "Evidence-backed findings",
    icon: Target,
    color: "blue",
  },
  {
    title: "Reports Generated",
    value: "0",
    change: "Research reports",
    icon: FileText,
    color: "purple",
  },
  {
    title: "Research Activity",
    value: "0",
    change: "Businesses analyzed",
    icon: Activity,
    color: "orange",
  },
];

/* =========================================================
   REUSABLE COMPONENTS
========================================================= */

function SectionHeading({ eyebrow, title, description, action }) {
  return (
    <div className="section-heading">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && (
          <p className="section-description">{description}</p>
        )}
      </div>

      {action && (
        <div className="section-heading-action">
          {action}
        </div>
      )}
    </div>
  );
}

function GlassCard({ children, className = "" }) {
  return (
    <section className={`glass-card ${className}`}>
      {children}
    </section>
  );
}

function IconTile({ icon: Icon, color = "teal" }) {
  return (
    <div className={`icon-tile icon-tile-${color}`}>
      <Icon size={19} />
    </div>
  );
}

function EmptyState({
  icon: Icon = Search,
  title,
  description,
  action,
}) {
  return (
    <div className="empty-state">
      <div className="empty-state-icon">
        <Icon size={28} />
      </div>

      <h3>{title}</h3>
      <p>{description}</p>

      {action}
    </div>
  );
}

function StatusPill({ status }) {
  const normalized = String(status || "unknown").toLowerCase();

  let className = "status-neutral";

  if (
    normalized === "supported" ||
    normalized === "verified" ||
    normalized === "success"
  ) {
    className = "status-success";
  } else if (
    normalized === "insufficient_evidence" ||
    normalized === "not_observed"
  ) {
    className = "status-warning";
  } else if (normalized === "failed") {
    className = "status-danger";
  }

  return (
    <span className={`status-pill ${className}`}>
      <span className="status-dot"></span>
      {normalized.replaceAll("_", " ")}
    </span>
  );
}

function PrimaryButton({
  children,
  onClick,
  type = "button",
  disabled = false,
  icon: Icon,
}) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className="primary-button"
    >
      {Icon && <Icon size={17} />}
      {children}
    </button>
  );
}

function SecondaryButton({
  children,
  onClick,
  icon: Icon,
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className="secondary-button"
    >
      {Icon && <Icon size={16} />}
      {children}
    </button>
  );
}

/* =========================================================
   BACKGROUND ENVIRONMENT
========================================================= */

function DigitalEnvironment() {
  return (
    <div className="digital-environment" aria-hidden="true">
      <div className="environment-grid"></div>

      <div className="environment-light environment-light-one"></div>
      <div className="environment-light environment-light-two"></div>

      <div className="environment-architecture">
        <div className="architecture-ring architecture-ring-one"></div>
        <div className="architecture-ring architecture-ring-two"></div>
        <div className="architecture-ring architecture-ring-three"></div>

        <div className="architecture-core">
          <div className="core-inner"></div>
          <div className="core-highlight"></div>
        </div>

        <div className="architecture-platform platform-one"></div>
        <div className="architecture-platform platform-two"></div>
      </div>

      <div className="environment-floor"></div>
      <div className="environment-vignette"></div>
    </div>
  );
}

/* =========================================================
   SIDEBAR
========================================================= */

function Sidebar({
  activePage,
  setActivePage,
  mobileMenu,
  setMobileMenu,
}) {
  return (
    <>
      {mobileMenu && (
        <button
          className="mobile-overlay"
          onClick={() => setMobileMenu(false)}
          aria-label="Close navigation"
        />
      )}

      <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-symbol">
            <Sparkles size={23} />
          </div>

          <div>
            <h2>ProspectPilot</h2>
            <span>AI SALES INTELLIGENCE</span>
          </div>

          <button
            className="sidebar-close"
            onClick={() => setMobileMenu(false)}
            aria-label="Close menu"
          >
            <X size={19} />
          </button>
        </div>

        <div className="workspace-switcher">
          <div className="workspace-avatar">P</div>

          <div className="workspace-info">
            <strong>My Workspace</strong>
            <span>Personal workspace</span>
          </div>

          <ChevronDown size={15} />
        </div>

        <nav className="sidebar-navigation">
          {NAVIGATION.map((group) => (
            <div className="navigation-group" key={group.section}>
              <p className="navigation-label">{group.section}</p>

              {group.items.map((item) => {
                const Icon = item.icon;
                const isActive = activePage === item.name;

                return (
                  <button
                    key={item.name}
                    onClick={() => {
                      setActivePage(item.name);
                      setMobileMenu(false);
                    }}
                    className={`navigation-link ${
                      isActive ? "navigation-link-active" : ""
                    }`}
                  >
                    <Icon size={18} />
                    <span>{item.name}</span>

                    {isActive && (
                      <span className="navigation-indicator"></span>
                    )}
                  </button>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <div className="help-icon">
              <CircleHelp size={19} />
            </div>

            <div>
              <strong>Need assistance?</strong>
              <span>Explore your workspace</span>
            </div>
          </div>

          <div className="sidebar-profile">
            <div className="profile-avatar">PP</div>

            <div className="profile-details">
              <strong>Workspace Owner</strong>
              <span>Personal account</span>
            </div>

            <button
              className="icon-button"
              onClick={() => setActivePage("Settings")}
              aria-label="Open settings"
            >
              <Settings size={17} />
            </button>
          </div>
        </div>
      </aside>
    </>
  );
}

/* =========================================================
   TOPBAR
========================================================= */

function Topbar({
  activePage,
  setMobileMenu,
  user,
  onLogout,
}) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          className="mobile-menu-button"
          onClick={() => setMobileMenu(true)}
          aria-label="Open navigation"
        >
          <Menu size={21} />
        </button>

        <div>
          <p className="topbar-breadcrumb">
            Workspace <span>/</span> {activePage}
          </p>

          <h2>{activePage}</h2>
        </div>
      </div>

      <div className="topbar-right">
        <div className="system-status">
          <span className="system-status-dot"></span>
          System ready
        </div>

        <button className="topbar-icon-button" aria-label="Notifications">
          <Bell size={19} />
          <span className="notification-indicator"></span>
        </button>

        <button
          className="topbar-icon-button"
          onClick={onLogout}
          aria-label="Sign out"
          title={`Sign out ${user?.email || ""}`}
        >
          <LogOut size={18} />
        </button>

        <div className="topbar-avatar">
          {(user?.email || "PP").slice(0, 2).toUpperCase()}
        </div>
      </div>
    </header>
  );
}

/* =========================================================
   DASHBOARD
========================================================= */

function Dashboard({
  history,
  setActivePage,
}) {
  const stats = useMemo(() => {
    const businesses = history.length;

    const opportunities = history.reduce((total, item) => {
      return total + (item.verifiedOpportunities || 0);
    }, 0);

    return [
      {
        ...EMPTY_STATS[0],
        value: String(businesses),
      },
      {
        ...EMPTY_STATS[1],
        value: String(opportunities),
      },
      {
        ...EMPTY_STATS[2],
        value: String(businesses),
      },
      {
        ...EMPTY_STATS[3],
        value: String(businesses),
      },
    ];
  }, [history]);

  return (
    <div className="page-content">
      <SectionHeading
        eyebrow="YOUR WORKSPACE"
        title="Business Overview"
        description="Your research activity and website opportunity intelligence."
        action={
          <PrimaryButton
            icon={Plus}
            onClick={() => setActivePage("Research Business")}
          >
            New Research
          </PrimaryButton>
        }
      />

      <div className="stats-grid">
        {stats.map((stat) => {
          const Icon = stat.icon;

          return (
            <GlassCard className="stat-card" key={stat.title}>
              <div className="stat-top">
                <span>{stat.title}</span>
                <IconTile icon={Icon} color={stat.color} />
              </div>

              <div className="stat-value">{stat.value}</div>

              <div className="stat-bottom">
                <span className="stat-caption">
                  {stat.change}
                </span>
                <ArrowUpRight size={16} />
              </div>
            </GlassCard>
          );
        })}
      </div>

      <GlassCard className="hero-panel">
        <div className="hero-content">
          <div className="hero-badge">
            <Sparkles size={15} />
            INTELLIGENT SALES RESEARCH
          </div>

          <h2>
            Find the opportunity
            <br />
            behind every website.
          </h2>

          <p>
            Research business websites, identify evidence-backed
            improvement opportunities and prepare personalized
            outreach drafts.
          </p>

          <PrimaryButton
            icon={Search}
            onClick={() => setActivePage("Research Business")}
          >
            Start Business Research
          </PrimaryButton>
        </div>

        <div className="hero-visual" aria-hidden="true">
          <div className="hero-visual-ring hero-ring-a"></div>
          <div className="hero-visual-ring hero-ring-b"></div>
          <div className="hero-visual-ring hero-ring-c"></div>

          <div className="hero-visual-center">
            <Sparkles size={34} />
          </div>

          <div className="hero-orbit-dot orbit-dot-one"></div>
          <div className="hero-orbit-dot orbit-dot-two"></div>
          <div className="hero-orbit-dot orbit-dot-three"></div>
        </div>
      </GlassCard>

      <div className="dashboard-section-heading">
        <div>
          <h2>Recent Research</h2>
          <p>Your latest business analysis reports.</p>
        </div>

        <button
          className="text-button"
          onClick={() => setActivePage("Reports")}
        >
          View reports <ArrowUpRight size={15} />
        </button>
      </div>

      <GlassCard className="recent-card">
        {history.length === 0 ? (
          <EmptyState
            icon={Search}
            title="No research yet"
            description="Your analyzed businesses will appear here after your first research."
            action={
              <SecondaryButton
                icon={Plus}
                onClick={() => setActivePage("Research Business")}
              >
                Research a business
              </SecondaryButton>
            }
          />
        ) : (
          <div className="recent-list">
            {history.slice(0, 5).map((item) => (
              <div className="recent-row" key={item.id}>
                <div className="recent-business-icon">
                  <BriefcaseBusiness size={19} />
                </div>

                <div className="recent-business-info">
                  <strong>{item.businessName}</strong>
                  <span>{item.website}</span>
                </div>

                <div className="recent-opportunities">
                  {item.verifiedOpportunities} verified opportunities
                </div>

                <div className="recent-date">
                  {item.date}
                </div>

                <StatusPill status="success" />
              </div>
            ))}
          </div>
        )}
      </GlassCard>
    </div>
  );
}

/* =========================================================
   BUSINESS RESEARCH
========================================================= */

function ResearchBusiness({
  onResearchComplete,
  token,
}) {
  const [businessName, setBusinessName] = useState("");
  const [website, setWebsite] = useState("");
  const [description, setDescription] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [researchResult, setResearchResult] = useState(null);

  async function handleResearch(event) {
    event.preventDefault();

    setLoading(true);
    setError("");
    setResearchResult(null);

    try {
      const result = await analyzeBusiness(
        {
          business_name: businessName.trim(),
          website: website.trim(),
          description: description.trim(),
        },
        token
      );

      if (!result || result.success === false) {
        throw new Error(
          result?.error || "Business research could not be completed."
        );
      }

      setResearchResult(result);

      onResearchComplete({
        businessName: businessName.trim(),
        website: website.trim(),
        result,
      });
    } catch (err) {
      setError(
        err.message || "Something went wrong during business research."
      );
    } finally {
      setLoading(false);
    }
  }

  const report = researchResult?.data || researchResult;
  const findings = report?.findings || [];
  const score = report?.lead_score;

  return (
    <div className="page-content">
      <SectionHeading
        eyebrow="RESEARCH ENGINE"
        title="Research a Business"
        description="Provide a business website and let ProspectPilot investigate its public website information."
      />

      <div className="research-layout">
        <div className="research-main">
          <GlassCard className="research-form-card">
            <div className="card-heading">
              <div>
                <h2>Business Information</h2>
                <p>Enter the details of the business you want to analyze.</p>
              </div>

              <IconTile icon={Globe} color="teal" />
            </div>

            <form onSubmit={handleResearch} className="research-form">
              <div className="form-field">
                <label htmlFor="businessName">Business Name</label>

                <input
                  id="businessName"
                  type="text"
                  required
                  maxLength={150}
                  value={businessName}
                  onChange={(event) => setBusinessName(event.target.value)}
                  placeholder="e.g. ABC Marketing Agency"
                />
              </div>

              <div className="form-field">
                <label htmlFor="website">Business Website</label>

                <div className="input-with-icon">
                  <Globe size={17} />

                  <input
                    id="website"
                    type="url"
                    required
                    value={website}
                    onChange={(event) => setWebsite(event.target.value)}
                    placeholder="https://example.com"
                  />
                </div>
              </div>

              <div className="form-field">
                <label htmlFor="description">Business Description</label>

                <textarea
                  id="description"
                  required
                  maxLength={1500}
                  rows={5}
                  value={description}
                  onChange={(event) => setDescription(event.target.value)}
                  placeholder="Describe what this business does, its industry and its services..."
                />

                <span className="field-hint">
                  Provide useful context so the research has a clearer business description.
                </span>
              </div>

              {error && (
                <div className="error-message">
                  <AlertCircle size={19} />
                  <span>{error}</span>
                </div>
              )}

              <PrimaryButton
                type="submit"
                disabled={loading}
                icon={loading ? RefreshCw : Search}
              >
                {loading ? "Analyzing website..." : "Analyze Business"}
              </PrimaryButton>
            </form>
          </GlassCard>

          <div className="research-notice">
            <ShieldCheck size={19} />

            <p>
              ProspectPilot uses supplied website information.
              Findings should be reviewed before using them in sales outreach.
            </p>
          </div>
        </div>

        <div className="research-side">
          <GlassCard className="research-info-card">
            <div className="info-card-icon">
              <Sparkles size={23} />
            </div>

            <h3>What ProspectPilot investigates</h3>

            <div className="investigation-list">
              <div>
                <CheckCircle2 size={17} />
                <span>Website content and business information</span>
              </div>

              <div>
                <CheckCircle2 size={17} />
                <span>Potential website improvement opportunities</span>
              </div>

              <div>
                <CheckCircle2 size={17} />
                <span>Evidence quotes and source pages</span>
              </div>

              <div>
                <CheckCircle2 size={17} />
                <span>Personalized outreach draft</span>
              </div>
            </div>
          </GlassCard>

          <GlassCard className="research-info-card">
            <div className="info-card-icon info-icon-blue">
              <ShieldCheck size={23} />
            </div>

            <h3>Evidence first</h3>

            <p>
              A website quote is not automatically proof of a weakness.
              ProspectPilot uses conservative verification so unsupported
              claims are not treated as verified opportunities.
            </p>
          </GlassCard>
        </div>
      </div>

      {report && (
        <div className="report-results">
          <div className="results-heading">
            <div>
              <p className="eyebrow">RESEARCH COMPLETED</p>
              <h2>Business Research Report</h2>
            </div>

            <StatusPill
              status={
                findings.length > 0 &&
                findings.every(
                  (finding) =>
                    finding.verified === true &&
                    finding.status === "supported"
                )
                  ? "verified"
                  : "insufficient_evidence"
              }
            />
          </div>

          <GlassCard className="report-summary">
            <div className="report-summary-top">
              <div>
                <span className="report-label">BUSINESS SUMMARY</span>
                <h3>{businessName}</h3>
              </div>

              <div className="report-score">
                <span>Lead Score</span>

                <strong>
                  {score?.scored
                    ? `${score.score}/100`
                    : "Not scored"}
                </strong>
              </div>
            </div>

            <p>
              {report.business_summary ||
                "No business summary was returned."}
            </p>

            {score?.message && (
              <div className="score-explanation">
                <ShieldCheck size={17} />
                {score.message}
              </div>
            )}
          </GlassCard>

          <GlassCard className="findings-card">
            <div className="card-heading">
              <div>
                <h2>Research Findings</h2>
                <p>
                  {findings.length} findings returned by the research engine.
                </p>
              </div>

              <IconTile icon={Target} color="blue" />
            </div>

            {findings.length === 0 ? (
              <EmptyState
                icon={Search}
                title="No findings returned"
                description="The research engine did not identify any findings from the supplied website data."
              />
            ) : (
              <div className="findings-list">
                {findings.map((finding, index) => (
                  <div className="finding-item" key={index}>
                    <div className="finding-top">
                      <div className="finding-number">
                        {String(index + 1).padStart(2, "0")}
                      </div>

                      <div className="finding-title-area">
                        <h3>
                          {finding.title ||
  finding.opportunity ||
  (finding.finding_type === "strength"
    ? "Business Strength"
    : "Website Opportunity")}
                        </h3>

                        <div className="finding-meta">
                          <span>
                            Type: {finding.finding_type || "Unknown"}
                          </span>

                          <StatusPill status={finding.status} />
                        </div>
                      </div>

                      {finding.verified && (
                        <div className="verified-label">
                          <CheckCircle2 size={16} />
                          Verified
                        </div>
                      )}
                    </div>

                    {finding.reasoning && (
                      <p className="finding-reasoning">
                        {finding.reasoning}
                      </p>
                    )}

                    {finding.evidence_quote && (
                      <div className="evidence-box">
                        <span>WEBSITE EVIDENCE</span>
                        <p>“{finding.evidence_quote}”</p>
                      </div>
                    )}

                    {finding.source_url && (
                      <a
                        href={finding.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="source-link"
                      >
                        View source page <ExternalLink size={14} />
                      </a>
                    )}

                    {finding.recommendation && (
                      <div className="recommendation-box">
                        <strong>Recommendation</strong>
                        <p>{finding.recommendation}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </GlassCard>

          <GlassCard className="outreach-card">
            <div className="card-heading">
              <div>
                <h2>Outreach Draft</h2>
                <p>Review the generated message before using it.</p>
              </div>

              <IconTile icon={FileText} color="purple" />
            </div>

            {report.outreach?.success && report.outreach?.draft ? (
              <pre className="outreach-content">
                {report.outreach.draft}
              </pre>
            ) : (
              <p className="muted-text">
                {report.outreach?.message ||
                  "No outreach draft is available for this report."}
              </p>
            )}
          </GlassCard>
        </div>
      )}
    </div>
  );
}

/* =========================================================
   LEADS PAGE
========================================================= */

function LeadsPage({ history }) {
  return (
    <div className="page-content">
      <SectionHeading
        eyebrow="PROSPECT MANAGEMENT"
        title="Research Leads"
        description="Review businesses that have been analyzed in this session."
      />

      <GlassCard className="table-card">
        <div className="table-toolbar">
          <div>
            <h2>Business Directory</h2>
            <p>{history.length} businesses in this session</p>
          </div>

          <div className="table-actions">
            <button className="secondary-button" disabled>
              <Filter size={16} /> Filter
            </button>
          </div>
        </div>

        {history.length === 0 ? (
          <EmptyState
            icon={Users}
            title="No leads available"
            description="Analyze a business first. Its research details will appear here during this session."
          />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Business</th>
                  <th>Website</th>
                  <th>Verified Opportunities</th>
                  <th>Research Date</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {history.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <strong>{item.businessName}</strong>
                    </td>

                    <td>
                      <a
                        href={item.website}
                        target="_blank"
                        rel="noreferrer"
                        className="table-link"
                      >
                        {item.website}
                        <ExternalLink size={13} />
                      </a>
                    </td>

                    <td>{item.verifiedOpportunities}</td>
                    <td>{item.date}</td>
                    <td>
                      <StatusPill status="success" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </GlassCard>
    </div>
  );
}

/* =========================================================
   REPORTS PAGE
========================================================= */

function ReportsPage({ history, onDeleteReport, deletingReportId }) {
  const [selectedReportId, setSelectedReportId] = useState(null);

  const selectedReport = history.find(
    (item) => item.id === selectedReportId
  );

  const report = selectedReport?.report;
  const findings = report?.findings || [];
  const score = report?.lead_score;

  async function copyOutreach() {
    const outreach = report?.outreach;

    if (!outreach?.success || !outreach?.draft) return;

    try {
      await navigator.clipboard.writeText(outreach.draft);
      alert("Outreach draft copied successfully.");
    } catch (error) {
      console.error("Failed to copy outreach draft:", error);
      alert("Could not copy the outreach draft.");
    }
  }

  return (
    <div className="page-content">
      <SectionHeading
        eyebrow="RESEARCH LIBRARY"
        title="Reports"
        description="Access and review your saved business research reports."
      />

      <div className="report-overview-grid">
        <GlassCard className="report-overview-card">
          <IconTile icon={FileText} color="purple" />
          <span>Total Reports</span>
          <strong>{history.length}</strong>
        </GlassCard>

        <GlassCard className="report-overview-card">
          <IconTile icon={Target} color="teal" />
          <span>Verified Opportunities</span>
          <strong>
            {history.reduce(
              (sum, item) =>
                sum + (item.verifiedOpportunities || 0),
              0
            )}
          </strong>
        </GlassCard>
      </div>

      <GlassCard className="table-card">
        <div className="table-toolbar">
          <div>
            <h2>Generated Reports</h2>
            <p>{history.length} saved research reports.</p>
          </div>
        </div>

        {history.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="No reports generated"
            description="Complete a business analysis to see its report here."
          />
        ) : (
          <div className="report-list">
            {history.map((item) => (
              <div className="report-row" key={item.id}>
                <div className="report-file-icon">
                  <FileText size={20} />
                </div>

                <div className="report-row-info">
                  <strong>{item.businessName}</strong>
                  <span>
                    {item.website} · {item.date}
                  </span>
                </div>

                <div className="report-row-count">
                  {item.verifiedOpportunities || 0} verified opportunities
                </div>

                <div
                  className="report-row-actions"
                  style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}
                >
                  <button
                    className="secondary-button"
                    onClick={() => setSelectedReportId(item.id)}
                  >
                    <Eye size={16} />
                    View Report
                  </button>

                  <button
                    className="secondary-button"
                    onClick={() => onDeleteReport(item.id, item.businessName)}
                    disabled={deletingReportId === item.id}
                    title="Delete this report"
                  >
                    <Trash2 size={16} />
                    {deletingReportId === item.id ? "Deleting..." : "Delete"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </GlassCard>

      {selectedReport && (
        <div className="report-results">
          <div className="results-heading">
            <div>
              <p className="eyebrow">SAVED RESEARCH REPORT</p>
              <h2>{selectedReport.businessName}</h2>
              <p>{selectedReport.website}</p>
            </div>

            <StatusPill
              status={
                findings.length > 0 &&
                findings.every(
                  (finding) =>
                    finding.verified === true &&
                    finding.status === "supported"
                )
                  ? "verified"
                  : "insufficient_evidence"
              }
            />

            <div className="report-export-actions">
              <SecondaryButton
                icon={FileText}
                onClick={() => {
                  try {
                    exportResearchReport(selectedReport);
                  } catch (error) {
                    alert(error.message);
                  }
                }}
              >
                Download PDF
              </SecondaryButton>

              <SecondaryButton
                icon={Trash2}
                onClick={() =>
                  onDeleteReport(
                    selectedReport.id,
                    selectedReport.businessName
                  )
                }
              >
                Delete Report
              </SecondaryButton>

              <SecondaryButton
                icon={X}
                onClick={() => setSelectedReportId(null)}
              >
                Close Report
              </SecondaryButton>
            </div>
          </div>

          <GlassCard className="report-summary">
            <div className="report-summary-top">
              <div>
                <span className="report-label">BUSINESS SUMMARY</span>
                <h3>{selectedReport.businessName}</h3>
              </div>

              <div className="report-score">
                <span>Lead Score</span>
                <strong>
                  {score?.scored
                    ? `${score.score}/100`
                    : "Not scored"}
                </strong>
              </div>
            </div>

            <p>
              {report?.business_summary ||
                "No business summary available."}
            </p>

            {score?.message && (
              <div className="score-explanation">
                <ShieldCheck size={17} />
                {score.message}
              </div>
            )}
          </GlassCard>

          <GlassCard className="findings-card">
            <div className="card-heading">
              <div>
                <h2>Research Findings</h2>
                <p>{findings.length} findings in this report.</p>
              </div>

              <IconTile icon={Target} color="blue" />
            </div>

            {findings.length === 0 ? (
              <EmptyState
                icon={Search}
                title="No findings available"
                description="This report contains no research findings."
              />
            ) : (
              <div className="findings-list">
                {findings.map((finding, index) => (
                  <div className="finding-item" key={index}>
                    <div className="finding-top">
                      <div className="finding-number">
                        {String(index + 1).padStart(2, "0")}
                      </div>

                      <div className="finding-title-area">
                        <h3>
                          {finding.title ||
                            finding.opportunity ||
                            (finding.finding_type === "strength"
                              ? "Business Strength"
                              : "Website Opportunity")}
                        </h3>

                        <div className="finding-meta">
                          <span>
                            Type: {finding.finding_type || "Unknown"}
                          </span>

                          <StatusPill status={finding.status} />
                        </div>
                      </div>

                      {finding.verified && (
                        <div className="verified-label">
                          <CheckCircle2 size={16} />
                          Verified
                        </div>
                      )}
                    </div>

                    {finding.reasoning && (
                      <p className="finding-reasoning">
                        {finding.reasoning}
                      </p>
                    )}

                    {finding.evidence_quote && (
                      <div className="evidence-box">
                        <span>WEBSITE EVIDENCE</span>
                        <p>“{finding.evidence_quote}”</p>
                      </div>
                    )}

                    {finding.source_url && (
                      <a
                        href={finding.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="source-link"
                      >
                        View source page
                        <ExternalLink size={14} />
                      </a>
                    )}

                    {finding.recommendation && (
                      <div className="recommendation-box">
                        <strong>Recommendation</strong>
                        <p>{finding.recommendation}</p>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </GlassCard>

          <GlassCard className="outreach-card">
            <div className="card-heading">
              <div>
                <h2>Outreach Draft</h2>
                <p>Review before using this message.</p>
              </div>

              <SecondaryButton
                icon={Copy}
                onClick={copyOutreach}
              >
                Copy Draft
              </SecondaryButton>
            </div>

            {report?.outreach?.success && report?.outreach?.draft ? (
              <pre className="outreach-content">
                {report.outreach.draft}
              </pre>
            ) : (
              <p className="muted-text">
                {report?.outreach?.message ||
                  "No outreach draft available."}
              </p>
            )}
          </GlassCard>
        </div>
      )}

      <div className="report-disclaimer">
        <AlertCircle size={17} />
        Reports are stored in the application database.
        Reports remain available after browser refresh.
      </div>
    </div>
  );
}

/* =========================================================
   SETTINGS PAGE
========================================================= */

function SettingsPage() {
  return (
    <div className="page-content">
      <SectionHeading
        eyebrow="WORKSPACE PREFERENCES"
        title="Settings"
        description="Workspace information and application status."
      />

      <div className="settings-grid">
        <GlassCard className="settings-card">
          <div className="settings-card-heading">
            <IconTile icon={BriefcaseBusiness} color="teal" />
            <div>
              <h2>Workspace</h2>
              <p>General application information.</p>
            </div>
          </div>

          <div className="settings-detail">
            <span>Product</span>
            <strong>ProspectPilot</strong>
          </div>

          <div className="settings-detail">
            <span>Application</span>
            <strong>AI Sales Intelligence</strong>
          </div>

          <div className="settings-detail">
            <span>Research mode</span>
            <strong>Website analysis</strong>
          </div>
        </GlassCard>

        <GlassCard className="settings-card">
          <div className="settings-card-heading">
            <IconTile icon={ShieldCheck} color="blue" />
            <div>
              <h2>Research Principles</h2>
              <p>How research findings are handled.</p>
            </div>
          </div>

          <div className="settings-principle">
            <CheckCircle2 size={17} />
            Evidence-based findings
          </div>

          <div className="settings-principle">
            <CheckCircle2 size={17} />
            Conservative opportunity scoring
          </div>

          <div className="settings-principle">
            <CheckCircle2 size={17} />
            Human review before outreach
          </div>
        </GlassCard>
      </div>
    </div>
  );
}

/* =========================================================
   MAIN APPLICATION
========================================================= */

function App() {
  const [activePage, setActivePage] = useState("Dashboard");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const [deletingReportId, setDeletingReportId] = useState(null);

  const [token, setToken] = useState(
    () => sessionStorage.getItem("prospectpilot_token")
  );
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);

  function handleLogout() {
    sessionStorage.removeItem("prospectpilot_token");
    setToken(null);
    setUser(null);
    setHistory([]);
    setActivePage("Dashboard");
    setHistoryError("");
  }

  function handleAuthSuccess(authData) {
    const accessToken = authData?.access_token;

    if (!accessToken) {
      throw new Error("Authentication token was not returned.");
    }

    sessionStorage.setItem("prospectpilot_token", accessToken);
    setToken(accessToken);
    setUser(authData.user || null);
  }

  useEffect(() => {
    function handleUnauthorized() {
      handleLogout();
    }

    window.addEventListener(
      "prospectpilot:unauthorized",
      handleUnauthorized
    );

    return () => {
      window.removeEventListener(
        "prospectpilot:unauthorized",
        handleUnauthorized
      );
    };
  }, []);

  useEffect(() => {
    let cancelled = false;

    async function verifySession() {
      if (!token) {
        setAuthLoading(false);
        return;
      }

      try {
        const result = await getCurrentUser(token);

        if (cancelled) return;

        setUser(result.user || result);
      } catch (error) {
        if (!cancelled) {
          sessionStorage.removeItem("prospectpilot_token");
          setToken(null);
          setUser(null);
        }
      } finally {
        if (!cancelled) setAuthLoading(false);
      }
    }

    verifySession();

    return () => {
      cancelled = true;
    };
  }, [token]);

  useEffect(() => {
    if (!token || !user) return;

    let cancelled = false;

    async function loadHistory() {
      try {
        setHistoryLoading(true);
        setHistoryError("");

        const reports = await getReports(token);

        if (cancelled) return;

        const formattedReports = reports.map((item) => {
          const findings = item.findings || [];

          const verifiedOpportunities = findings.filter(
            (finding) =>
              finding.verified === true &&
              finding.status === "supported" &&
              finding.finding_type === "opportunity"
          ).length;

          const report = {
            report_id: item.id,
            business_name: item.business_name,
            website: item.website,
            description: item.description || "",
            business_summary: item.business_summary || "",
            findings,
            lead_score: item.lead_score,
            outreach: item.outreach,
            pages_researched: item.pages_researched,
          };

          return {
            id: item.id,
            businessName: item.business_name,
            website: item.website,
            date: item.created_at
              ? new Date(item.created_at).toLocaleDateString()
              : "Unknown date",
            createdAt: item.created_at,
            verifiedOpportunities,
            report,
          };
        });

        setHistory(formattedReports);
      } catch (error) {
        if (!cancelled) {
          console.error("History loading failed:", error);
          setHistoryError(error.message);
        }
      } finally {
        if (!cancelled) setHistoryLoading(false);
      }
    }

    loadHistory();

    return () => {
      cancelled = true;
    };
  }, [token, user]);

  async function handleDeleteReport(reportId, businessName) {
    const confirmed = window.confirm(
      `Delete the research report for "${businessName}"? This action cannot be undone.`
    );

    if (!confirmed) return;

    try {
      setDeletingReportId(reportId);
      await deleteReport(reportId, token);

      setHistory((previous) =>
        previous.filter((item) => item.id !== reportId)
      );
    } catch (error) {
      console.error("Report deletion failed:", error);
      alert(error.message || "Could not delete this report.");
    } finally {
      setDeletingReportId(null);
    }
  }

  function handleResearchComplete({
    businessName,
    website,
    result,
  }) {
    const report = result?.data || result;
    const findings = report?.findings || [];

    const verifiedOpportunities = findings.filter(
      (finding) =>
        finding.verified === true &&
        finding.status === "supported" &&
        finding.finding_type === "opportunity"
    ).length;

    const entry = {
      id: report.report_id,
      businessName,
      website,
      date: new Date().toLocaleDateString(),
      createdAt: new Date().toISOString(),
      verifiedOpportunities,
      report,
    };

    setHistory((previous) => [
      entry,
      ...previous.filter((item) => item.id !== entry.id),
    ]);
  }

  function renderPage() {
    switch (activePage) {
      case "Dashboard":
        return (
          <Dashboard
            history={history}
            setActivePage={setActivePage}
          />
        );

      case "Research Business":
        return (
          <ResearchBusiness
            onResearchComplete={handleResearchComplete}
            token={token}
          />
        );

      case "Leads":
        return <LeadsPage history={history} />;

      case "Reports":
        return (
          <ReportsPage
            history={history}
            onDeleteReport={handleDeleteReport}
            deletingReportId={deletingReportId}
          />
        );

      case "Settings":
        return <SettingsPage />;

      default:
        return (
          <Dashboard
            history={history}
            setActivePage={setActivePage}
          />
        );
    }
  }

  if (authLoading) {
    return (
      <div className="app-shell">
        <div className="page-content">
          <p className="muted-text">Verifying your account...</p>
        </div>
      </div>
    );
  }

  if (!token || !user) {
    return <AuthPage onAuthSuccess={handleAuthSuccess} />;
  }

  return (
    <div className="app-shell">
      <DigitalEnvironment />

      <Sidebar
        activePage={activePage}
        setActivePage={setActivePage}
        mobileMenu={mobileMenu}
        setMobileMenu={setMobileMenu}
      />

      <main className="main-area">
        <Topbar
          activePage={activePage}
          setMobileMenu={setMobileMenu}
          user={user}
          onLogout={handleLogout}
        />

        {historyError && (
          <div className="error-message" style={{ margin: "0 24px" }}>
            <AlertCircle size={19} />
            <span>Could not load saved reports: {historyError}</span>
          </div>
        )}

        {historyLoading ? (
          <div className="page-content">
            <p className="muted-text">Loading saved reports...</p>
          </div>
        ) : (
          renderPage()
        )}

        <footer className="app-footer">
          <div>
            <Sparkles size={15} />
            ProspectPilot
          </div>

          <span>
            AI-assisted research · Human-reviewed decisions
          </span>
        </footer>
      </main>
    </div>
  );
}

export default App;