<script>
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { currentUser, userLoaded, gamification } from '$lib/stores.js';
	import { learningAppPath } from '$lib/workspace.js';
	import { setDevAdminSession } from '$lib/api.js';
	import { supabase, authEnabled } from '$lib/supabase.js';
	import Logo from '$lib/Logo.svelte';
	import ThemeToggle from '$lib/ThemeToggle.svelte';

	let { children } = $props();

	$effect(() => {
		if ($userLoaded && (!$currentUser || !$currentUser.is_admin)) goto('/topics');
	});

	const links = [
		{ href: '/admin/orgs', label: 'Tenants' },
		{ href: '/admin/catalog', label: 'Platform catalog' },
		{ href: '/admin/inquiries', label: 'Inquiries' }
	];

	function isActive(link) {
		if (link.href === '/admin/orgs') {
			return page.url.pathname === '/admin' || page.url.pathname.startsWith('/admin/orgs');
		}
		return page.url.pathname.startsWith(link.href);
	}

	async function signOut() {
		setDevAdminSession(false);
		if (authEnabled) await supabase.auth.signOut();
		currentUser.set(null);
		gamification.set(null);
		goto('/');
	}
</script>

{#if $userLoaded && $currentUser?.is_admin}
	<div class="console">
		<header class="console-bar">
			<a href="/admin/orgs" class="brand">
				<Logo size={22} />
				<span class="badge">Console</span>
			</a>
			<nav>
				{#each links as l (l.href)}
					<a href={l.href} class:active={isActive(l)}>{l.label}</a>
				{/each}
			</nav>
			<div class="user-area">
				<a class="btn btn-sm" href={learningAppPath($currentUser)}>Learning app</a>
				<a class="btn btn-sm btn-ghost" href="/gateway">Switch</a>
				<ThemeToggle />
				<span class="muted name">{$currentUser.display_name || $currentUser.email}</span>
				<button class="btn btn-sm btn-ghost" onclick={signOut}>Sign out</button>
			</div>
		</header>
		<main class="console-main">
			{@render children()}
		</main>
	</div>
{/if}

<style>
	.console {
		min-height: 100vh;
		display: flex;
		flex-direction: column;
		background: var(--bg);
	}

	.console-bar {
		display: flex;
		align-items: center;
		gap: 18px;
		padding: 0 22px;
		height: var(--nav-h);
		border-bottom: 1px solid var(--border);
		background: var(--bg-elevated);
		position: sticky;
		top: 0;
		z-index: 50;
	}

	.brand {
		display: inline-flex;
		align-items: center;
		gap: 10px;
		text-decoration: none;
		flex-shrink: 0;
	}

	.brand:hover {
		text-decoration: none;
	}

	.badge {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--accent);
		background: var(--accent-soft);
		padding: 4px 8px;
		border-radius: 999px;
	}

	nav {
		display: flex;
		gap: 2px;
		flex: 1;
		overflow-x: auto;
	}

	nav a {
		padding: 7px 12px;
		border-radius: var(--radius-sm);
		color: var(--text-dim);
		font-weight: 600;
		font-size: 13.5px;
		white-space: nowrap;
	}

	nav a:hover {
		background: var(--bg-hover);
		color: var(--text);
		text-decoration: none;
	}

	nav a.active {
		background: var(--accent-soft);
		color: var(--accent-bright);
	}

	.user-area {
		display: flex;
		align-items: center;
		gap: 8px;
		flex-shrink: 0;
	}

	.name {
		font-size: 13.5px;
		font-weight: 600;
		max-width: 120px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.console-main {
		flex: 1;
		padding: 28px 28px 48px;
		max-width: 1180px;
		width: 100%;
		margin: 0 auto;
	}

	@media (max-width: 980px) {
		.name {
			display: none;
		}

		nav a {
			padding: 7px 9px;
			font-size: 12.5px;
		}
	}
</style>
