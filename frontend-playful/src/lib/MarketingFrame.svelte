<script>
	import { page } from '$app/state';
	import Logo from './Logo.svelte';
	import ThemeToggle from './ThemeToggle.svelte';

	let { children } = $props();

	let contactHref = $derived(page.url.pathname === '/' ? '#contact' : '/contact');
</script>

<div class="mkt">
	<header class="top">
		<div class="top-inner">
			<a href="/" class="brand" aria-label="Upvex home"><Logo size={26} /></a>
			<nav class="top-nav" aria-label="Marketing">
				<a href="/#how">Product</a>
				<a href="/#pricing">Pricing</a>
				<a href="/preview" class:active={page.url.pathname.startsWith('/preview')}>Sample team</a>
				<a href={contactHref} class:active={page.url.pathname === '/contact'}>Contact</a>
			</nav>
			<div class="top-actions">
				<ThemeToggle />
				<a href="/auth" class="btn btn-sm">Sign in</a>
				<a href="/auth" class="btn btn-sm btn-primary">Request access</a>
			</div>
		</div>
	</header>

	<div class="mkt-body">
		{@render children()}
	</div>

	<footer class="foot">
		<div class="foot-inner">
			<div class="foot-brand">
				<Logo size={22} />
				<p>Upward vector for any course you need to teach. Generate it from the requirement: a diagnostic, a prerequisite graph, and lessons from your own materials.</p>
			</div>
			<div>
				<p class="foot-label">Product</p>
				<a href="/#how">How it works</a>
				<a href="/#pricing">Pricing</a>
				<a href="/preview">Sample team</a>
				<a href="/auth">Request access</a>
			</div>
			<div>
				<p class="foot-label">Company</p>
				<a href="/contact">Contact</a>
				<a href="/auth">Sign in</a>
			</div>
		</div>
	</footer>
</div>

<style>
	.mkt {
		min-height: 100vh;
		display: flex;
		flex-direction: column;
	}

	.mkt-body {
		flex: 1;
	}

	.top {
		position: sticky;
		top: 0;
		z-index: 40;
		background: var(--bg-elevated);
		border-bottom: 1px solid var(--border);
	}

	.top-inner,
	.foot-inner {
		max-width: 1120px;
		margin: 0 auto;
		padding: 0 28px;
		width: 100%;
	}

	.top-inner {
		display: flex;
		align-items: center;
		gap: 28px;
		height: 64px;
	}

	.brand:hover {
		text-decoration: none;
	}

	.top-nav {
		display: flex;
		align-items: center;
		gap: 4px;
		flex: 1;
	}

	.top-nav a {
		color: var(--text-dim);
		font-weight: 600;
		font-size: 14px;
		padding: 8px 12px;
		border-radius: var(--radius-sm);
		text-decoration: none;
	}

	.top-nav a:hover,
	.top-nav a.active {
		color: var(--text);
		background: var(--bg-hover);
		text-decoration: none;
	}

	.top-actions {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.foot {
		border-top: 1px solid var(--border);
		padding: 40px 0 48px;
		margin-top: 12px;
	}

	.foot-inner {
		display: grid;
		grid-template-columns: 1.4fr 1fr 1fr;
		gap: 32px;
	}

	.foot-brand p {
		margin: 12px 0 0;
		max-width: 320px;
		color: var(--text-dim);
		font-size: 14px;
	}

	.foot-label {
		margin: 0 0 10px;
		font-size: 12px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--text-faint);
	}

	.foot a {
		display: block;
		color: var(--text-dim);
		font-weight: 600;
		font-size: 14px;
		padding: 4px 0;
		text-decoration: none;
	}

	.foot a:hover {
		color: var(--text);
	}

	@media (max-width: 760px) {
		.top-nav a:not(.active) {
			display: none;
		}

		.top-nav a.active {
			display: inline-flex;
		}

		.foot-inner {
			grid-template-columns: 1fr;
			gap: 22px;
		}
	}
</style>
