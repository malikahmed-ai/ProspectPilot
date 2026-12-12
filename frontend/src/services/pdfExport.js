
import { jsPDF } from "jspdf";

function cleanText(value) {
  if (value === null || value === undefined) {
    return "Not available";
  }

  return String(value);
}

export function exportResearchReport(item) {
  if (!item?.report) {
    throw new Error("Complete research report is unavailable.");
  }

  const report = item.report;
  const findings = Array.isArray(report.findings)
    ? report.findings
    : [];

  const score = report.lead_score;
  const pdf = new jsPDF({
    orientation: "portrait",
    unit: "mm",
    format: "a4",
  });

  const pageWidth = 210;
  const pageHeight = 297;
  const margin = 18;
  const contentWidth = pageWidth - margin * 2;

  let y = 20;

  function addPageIfNeeded(requiredHeight = 12) {
    if (y + requiredHeight > pageHeight - 18) {
      pdf.addPage();
      y = 20;
    }
  }

  function addText(
    value,
    {
      size = 10,
      bold = false,
      color = [55, 65, 81],
      gap = 4,
    } = {}
  ) {
    const text = cleanText(value);

    pdf.setFont("helvetica", bold ? "bold" : "normal");
    pdf.setFontSize(size);
    pdf.setTextColor(...color);

    const lines = pdf.splitTextToSize(text, contentWidth);
    const lineHeight = size * 0.45 + 1.5;
    const requiredHeight = lines.length * lineHeight + gap;

    addPageIfNeeded(requiredHeight);

    pdf.text(lines, margin, y);
    y += requiredHeight;
  }

  function addSection(title) {
    addPageIfNeeded(18);

    y += 4;

    pdf.setFont("helvetica", "bold");
    pdf.setFontSize(13);
    pdf.setTextColor(20, 184, 166);

    pdf.text(title, margin, y);

    y += 8;

    pdf.setDrawColor(55, 65, 81);
    pdf.line(margin, y - 3, pageWidth - margin, y - 3);
  }

  // Cover heading
  pdf.setFont("helvetica", "bold");
  pdf.setFontSize(23);
  pdf.setTextColor(20, 184, 166);
  pdf.text("ProspectPilot", margin, y);

  y += 10;

  pdf.setFontSize(15);
  pdf.setTextColor(30, 41, 59);
  pdf.text("Business Research Report", margin, y);

  y += 12;

  addText(item.businessName, {
    size: 17,
    bold: true,
    color: [30, 41, 59],
    gap: 3,
  });

  addText(`Website: ${item.website}`);
  addText(`Research Date: ${item.date}`);
  addText(`Report Generated: ${new Date().toLocaleString()}`);

  // Business summary
  addSection("Business Summary");

  addText(report.business_summary);

  // Lead score
  addSection("Lead Score");

  addText(
    score?.scored
      ? `${score.score}/100 - ${score.label}`
      : "Not scored"
  , {
    size: 12,
    bold: true,
  });

  if (score?.message) {
    addText(score.message);
  }

  // Research findings
  addSection("Research Findings");

  if (findings.length === 0) {
    addText("No findings were returned.");
  }

  findings.forEach((finding, index) => {
    addPageIfNeeded(30);

    addText(
      `${index + 1}. ${
        finding.title ||
        finding.opportunity ||
        (finding.finding_type === "strength"
          ? "Business Strength"
          : "Website Opportunity")
      }`,
      {
        size: 11,
        bold: true,
        color: [30, 41, 59],
      }
    );

    addText(
      `Type: ${finding.finding_type || "Unknown"} | Status: ${
        finding.status || "Unknown"
      } | Verified: ${finding.verified ? "Yes" : "No"}`
    );

    if (finding.reasoning) {
      addText(`Analysis: ${finding.reasoning}`);
    }

    if (finding.evidence_quote) {
      addText(`Evidence: "${finding.evidence_quote}"`, {
        color: [75, 85, 99],
      });
    }

    if (finding.source_url) {
      addText(`Source: ${finding.source_url}`, {
        size: 9,
      });
    }

    if (finding.recommendation) {
      addText(`Recommendation: ${finding.recommendation}`);
    }

    y += 3;
  });

  // Outreach
  addSection("Outreach Draft");

  if (report.outreach?.success) {
    const outreach = report.outreach.data;

    const outreachText =
      typeof outreach === "string"
        ? outreach
        : JSON.stringify(outreach, null, 2);

    addText(outreachText);
  } else {
    addText(
      report.outreach?.message ||
        "No outreach draft available."
    );
  }

  // Footer on every page
  const totalPages = pdf.internal.getNumberOfPages();

  for (let page = 1; page <= totalPages; page++) {
    pdf.setPage(page);

    pdf.setFont("helvetica", "normal");
    pdf.setFontSize(8);
    pdf.setTextColor(120, 130, 140);

    pdf.text(
      "ProspectPilot | AI-assisted research | Human review required",
      margin,
      pageHeight - 9
    );

    pdf.text(
      `Page ${page} of ${totalPages}`,
      pageWidth - margin,
      pageHeight - 9,
      { align: "right" }
    );
  }

  const safeName = cleanText(item.businessName)
    .replace(/[^a-z0-9-_]/gi, "_")
    .slice(0, 60);

  pdf.save(`ProspectPilot_${safeName}_Report.pdf`);
}
