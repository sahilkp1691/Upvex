const KEY = 'upvex-marketing-auth';
const USER = 'admin';
const PASS = 'SahilUpvex@2026';

export function isMarketingAuthed() {
	if (typeof sessionStorage === 'undefined') return false;
	return sessionStorage.getItem(KEY) === '1';
}

export function marketingLogin(username, password) {
	const ok = username === USER && password === PASS;
	if (ok) sessionStorage.setItem(KEY, '1');
	return ok;
}

export function marketingLogout() {
	if (typeof sessionStorage === 'undefined') return;
	sessionStorage.removeItem(KEY);
}
