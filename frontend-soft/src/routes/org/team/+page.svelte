<script>
	import { goto } from '$app/navigation';
	import { get, post, downloadAuthenticated } from '$lib/api.js';
	import { currentUser, userLoaded, pushToast } from '$lib/stores.js';

	let orgId = $state(null);
	let dash = $state(null);
	let inviteEmail = $state('');
	let inviteRole = $state('learner');
	let loading = $state(true);
	let inviting = $state(false);
	let lastInvite = $state(null);

	$effect(() => {
		if (!$userLoaded) return;
		if (!$currentUser) {
			goto('/auth');
			return;
		}
		bootstrap();
	});

	async function bootstrap() {
		loading = true;
		try {
			const mine = await get('/orgs/mine');
			if (!mine.organization) {
				goto('/org');
				return;
			}
			const role = mine.membership?.role;
			if (role !== 'owner' && role !== 'manager' && !$currentUser.is_admin) {
				pushToast('Manager access required', '', 'error');
				goto('/org');
				return;
			}
			orgId = mine.organization.id;
			dash = await get(`/orgs/${orgId}/dashboard`);
		} catch (err) {
			pushToast('Dashboard failed', err.message, 'error');
		} finally {
			loading = false;
		}
	}

	async function sendInvite() {
		if (!inviteEmail.trim() || !orgId) return;
		inviting = true;
		try {
			lastInvite = await post(`/orgs/${orgId}/invites`, {
				email: inviteEmail.trim(),
				role: inviteRole
			});
			pushToast('Invite created', lastInvite.email, 'success');
			inviteEmail = '';
		} catch (err) {
			pushToast('Invite failed', err.message, 'error');
		} finally {
			inviting = false;
		}
	}

	async function exportCsv() {
		try {
			await downloadAuthenticated(`/orgs/${orgId}/export.csv`, 'upvex-roster.csv');
		} catch (err) {
			pushToast('Export failed', err.message, 'error');
		}
	}

	let maxHeat = $derived(
		dash?.gap_heatmap?.length
			? Math.max(...dash.gap_heatmap.map((g) => g.learner_count))
			: 1
	);
</script>

<svelte:head><title>Manager dashboard — Upvex</title></svelte:head>

