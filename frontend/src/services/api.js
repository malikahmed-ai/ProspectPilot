
const configuredApiUrl = import.meta.env.VITE_API_URL?.trim();

if (import.meta.env.PROD && !configuredApiUrl) {
  throw new Error("VITE_API_URL must be configured for production builds.");
}

const API_URL = (
  configuredApiUrl || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

if (import.meta.env.PROD && !API_URL.startsWith("https://")) {
  throw new Error("Production API URL must use HTTPS.");
}

async function handleResponse(response) {
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : data.error || `Request failed (${response.status}).`;

    const error = new Error(message);
    error.status = response.status;

    if (response.status === 401) {
      window.dispatchEvent(
        new CustomEvent("prospectpilot:unauthorized")
      );
    }

    throw error;
  }

  return data;
}

function authHeaders(token) {
  if (!token) {
    throw new Error(
      "Your session has expired. Please sign in again."
    );
  }

  return {
    Authorization: `Bearer ${token}`,
  };
}

export async function register(credentials) {
  const response = await fetch(`${API_URL}/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(credentials),
  });

  return handleResponse(response);
}

export async function login(credentials) {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(credentials),
  });

  return handleResponse(response);
}

export async function getCurrentUser(token) {
  const response = await fetch(`${API_URL}/auth/me`, {
    headers: authHeaders(token),
  });

  return handleResponse(response);
}

export async function analyzeBusiness(businessData, token) {
  const response = await fetch(`${API_URL}/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token),
    },
    body: JSON.stringify(businessData),
  });

  const data = await handleResponse(response);

  if (!data.success) {
    throw new Error(
      data.error || "Business research failed."
    );
  }

  return data;
}

export async function getReports(token) {
  const response = await fetch(`${API_URL}/reports`, {
    headers: authHeaders(token),
  });

  const data = await handleResponse(response);

  return data.reports || [];
}

export async function getReportById(reportId, token) {
  if (!Number.isInteger(Number(reportId))) {
    throw new Error("Invalid report ID.");
  }

  const response = await fetch(
    `${API_URL}/reports/${reportId}`,
    {
      headers: authHeaders(token),
    }
  );

  const data = await handleResponse(response);

  return data.report;
}

export async function deleteReport(reportId, token) {
  if (
    !Number.isInteger(Number(reportId)) ||
    Number(reportId) <= 0
  ) {
    throw new Error("Invalid report ID.");
  }

  const response = await fetch(
    `${API_URL}/reports/${reportId}`,
    {
      method: "DELETE",
      headers: authHeaders(token),
    }
  );

  return handleResponse(response);
}
