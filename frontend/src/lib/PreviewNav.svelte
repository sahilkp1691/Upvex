<script>
	import { page } from '$app/state';

	let path = $derived(page.url.pathname);
</script>

<div class="sample-bar">
	<p>
		<span class="kicker">Sample</span>
		Northwind Analytics, six weeks after opening Apache Spark. These people are not live accounts.
	</p>
	<nav aria-label="Sample views">
		<a href="/preview" class:active={path === '/preview'}>Manager view</a>
		<a href="/preview/heatmap" class:active={path.startsWith('/preview/heatmap')}>Performance heatmap</a>
	</nav>
</div>

<style>
	.sample-bar {
		display: flex;
		justify-content: space-between;
		gap: 16px 24px;
		flex-wrap: wrap;
		align-items: center;
		margin-bottom: 22px;
		padding-bottom: 16px;
		border-bottom: 1px solid var(--border);
	}

	.sample-bar p {
		margin: 0;
		color: var(--text-dim);
		font-size: 14.5px;
		max-width: 68ch;
	}

	.kicker {
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		font-size: 11px;
		color: var(--accent);
		margin-right: 8px;
	}

	nav {
		display: flex;
		gap: 4px;
		flex-wrap: wrap;
	}

	nav a {
		padding: 7px 12px;
		border-radius: var(--radius-sm);
		color: var(--text-dim);
		font-weight: 650;
		font-size: 14px;
		text-decoration: none;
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
</style>
