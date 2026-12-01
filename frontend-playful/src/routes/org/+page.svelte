<script>
	import { goto } from '$app/navigation';
	import { get, post } from '$lib/api.js';
	import { currentUser, userLoaded, pushToast } from '$lib/stores.js';

	let orgData = $state(null);
	let loading = $state(true);
	let orgName = $state('');
	let creating = $state(false);
	let isManager = $derived(
		orgData?.membership?.role === 'owner' || orgData?.membership?.role === 'manager'
	);

	$effect(() => {
		if (!$userLoaded) return;
		if (!$currentUser) {
			goto('/auth');
			return;
		}
		load();
	});

	async function load() {
		loading = true;
		try {
			orgData = await get('/orgs/mine');
		} catch (err) {
			pushToast('Could not load organization', err.message, 'error');
		} finally {
			loading = false;
		}
	}

	async function createOrg() {
		if (!orgName.trim()) return;
		creating = true;
		try {
			await post('/orgs', { name: orgName.trim() });
			pushToast('Organization created', '', 'success');
			await load();
			currentUser.set(await get('/me'));
		} catch (err) {
			pushToast('Could not create org', err.message, 'error');
		} finally {
			creating = false;
		}
	}
</script>

<svelte:head><title>Team — Upvex</title></svelte:head>

<div class="page">
	{#if loading}
		<p class="faint">Loading...</p>
	{:else if !orgData?.organization}
		<section class="setup saas-panel">
			<p class="eyebrow">Team</p>
			<h1>Set up your team</h1>
			<p class="muted lead">
				Create an organization to invite learners, track root-gap heatmaps, and own a company skill
				graph.
			</p>
			<div class="row">
				<input class="input" placeholder="Company or team name" bind:value={orgName} />
				<button class="btn btn-primary" disabled={creating || !orgName.trim()} onclick={createOrg}>
					{creating ? 'Creating...' : 'Create organization'}
				</button>
			</div>
			<p class="muted small">
				Have an invite link? Open it from your email, or go to
				<a href="/org/join">/org/join</a> with your token.
			</p>
		</section>
	{:else}
		{@const org = orgData.organization}
		<header class="head">
			<div>
				<p class="eyebrow">Team</p>
				<h1>{org.name}</h1>
				<p class="muted">
					{org.plan_tier} · {org.seat_count ?? '—'}/{org.seat_limit} seats ·
					{org.subscription_status}
					{#if org.billing_locked}
						<span class="warn"> Billing locked</span>
					{/if}
				</p>
			</div>
		</header>

		<section class="links">
			<a class="card-link" href="/topics">
				<span class="k">Learn</span>
				<span class="t">Continue your roadmap</span>
				<span class="d">Pick up the next concept from your last diagnostic.</span>
			</a>
			<a class="card-link" href="/leaderboard">
				<span class="k">This week</span>
				<span class="t">Team leaderboard</span>
				<span class="d">XP earned inside this organization over the last 7 days.</span>
			</a>
			{#if isManager}
				<a class="card-link" href="/org/team">
					<span class="k">Manage</span>
					<span class="t">Gap heatmap and roster</span>
					<span class="d">See who is blocked, on which root concept, and invite seats.</span>
				</a>
				<a class="card-link" href="/org/topics">
					<span class="k">Graphs</span>
					<span class="t">Skill graphs</span>
					<span class="d">Clone platform topics or build a company graph from uploads.</span>
				</a>
				<a class="card-link" href="/org/billing">
					<span class="k">Billing</span>
					<span class="t">Plan and seats</span>
					<span class="d">Manage subscription, seat limits, and invoices.</span>
				</a>
			{/if}
		</section>
	{/if}
</div>

<style>
	.setup {
		max-width: 640px;
	}

	.setup h1 {
		margin-top: 0;
	}

	.lead {
		margin-bottom: 20px;
	}

	.row {
		display: flex;
		gap: 10px;
		flex-wrap: wrap;
		margin-bottom: 16px;
	}

	.row .input {
		flex: 1;
		min-width: 200px;
	}

	.small {
		font-size: 13.5px;
	}

	.head {
		margin-bottom: 28px;
	}

	.warn {
		color: var(--warn, #e0a040);
		font-weight: 650;
	}

	.links {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
		gap: 12px;
	}

	.card-link {
		display: flex;
		flex-direction: column;
		gap: 4px;
		padding: 18px 20px;
		border: 1px solid var(--border);
		border-radius: var(--radius);
		background: var(--bg-elevated);
		box-shadow: var(--shadow);
		text-decoration: none;
		color: inherit;
	}

	.card-link:hover {
		border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
		text-decoration: none;
	}

	.k {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--accent);
	}

	.t {
		font-family: var(--font-display);
		font-weight: 700;
		font-size: 1.05rem;
	}

	.d {
		color: var(--text-dim);
		font-size: 14px;
		line-height: 1.45;
	}
</style>