<div class="page">
	<div class="crumb"><a href="/org">Team</a> / Dashboard</div>
	<header class="head">
		<div>
			<h1>Manager dashboard</h1>
			<p class="muted">Roster, root-gap heatmap, and completion signals for your org.</p>
		</div>
		{#if dash?.manager_features}
			<button class="btn" onclick={exportCsv}>Export CSV</button>
		{/if}
	</header>

	{#if loading}
		<p class="faint">Loading...</p>
	{:else if dash}
		<section class="invite panel">
			<h2>Invite teammate</h2>
			<div class="row">
				<input class="input" type="email" placeholder="email@company.com" bind:value={inviteEmail} />
				<select class="input" bind:value={inviteRole}>
					<option value="learner">Learner</option>
					<option value="manager">Manager</option>
				</select>
				<button class="btn btn-primary" disabled={inviting} onclick={sendInvite}>
					{inviting ? 'Sending...' : 'Create invite'}
				</button>
			</div>
			{#if lastInvite}
				<p class="muted small">
					Share: <code>{lastInvite.accept_path}</code> (token auto-fills on join page)
				</p>
			{/if}
		</section>

		<section class="panel">
			<h2>Roster</h2>
			{#if dash.roster.length === 0}
				<p class="muted">No members yet.</p>
			{:else}
				<div class="table">
					<div class="tr head-row">
						<span>Name</span>
						<span>Role</span>
						<span>XP</span>
						<span>Streak</span>
						<span>Topics</span>
						<span>Last active</span>
					</div>
					{#each dash.roster as row (row.user_id)}
						<div class="tr">
							<span>
								<strong>{row.display_name}</strong>
								<span class="muted tiny">{row.email}</span>
							</span>
							<span>{row.role}</span>
							<span>{row.total_xp}</span>
							<span>{row.streak}</span>
							<span>
								{#each row.goals as g}
									<span class="pill"
										>{g.topic_name}
										{#if g.level_score != null}({Math.round(g.level_score)}){/if}</span
									>
								{:else}
									<span class="muted">—</span>
								{/each}
							</span>
							<span class="muted">{row.last_active ? row.last_active.slice(0, 10) : '—'}</span>
						</div>
					{/each}
				</div>
			{/if}
		</section>

		{#if dash.manager_features}
			<section class="panel">
				<h2>Root-gap heatmap</h2>
				<p class="muted">Foundational concepts blocking the most learners.</p>
				{#if dash.gap_heatmap.length === 0}
					<p class="muted">No root gaps yet — have the team complete diagnostics.</p>
				{:else}
					<div class="heat">
						{#each dash.gap_heatmap as g (g.concept_node_id)}
							<div class="heat-row">
								<span class="heat-label">{g.title}</span>
								<div class="bar-track">
									<div
										class="bar"
										style="width: {(g.learner_count / maxHeat) * 100}%"
									></div>
								</div>
								<span class="heat-count">{g.learner_count}</span>
							</div>
						{/each}
					</div>
				{/if}
			</section>

			<section class="panel">
				<h2>Concept completions</h2>
				{#if dash.concept_stats.length === 0}
					<p class="muted">No lesson completions yet.</p>
				{:else}
					<ul class="stats">
						{#each dash.concept_stats.slice(0, 12) as c (c.concept_node_id)}
							<li>
								<span>{c.title}</span>
								<span class="muted"
									>{c.completions} · avg quiz {c.avg_quiz_score ?? '—'}</span
								>
							</li>
						{/each}
					</ul>
				{/if}
			</section>
		{:else}
			<p class="muted">Upgrade to Business for gap heatmaps and CSV export.</p>
		{/if}
	{/if}
</div>

<style>
	.crumb {
		font-size: 13px;
		color: var(--text-faint);
		margin-bottom: 8px;
	}

	.head {
		display: flex;
		justify-content: space-between;
		gap: 12px;
		flex-wrap: wrap;
		margin-bottom: 20px;
	}

	.panel {
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		padding: 18px 20px;
		margin-bottom: 16px;
		background: var(--bg-elevated);
	}

	.panel h2 {
		font-size: 1.05rem;
		margin: 0 0 12px;
	}

	.row {
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
	}

	.row .input {
		flex: 1;
		min-width: 160px;
	}

	.small {
		font-size: 13px;
		margin-top: 10px;
	}

	.table {
		display: flex;
		flex-direction: column;
		gap: 2px;
	}

	.tr {
		display: grid;
		grid-template-columns: 1.6fr 0.7fr 0.5fr 0.5fr 1.4fr 0.8fr;
		gap: 8px;
		padding: 10px 4px;
		border-bottom: 1px solid var(--border);
		font-size: 13.5px;
		align-items: start;
	}

	.head-row {
		font-weight: 650;
		color: var(--text-dim);
		border-bottom: 1px solid var(--border);
	}

	.tiny {
		display: block;
		font-size: 12px;
	}

	.pill {
		display: inline-block;
		font-size: 12px;
		padding: 2px 8px;
		border-radius: 999px;
		background: var(--up-soft);
		color: var(--up);
		margin: 0 4px 4px 0;
	}

	.heat-row {
		display: grid;
		grid-template-columns: 1fr 2fr 40px;
		gap: 10px;
		align-items: center;
		margin-bottom: 8px;
	}

	.heat-label {
		font-size: 13.5px;
	}

	.bar-track {
		height: 10px;
		background: var(--bg-hover);
		border-radius: 999px;
		overflow: hidden;
	}

	.bar {
		height: 100%;
		background: linear-gradient(90deg, var(--accent-bright), var(--up));
		border-radius: 999px;
	}

	.heat-count {
		font-variant-numeric: tabular-nums;
		font-weight: 650;
		text-align: right;
	}

	.stats {
		list-style: none;
		padding: 0;
		margin: 0;
	}

	.stats li {
		display: flex;
		justify-content: space-between;
		gap: 12px;
		padding: 8px 0;
		border-bottom: 1px solid var(--border);
		font-size: 13.5px;
	}

	@media (max-width: 900px) {
		.tr {
			grid-template-columns: 1fr 1fr;
		}

		.head-row {
			display: none;
		}
	}
</style>
