import { API_BASE_URL } from "@data/constants/env";
import { ApiError } from "@data/api/errors";

/** XMLHttpRequest, because it reports upload progress. */
export async function upload<T>(path: string, form: FormData, onProgress: (percent: number) => void, signal?: AbortSignal): Promise<T> {
  const token = (await (await fetch(`${API_BASE_URL}/auth/csrf`, { credentials: "include" })).json()).data.csrf_token as string;
  return new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_BASE_URL}${path}`);
    xhr.withCredentials = true;
    xhr.setRequestHeader("X-CSRFToken", token);
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(Math.round((e.loaded / e.total) * 100));
    xhr.onload = () => {
      let body: { data?: T; error?: { message?: string; code?: string; details?: unknown } } | null = null;
      try { body = JSON.parse(xhr.responseText); } catch { /* not JSON */ }
      if (xhr.status < 300 && body?.data) resolve(body.data);
      else reject(new ApiError(body?.error?.message ?? (xhr.status === 413 ? "That file is too large." : "Upload failed."), body?.error?.code ?? "http_error", xhr.status, body?.error?.details));
    };
    xhr.onerror = () => reject(new ApiError("The connection dropped during the upload.", "network_error", 0));
    xhr.onabort = () => reject(new ApiError("Upload cancelled.", "cancelled", 0));
    signal?.addEventListener("abort", () => xhr.abort());
    xhr.send(form);
  });
}
