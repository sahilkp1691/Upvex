import { supabase } from './supabase.js';
import { browser } from '$app/environment';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const INVITE_KEY = 'upvex-invite-code';
const DEV_ADMIN_KEY = 'upvex-dev-admin';

export class ApiError extends Error {
	constructor(status, detail) {
		super(detail || `Request failed (${status})`);
		this.status = status;
	}
}

export function getStoredInviteCode() {
	if (!browser) return '';
	try {
		return localStorage.getItem(INVITE_KEY) || '';
	} catch {
		return '';
	}
}

export function setStoredInviteCode(code) {
	if (!browser) return;
	try {
		if (code) localStorage.setItem(INVITE_KEY, code.trim());
		else localStorage.removeItem(INVITE_KEY);
	} catch {
		/* ignore */
	}
}

export function isDevAdminSession() {
	if (!browser) return false;
	try {
		return sessionStorage.getItem(DEV_ADMIN_KEY) === '1';
	} catch {
		return false;
	}
}

export function setDevAdminSession(on) {
	if (!browser) return;
	try {
		if (on) sessionStorage.setItem(DEV_ADMIN_KEY, '1');
		else sessionStorage.removeItem(DEV_ADMIN_KEY);
	} catch {
		/* ignore */
	}
}

async function authHeaders() {
	const headers = {};
	if (supabase) {
		const { data } = await supabase.auth.getSession();
		const token = data?.session?.access_token;
		if (token) headers.Authorization = `Bearer ${token}`;
	}
	const invite = getStoredInviteCode();
	if (invite) headers['X-Invite-Code'] = invite;
	return headers;
}

/** Single fetch wrapper for the Upvex API. */
export async function api(path, { method = 'GET', body } = {}) {
	const headers = { ...(await authHeaders()) };
	if (body !== undefined) headers['Content-Type'] = 'application/json';
	let res;
	try {
		res = await fetch(`${API_URL}/api${path}`, {
			method,
			headers,
			body: body !== undefined ? JSON.stringify(body) : undefined
		});
	} catch {
		throw new ApiError(
			0,
			'Could not reach the server. Make sure the backend is running and try again.'
		);
	}
	if (!res.ok) {
		let detail = null;
		try {
			detail = (await res.json())?.detail;
		} catch {
			/* non-JSON error body */
		}
		throw new ApiError(res.status, typeof detail === 'string' ? detail : JSON.stringify(detail));
	}
	if (res.status === 204) return null;
	const text = await res.text();
	if (!text) return null;
	return JSON.parse(text);
}

export const get = (path) => api(path);
export const post = (path, body = {}) => api(path, { method: 'POST', body });
export const patch = (path, body = {}) => api(path, { method: 'PATCH', body });
export const del = (path) => api(path, { method: 'DELETE' });

/** Multipart upload (do not set Content-Type — browser sets boundary). */
export async function upload(path, formData) {
	const headers = { ...(await authHeaders()) };
	let res;
	try {
		res = await fetch(`${API_URL}/api${path}`, { method: 'POST', headers, body: formData });
	} catch {
		throw new ApiError(0, 'Could not reach the server. Make sure the backend is running and try again.');
	}
	if (!res.ok) {
		let detail = null;
		try {
			detail = (await res.json())?.detail;
		} catch {
			/* ignore */
		}
		throw new ApiError(res.status, typeof detail === 'string' ? detail : JSON.stringify(detail));
	}
	return res.json();
}

/** Download CSV (or other binary) with auth headers. */
export async function downloadAuthenticated(path, filename = 'export.csv') {
	const headers = await authHeaders();
	const res = await fetch(`${API_URL}/api${path}`, { headers });
	if (!res.ok) {
		let detail = 'Download failed';
		try {
			detail = (await res.json())?.detail || detail;
		} catch {
			/* ignore */
		}
		throw new ApiError(res.status, detail);
	}
	const blob = await res.blob();
	const url = URL.createObjectURL(blob);
	const a = document.createElement('a');
	a.href = url;
	a.download = filename;
	a.click();
	URL.revokeObjectURL(url);
}
