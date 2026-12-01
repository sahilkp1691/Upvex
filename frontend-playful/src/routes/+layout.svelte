<script>
	import '../app.css';
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { get, isDevAdminSession, setDevAdminSession } from '$lib/api.js';
	import { supabase, authEnabled } from '$lib/supabase.js';
	import { currentUser, userLoaded, gamification, refreshGamification } from '$lib/stores.js';
	import Logo from '$lib/Logo.svelte';
	import ThemeToggle from '$lib/ThemeToggle.svelte';
	import Toasts from '$lib/Toasts.svelte';

	let { children } = $props();
	let path = $derived(page.url.pathname);

	async function loadUser() {
		try {
			if (authEnabled) {
				const { data } = await supabase.auth.getSession();
				if (!data?.session) {
					if (!isDevAdminSession()) {
						currentUser.set(null);
						gamification.set(null);
						return;
					}
				} else {
					setDevAdminSession(false);
				}
			}
			currentUser.set(await get('/me'));
			await refreshGamification(get);
		} catch {
			currentUser.set(null);
			gamification.set(null);
		}
	}

	$effect(() => {
		loadUser().finally(() => userLoaded.set(true));
		if (authEnabled) {
			const { data } = supabase.auth.onAuthStateChange(() => loadUser());
			return () => data.subscription.unsubscribe();
		}
	});

	async function signOut() {
		setDevAdminSession(false);
		if (authEnabled) await supabase.auth.signOut();
		currentUser.set(null);
		gamification.set(null);
		goto('/');
	}

	const navLinks = [
		{ href: '/topics', label: 'Learn' },
		{ href: '/leaderboard', label: 'Leaderboard' },
		{ href: '/profile', label: 'Profile' },
		{ href: '/org', label: 'Team' },
		{ href: '/preview', label: 'Sample' }
	];

	const marketingPaths = new Set(['/', '/solutions', '/pitch', '/contact']);
	let onLanding = $derived(marketingPaths.has(path));
	let ownsChrome = $derived(
		onLanding ||
			['/auth', '/onboarding', '/gateway'].includes(path) ||
			path === '/org/gateway' ||
			path.startsWith('/marketing') ||
			path.startsWith('/admin')
	);
	let isManager = $derived(
		$currentUser?.membership?.role === 'owner' || $currentUser?.membership?.role === 'manager'
	);

	let levelPct = $derived(
		$gamification && $gamification.xp_to_next_level != null
			? Math.min(
					100,
					Math.round(
						($gamification.xp_into_level /
							($gamification.xp_into_level + $gamification.xp_to_next_level || 1)) *
							100
					)
				)
			: 0
	);

	let streakWarning = $derived($gamification?.streak?.warning || null);
	let streakAtRisk = $derived($gamification?.streak?.status === 'at_risk');
	let streakJustBroken = $derived(Boolean($gamification?.streak?.just_broken));

	let streakBannerDismissed = $state(false);

	$effect(() => {
		// Re-show banner when warning text changes (new day / new break)
		streakWarning;
		streakBannerDismissed = false;
	});
</script>

