<script>
	import { page } from '$app/state';
	import { get, patch } from '$lib/api.js';
	import { pushToast } from '$lib/stores.js';

	let orgId = $derived(page.params.orgId);
	let detail = $state(null);
	let analytics = $state(null);
	let content = $state([]);
	let loading = $state(true);
	let saving = $state(false);
	let tab = $state('overview');

	let edit = $state({
		plan_tier: 'trial',
		seat_limit: 5,
		subscription_status: 'trialing',
		name: ''
	});

	$effect(() => {
		if (orgId) load();
	});

	async function load() {
		loading = true;
		try {
			const [d, a, c] = await Promise.all([
				get(`/admin/organizations/${orgId}`),
				get(`/admin/organizations/${orgId}/analytics`),
				get(`/admin/organizations/${orgId}/content`)
			]);
			detail = d;
			analytics = a;
			content = c;
			const o = d.organization;
			edit = {
				name: o.name,
				plan_tier: o.plan_tier,
				seat_limit: o.seat_limit,
				subscription_status: o.subscription_status
			};
		} catch (err) {
			pushToast('Failed to load org', err.message, 'error');
		} finally {
			loading = false;
		}
	}

	async function save() {
		saving = true;
		try {
			await patch(`/admin/organizations/${orgId}`, {
				name: edit.name,
				plan_tier: edit.plan_tier,
				seat_limit: Number(edit.seat_limit),
				subscription_status: edit.subscription_status
			});
			pushToast('Organization updated', '', 'success');
			await load();
		} catch (err) {
			pushToast('Update failed', err.message, 'error');
		} finally {
			saving = false;
		}
	}
</script>

<svelte:head>
	<title>{detail?.organization?.name || 'Tenant'} — Upvex Console</title>
</svelte:head>

<a class="back muted" href="/admin/orgs">All tenants</a>

