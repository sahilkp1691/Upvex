/** Post-login routing for platform admins, org managers, and learners. */

function isOrgManager(user) {
	const role = user?.membership?.role;
	return role === 'owner' || role === 'manager';
}

/**
 * Where to send a user after auth succeeds.
 * Platform admins → console/learning chooser.
 * Org managers → team-admin/learning chooser.
 * Learners → topics or onboarding.
 */
export function postLoginPath(user) {
	if (!user) return '/auth';
	if (user.is_admin) return '/gateway';
	if (isOrgManager(user)) return '/org/gateway';
	return user.onboarded ? '/topics' : '/onboarding';
}

/** Learning-app entry for an already-authenticated user. */
export function learningAppPath(user) {
	if (!user) return '/auth';
	return user.onboarded ? '/topics' : '/onboarding';
}

export function isOrgManagerUser(user) {
	return isOrgManager(user);
}