<div class="shell mesh-bg">
	{#if !ownsChrome}
		<header>
			<a href={$currentUser ? '/topics' : '/'} class="brand"><Logo size={24} /></a>
			{#if $currentUser}
				<nav>
					{#each navLinks as l (l.href)}
						<a href={l.href} class:active={path.startsWith(l.href)}>{l.label}</a>
					{/each}
				</nav>
				<div class="user-area">
					{#if $gamification}
						<a
							href="/profile"
							class="hud"
							title={streakWarning || 'Your progress'}
						>
							<span
								class="hud-chip streak"
								class:active={$gamification.streak.current > 0}
								class:at-risk={streakAtRisk}
								class:broken={streakJustBroken}
							>
								<span class="flame" aria-hidden="true">&#9670;</span>
								{$gamification.streak.current}
								<span class="hud-label">streak</span>
							</span>
							<span class="hud-chip xp">
								{$gamification.total_xp.toLocaleString()}
								<span class="hud-label">XP</span>
							</span>
							<span class="hud-chip level">
								<span class="lvl">Lv {$gamification.level}</span>
								<span class="progress-bar thin level-bar">
									<span style="width: {levelPct}%"></span>
								</span>
							</span>
						</a>
					{/if}
					{#if isManager}
						<a class="btn btn-sm btn-primary" href="/org/courses/new">New course</a>
						{#if !$currentUser.is_admin}
							<a class="btn btn-sm" href="/org">Team admin</a>
						{/if}
					{/if}
					{#if $currentUser.is_admin}
						<a class="btn btn-sm" href="/admin/orgs">Console</a>
					{/if}
					<ThemeToggle />
					<span class="muted name">{$currentUser.display_name || $currentUser.email}</span>
					<button class="btn btn-sm" onclick={signOut}>Sign out</button>
				</div>
			{:else}
				<div class="user-area">
					<ThemeToggle />
				</div>
			{/if}
		</header>
		{#if $currentUser && streakWarning && !streakBannerDismissed}
			<div class="streak-banner" class:broken={streakJustBroken} class:at-risk={streakAtRisk}>
				<span class="sb-copy">{streakWarning}</span>
				{#if streakAtRisk}
					<a class="btn btn-sm btn-primary" href="/topics">Keep streak</a>
				{/if}
				<button class="btn btn-sm btn-ghost" onclick={() => (streakBannerDismissed = true)}
					>Dismiss</button
				>
			</div>
		{/if}
	{/if}
	<main>
		{@render children()}
	</main>
	<Toasts />
</div>

<style>
	.shell {
		min-height: 100vh;
		display: flex;
		flex-direction: column;
	}

	header {
		display: flex;
		align-items: center;
		gap: 20px;
		padding: 12px 24px;
		border-bottom: 3px solid var(--ink);
		background: color-mix(in srgb, var(--bg-elevated) 92%, transparent);
		backdrop-filter: blur(12px);
		position: sticky;
		top: 0;
		z-index: 50;
	}

	.brand:hover {
		text-decoration: none;
	}

	nav {
		display: flex;
		gap: 4px;
		flex: 1;
	}

	nav a {
		padding: 7px 14px;
		border-radius: 999px;
		color: var(--text-dim);
		font-weight: 600;
		font-size: 14.5px;
		border: 2px solid transparent;
	}

	nav a:hover {
		color: var(--text);
		background: var(--bg-hover);
		text-decoration: none;
	}

	nav a.active {
		color: var(--gold-fg);
		background: var(--gold-bright);
		border-color: var(--ink);
	}

	.user-area {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.hud {
		display: flex;
		align-items: center;
		gap: 8px;
		text-decoration: none;
		color: inherit;
	}

	.hud:hover {
		text-decoration: none;
	}

	.hud .flame {
		color: var(--warn);
		font-size: 10px;
		animation: streak-pulse 2s ease-in-out infinite;
	}

	.hud .streak.active .flame {
		animation: streak-pulse 1.2s ease-in-out infinite;
	}

	.hud .streak.at-risk {
		border-color: color-mix(in srgb, var(--warn) 55%, var(--border));
		background: var(--warn-soft);
		color: var(--warn);
	}

	.hud .streak.broken {
		border-color: color-mix(in srgb, var(--danger) 45%, var(--border));
		color: var(--danger);
	}

	.streak-banner {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 10px 14px;
		margin: 0 20px;
		padding: 10px 14px;
		border-radius: var(--radius-sm);
		border: 1px solid color-mix(in srgb, var(--warn) 45%, var(--border));
		background: var(--warn-soft);
		color: var(--text);
		font-size: 13.5px;
	}

	.streak-banner.broken {
		border-color: color-mix(in srgb, var(--danger) 40%, var(--border));
		background: var(--danger-soft);
	}

	.sb-copy {
		flex: 1;
		min-width: 200px;
		font-weight: 550;
	}

	.hud .lvl {
		font-variant-numeric: tabular-nums;
	}

	.level-bar {
		width: 48px;
		flex-shrink: 0;
	}

	.name {
		font-size: 13.5px;
	}

	main {
		flex: 1;
	}

	@media (max-width: 900px) {
		.hud .hud-chip.xp .hud-label,
		.hud .hud-chip.streak .hud-label {
			display: none;
		}

		.name {
			display: none;
		}

		nav a {
			padding: 7px 10px;
			font-size: 13.5px;
		}
	}
</style>
