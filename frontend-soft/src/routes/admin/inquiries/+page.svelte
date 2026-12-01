<script>
	import { get } from '$lib/api.js';
	import { pushToast } from '$lib/stores.js';

	let rows = $state([]);
	let loading = $state(true);

	$effect(() => {
		get('/admin/inquiries')
			.then((data) => (rows = data))
			.catch((err) => pushToast('Could not load inquiries', err.message, 'error'))
			.finally(() => (loading = false));
	});

	function when(iso) {
		if (!iso) return '';
		const date = new Date(iso);
		if (Number.isNaN(date.getTime())) return iso;
		return date.toLocaleString(undefined, {
			month: 'short',
			day: 'numeric',
			hour: 'numeric',
			minute: '2-digit'
		});
	}
</script>

<svelte:head><title>Inquiries — Upvex</title></svelte:head>

{#if loading}
	<p class="faint">Loading inquiries...</p>
{:else if rows.length === 0}
	<p class="muted">No contact-form messages yet.</p>
{:else}
	<div class="list">
		{#each rows as row (row.id)}
			<article>
				<header>
					<div>
						<strong>{row.name}</strong>
						<span class="muted">{row.company}</span>
					</div>
					<div class="meta">
						<span class="faint">{when(row.created_at)}</span>
						{#if row.team_size}<span class="tag tag-dim">{row.team_size}</span>{/if}
						<span class="tag" class:tag-up={row.emailed} class:tag-dim={!row.emailed}>
							{row.emailed ? 'Emailed' : 'Stored'}
						</span>
					</div>
				</header>
				<a href="mailto:{row.email}">{row.email}</a>
				<p>{row.message}</p>
			</article>
		{/each}
	</div>
{/if}

<style>
	.list {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}

	article {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: var(--radius);
		padding: 16px 18px 8px;
	}

	header {
		display: flex;
		justify-content: space-between;
		gap: 16px;
		align-items: baseline;
		flex-wrap: wrap;
	}

	header strong {
		font-family: var(--font-display);
		margin-right: 8px;
	}

	.meta {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	a {
		font-size: 14px;
	}

	p {
		margin: 10px 0 12px;
		white-space: pre-wrap;
	}
</style>
