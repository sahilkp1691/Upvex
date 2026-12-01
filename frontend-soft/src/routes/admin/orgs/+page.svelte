<script>
	import { get } from '$lib/api.js';
	import { pushToast } from '$lib/stores.js';

	let data = $state(null);
	let loading = $state(true);

	function mrrPrefix(summary) {
		const code = (summary?.currency || 'gbp').toLowerCase();
		if (code === 'gbp') return '£';
		if (code === 'usd') return '$';
		return `${code.toUpperCase()} `;
	}

	$effect(() => {
		loadList();
	});

	async function loadList() {
		loading = true;
		try {
			data = await get('/admin/organizations');
		} catch (err) {
			pushToast('Failed to load orgs', err.message, 'error');
		} finally {
			loading = false;
		}
	}
</script>

<svelte:head><title>Tenants — Upvex Console</title></svelte:head>

{#if loading && !data}
	<p class="faint">Loading organizations...</p>
{:else if data}
	<header class="head">
		<div>
			<p class="eyebrow">Console</p>
			<h1>Tenants</h1>
			<p class="muted">Organizations on Upvex — plan, seats, and per-tenant learning activity.</p>
		</div>
	</header>

	<div class="stats">
		<div class="card stat">
			<span class="num">{data.summary.total_orgs}</span>
			<span class="label">Orgs</span>
		</div>
		<div class="card stat">
			<span class="num">{data.summary.active_subs}</span>
			<span class="label">Active subs</span>
		</div>
		<div class="card stat">
			<span class="num">{data.summary.trialing}</span>
			<span class="label">Trialing</span>
		</div>
		<div class="card stat">
			<span class="num">{data.summary.past_due}</span>
			<span class="label">Past due</span>
		</div>
		<div class="card stat">
			<span class="num">{mrrPrefix(data.summary)}{data.summary.estimated_mrr.toLocaleString()}</span>
			<span class="label">Est. MRR</span>
		</div>
		<div class="card stat">
			<span class="num">{data.summary.seats_used}</span>
			<span class="label">Seats used</span>
		</div>
	</div>

	<section class="list card">
		<h3>All organizations</h3>
		{#if data.organizations.length === 0}
			<p class="muted">No orgs yet. A customer creates one from the learning app Team page.</p>
		{:else}
			{#each data.organizations as org (org.id)}
				<a class="org-row" href={`/admin/orgs/${org.id}`}>
					<span class="org-name">{org.name}</span>
					<span class="muted meta"
						>{org.plan_tier} · {org.subscription_status} · {org.seat_count}/{org.seat_limit}</span
					>
				</a>
			{/each}
		{/if}
	</section>
{/if}

<style>
	.head {
		margin-bottom: 22px;
	}

	.head h1 {
		margin: 0 0 6px;
	}

	.stats {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(130px, 1fr));
		gap: 12px;
		margin-bottom: 18px;
	}

	.stat {
		padding: 14px 16px;
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.num {
		font-size: 1.4rem;
		font-weight: 750;
		font-variant-numeric: tabular-nums;
	}

	.label {
		font-size: 12px;
		color: var(--text-dim);
		font-weight: 600;
	}

	.card {
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		background: var(--bg-elevated);
		padding: 16px 18px;
	}

	.card h3 {
		margin: 0 0 12px;
		font-size: 1.05rem;
	}

	.org-row {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: 2px;
		width: 100%;
		text-align: left;
		padding: 12px 10px;
		border-radius: var(--radius-sm);
		color: inherit;
		text-decoration: none;
		margin-bottom: 4px;
	}

	.org-row:hover {
		background: var(--bg-hover);
		text-decoration: none;
	}

	.org-name {
		font-weight: 650;
	}

	.meta {
		font-size: 12.5px;
	}
</style>
