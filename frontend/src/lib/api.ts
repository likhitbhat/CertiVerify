const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || '/api/v1';

export class ApiError extends Error {
  status: number;
  data: unknown;
  constructor(status: number, message: string, data?: unknown) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };

  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    credentials: 'include',
    headers,
  });

  if (!response.ok) {
    let errorDetail = 'An error occurred';
    try {
      const errJson = await response.json();
      if (typeof errJson?.detail === 'string') {
        errorDetail = errJson.detail;
      } else if (Array.isArray(errJson?.detail)) {
        errorDetail = errJson.detail
          .map((d: { msg?: string }) => d.msg || JSON.stringify(d))
          .join('; ');
      } else {
        errorDetail = JSON.stringify(errJson);
      }
    } catch {
      errorDetail = response.statusText || `Request failed (${response.status})`;
    }
    throw new ApiError(response.status, errorDetail);
  }

  if (response.status === 204) {
    return null as T;
  }

  return response.json();
}

export async function downloadVerificationPdf(verificationId: string): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/reports/verification/${encodeURIComponent(verificationId)}/pdf`,
    {
      method: 'GET',
      credentials: 'include',
    }
  );
  if (!response.ok) {
    let detail = 'Unable to download verification PDF report.';
    try {
      const errJson = await response.json();
      if (errJson?.detail) detail = errJson.detail;
    } catch {
      // ignore parse failure
    }
    throw new ApiError(response.status, detail);
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `CertiVerify_Report_${verificationId}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

export function getCertificateQrUrl(certDbId: number): string {
  return `${API_BASE_URL}/certificates/${certDbId}/qr`;
}

export async function downloadCertificatePdf(
  certDbId: number,
  certificateUid: string
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/certificates/${certDbId}/pdf`,
    {
      method: 'GET',
      credentials: 'include',
    }
  );
  if (!response.ok) {
    let detail = 'Unable to download issued certificate PDF.';
    try {
      const errJson = await response.json();
      if (errJson?.detail) detail = errJson.detail;
    } catch {
      // ignore parse failure
    }
    throw new ApiError(response.status, detail);
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `Certificate_${certificateUid}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}
