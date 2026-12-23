export type ApiSuccess<T> = { data: T; meta: { request_id: string } };
export type ApiErrorBody = { error: { code: string; message: string; details?: unknown; request_id: string } };