{#if loading && !detail}
	<p class="faint">Loading...</p>
{:else if detail}
	<header class="head">
		<div>
			<p class="eyebrow">Tenant</p>
			<h1>{detail.organization.name}</h1>
			<p class="muted">
				{detail.organization.plan_tier} · {detail.organization.subscription_status} ·
				{detail.organization.seat_count}/{detail.organization.seat_limit} seats
				{#if detail.organization.stripe_customer_id}
					· Stripe {detail.organization.stripe_customer_id}
				{/if}
			</p>
		</div>
	</header>

	<nav class="tabs">
		<button class:active={tab === 'overview'} onclick={() => (tab = 'overview')}>Overview</button>
		<button class:active={tab === 'learning'} onclick={() => (tab = 'learning')}>Learning</button>
		<button class:active={tab === 'content'} onclick={() => (tab = 'content')}>Content</button>
		<button class:active={tab === 'billing'} onclick={() => (tab = 'billing')}>Plan & seats</button>
	</nav>

	{#if tab === 'overview'}
		<div class="grid">
			<section class="card">
				<h3>Members</h3>
				{#if detail.members.length === 0}
					<p class="muted small">No active members.</p>
				{:else}
					<ul class="rows">
						{#each detail.members as m (m.user_id)}
							<li>
								<strong>{m.display_name}</strong>
								<span class="muted">{m.email} · {m.role}</span>
							</li>
						{/each}
					</ul>
				{/if}
			</section>
			<section class="card">
				<h3>Company topics</h3>
				{#if detail.company_topics.length === 0}
					<p class="muted small">None yet — org managers clone platform modules or upload courses.</p>
				{:else}
					<ul class="rows">
						{#each detail.company_topics as t (t.id)}
							<li>
								<strong>{t.name}</strong>
								<a class="muted" href={`/admin/graph/${t.id}`}>Open graph</a>
							</li>
						{/each}
					</ul>
				{/if}
			</section>
			{#if analytics}
				<section class="card stats-card">
					<h3>Snapshot</h3>
					<div class="mini-stats">
						<div><span class="num">{analytics.member_count}</span><span class="label">Members</span></div>
						<div><span class="num">{analytics.total_goals}</span><span class="label">Goals</span></div>
						<div>
							<span class="num">{analytics.goals_by_status?.active ?? 0}</span>
							<span class="label">Active</span>
						</div>
						<div>
							<span class="num">{analytics.generated_content_by_status?.ready ?? 0}</span>
							<span class="label">Cached lessons</span>
						</div>
					</div>
				</section>
			{/if}
		</div>
	{:else if tab === 'learning' && analytics}
		<div class="grid">
			<section class="card">
				<h3>Common root gaps</h3>
				<p class="muted small">Active goals in this org sharing the same foundation gap.</p>
				{#if !analytics.common_root_gaps?.length}
					<p class="muted small">No active root gaps yet.</p>
				{:else}
					<ul class="rows">
						{#each analytics.common_root_gaps as g (g.concept_node_id)}
							<li>
								<strong>{g.title}</strong>
								<span class="muted">{g.user_count} learner{g.user_count === 1 ? '' : 's'}</span>
							</li>
						{/each}
					</ul>
				{/if}
			</section>
			<section class="card">
				<h3>Concept completions</h3>
				{#if !analytics.concept_stats?.length}
					<p class="muted small">No completions yet.</p>
				{:else}
					<ul class="rows">
						{#each analytics.concept_stats as c (c.concept_node_id)}
							<li>
								<strong>{c.title}</strong>
								<span class="muted"
									>{c.completions} done{#if c.avg_quiz_score != null}
										· avg {c.avg_quiz_score}{/if}</span
								>
							</li>
						{/each}
					</ul>
				{/if}
			</section>
		</div>
	{:else if tab === 'content'}
		<section class="card">
			<h3>Generated content</h3>
			<p class="muted small">Lessons/quizzes generated for this org’s topics.</p>
			{#if content.length === 0}
				<p class="muted small">Nothing generated yet.</p>
			{:else}
				<ul class="rows">
					{#each content as item (item.id)}
						<li>
							<strong>{item.concept_title || item.concept_node_id}</strong>
							<span class="muted"
								>{item.status} · contract v{item.generation_contract_version} · {new Date(
									item.created_at
								).toLocaleString()}</span
							>
						</li>
					{/each}
				</ul>
			{/if}
		</section>
	{:else if tab === 'billing'}
		<section class="card form">
			<label class="label" for="name">Name</label>
			<input id="name" class="input" bind:value={edit.name} />

			<label class="label" for="plan">Plan tier</label>
			<select id="plan" class="input" bind:value={edit.plan_tier}>
				<option value="trial">trial</option>
				<option value="team">team (£79)</option>
				<option value="business">business (£129)</option>
			</select>

			<label class="label" for="seats">Seat limit</label>
			<input id="seats" class="input" type="number" min="1" max="500" bind:value={edit.seat_limit} />

			<label class="label" for="status">Subscription status</label>
			<select id="status" class="input" bind:value={edit.subscription_status}>
				<option value="trialing">trialing</option>
				<option value="active">active</option>
				<option value="past_due">past_due (soft-lock generation)</option>
				<option value="canceled">canceled</option>
				<option value="incomplete">incomplete</option>
			</select>

			<button class="btn btn-primary" disabled={saving} onclick={save}>
				{saving ? 'Saving...' : 'Save changes'}
			</button>
		</section>
	{/if}
{/if}

<style>
	.back {
		display: inline-block;
		margin-bottom: 14px;
		font-size: 13.5px;
	}

	.head {
		margin-bottom: 18px;
	}

	.head h1 {
		margin: 0 0 6px;
	}

	.tabs {
		display: flex;
		gap: 4px;
		margin-bottom: 18px;
		flex-wrap: wrap;
	}

	.tabs button {
		padding: 8px 14px;
		border-radius: var(--radius-sm);
		border: 1px solid transparent;
		background: transparent;
		color: var(--text-dim);
		font-weight: 600;
		font-size: 13.5px;
		cursor: pointer;
	}

	.tabs button.active {
		background: var(--accent-soft);
		color: var(--accent);
	}

	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
		gap: 14px;
	}

	.card {
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		background: var(--bg-elevated);
		padding: 16px 18px;
	}

	.card h3 {
		margin: 0 0 10px;
		font-size: 1.05rem;
	}

	.rows {
		list-style: none;
		padding: 0;
		margin: 0;
	}

	.rows li {
		padding: 8px 0;
		border-bottom: 1px solid var(--border);
		display: flex;
		flex-direction: column;
		gap: 2px;
		font-size: 13.5px;
	}

	.small {
		font-size: 13px;
	}

	.mini-stats {
		display: grid;
		grid-template-columns: repeat(2, 1fr);
		gap: 12px;
	}

	.num {
		display: block;
		font-size: 1.35rem;
		font-weight: 750;
		font-variant-numeric: tabular-nums;
	}

	.label {
		font-size: 12px;
		color: var(--text-dim);
		font-weight: 600;
	}

	.form {
		max-width: 400px;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.form .label {
		margin-top: 8px;
	}

	.form .btn {
		margin-top: 14px;
		align-self: flex-start;
	}
</style>
