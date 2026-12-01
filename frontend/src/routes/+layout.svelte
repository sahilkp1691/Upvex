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

	let ownsChrome = $derived(
		['/', '/contact', '/auth', '/onboarding', '/gateway'].includes(path) ||
			path === '/org/gateway' ||
			path.startsWith('/marketing') ||
			path.startsWith('/admin')
	);
	let atmospheric = $derived(path === '/' || path === '/contact');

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

	let isManager = $derived(
		$currentUser?.membership?.role === 'owner' || $currentUser?.membership?.role === 'manager'
	);
</script>

<div class="shell" class:mesh-bg={atmospheric}>
	{#if !ownsChrome}
		<header class="app-header">
			<a href={$currentUser ? '/topics' : '/'} class="brand"><Logo size={22} /></a>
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
							class="meter"
							title="{$gamification.streak.current} day streak, {$gamification.total_xp.toLocaleString()} XP, level {$gamification.level}"
						>
							<span class="meter-streak" class:hot={$gamification.streak.current > 0}>
								{$gamification.streak.current}d
							</span>
							<span class="meter-xp">{$gamification.total_xp.toLocaleString()} XP</span>
							<span class="meter-lvl">Lv {$gamification.level}</span>
							<span class="progress-bar thin level-bar" aria-hidden="true">
								<span style="width: {levelPct}%"></span>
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
					<button class="btn btn-sm btn-ghost" onclick={signOut}>Sign out</button>
				</div>
			{:else}
				<div class="user-area">
					<a href="/auth" class="btn btn-sm btn-primary">Sign in</a>
					<ThemeToggle />
				</div>
			{/if}
		</header>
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
		background: var(--bg);
	}

	.app-header {
		display: flex;
		align-items: center;
		gap: 20px;
		padding: 0 28px;
		height: var(--nav-h);
		border-bottom: 1px solid var(--border);
		background: var(--bg-elevated);
		position: sticky;
		top: 0;
		z-index: 50;
	}

	.brand:hover {
		text-decoration: none;
	}

	nav {
		display: flex;
		gap: 2px;
		flex: 1;
	}

	nav a {
		padding: 8px 14px;
		border-radius: var(--radius-sm);
		color: var(--text-dim);
		font-weight: 600;
		font-size: 14px;
		letter-spacing: -0.01em;
	}

	nav a:hover {
		color: var(--text);
		background: var(--bg-hover);
		text-decoration: none;
	}

	nav a.active {
		color: var(--accent);
		background: var(--accent-soft);
	}

	.user-area {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.meter {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		padding: 5px 10px 5px 8px;
		border-radius: 999px;
		border: 1px solid var(--border);
		background: var(--bg);
		color: var(--text);
		text-decoration: none;
		font-size: 12.5px;
		font-weight: 650;
		font-variant-numeric: tabular-nums;
	}

	.meter:hover {
		border-color: var(--border-strong);
		text-decoration: none;
	}

	.meter-streak {
		color: var(--text-faint);
		min-width: 1.6em;
	}

	.meter-streak.hot {
		color: var(--warn);
	}

	.meter-xp {
		color: var(--gold);
	}

	.meter-lvl {
		color: var(--text-dim);
	}

	.level-bar {
		width: 42px;
		flex-shrink: 0;
	}

	.name {
		font-size: 13.5px;
		font-weight: 600;
		max-width: 140px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	main {
		flex: 1;
	}

	@media (max-width: 980px) {
		.meter-xp,
		.name {
			display: none;
		}

		nav a {
			padding: 7px 10px;
			font-size: 13px;
		}
	}
</style>
