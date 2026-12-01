<script>
	import { goto } from '$app/navigation';
	import { get, post } from '$lib/api.js';
	import { currentUser, userLoaded, pushToast, gamification } from '$lib/stores.js';

	let catalog = $state([]);
	let goals = $state([]);
	let loading = $state(true);
	let busyTopic = $state(null);

	$effect(() => {
		if (!$userLoaded) return;
		if (!$currentUser) {
			goto('/auth');
			return;
		}
		if (!$currentUser.onboarded) {
			goto('/onboarding');
			return;
		}
		load();
	});

	async function load() {
		try {
			[catalog, goals] = await Promise.all([get('/catalog'), get('/goals')]);
		} catch (err) {
			pushToast('Failed to load topics', err.message, 'error');
		} finally {
			loading = false;
		}
	}

	function goalFor(topicId) {
		return goals.find((g) => g.topic_id === topicId);
	}

	async function startTopic(topic) {
		busyTopic = topic.id;
		try {
			const goal = await post('/goals', { topic_id: topic.id });
			if (goal.status === 'diagnostic_pending') goto(`/diagnostic/${goal.id}`);
			else goto(`/roadmap/${goal.id}`);
		} catch (err) {
			pushToast('Could not start topic', err.message, 'error');
		} finally {
			busyTopic = null;
		}
	}
</script>

<svelte:head><title>Learn — Upvex</title></svelte:head>

<div class="page">
	<header class="hub-head">
		<div>
			<p class="eyebrow">Learn</p>
			<h1>Pick your next climb</h1>
			<p class="muted lead">
				Choose a topic and take a short diagnostic. Upvex maps what you already know before
				building your roadmap.
			</p>
		</div>
		{#if $gamification}
			<a href="/profile" class="momentum">
				{#if $gamification.streak.current > 0}
					<span class="m-chip streak">{$gamification.streak.current} day streak</span>
				{/if}
				<span class="m-chip level">Level {$gamification.level}</span>
				<span class="m-chip xp">{$gamification.total_xp.toLocaleString()} XP</span>
			</a>
		{/if}
	</header>

	{#if loading}
		<div class="skeleton-stack" aria-busy="true">
			<div class="skel skel-title"></div>
			<div class="skel skel-line"></div>
			<div class="topic-skels">
				<div class="skel skel-card"></div>
				<div class="skel skel-card"></div>
				<div class="skel skel-card"></div>
			</div>
		</div>
	{:else}
		{#each catalog as category (category.id)}
			<section>
				<h2 class="cat-name">{category.name}</h2>
				<p class="muted cat-desc">{category.description}</p>
				<div class="topics">
					{#each category.topics as topic (topic.id)}
						{@const goal = goalFor(topic.id)}
						<div class="topic-card">
							<div class="topic-head">
								<h3>{topic.name}</h3>
								<span class="tag tag-dim">{topic.concept_count} concepts</span>
								{#if topic.is_company_topic}
									<span class="tag tag-up">Company</span>
								{/if}
							</div>
							<p class="muted desc">{topic.description}</p>
							{#if goal && goal.status === 'active'}
								<div class="row">
									<span class="tag tag-up">Skill {Math.round(goal.level_score ?? 0)}</span>
									<span class="muted small">
										{goal.completed_concepts.length} concept{goal.completed_concepts.length === 1
											? ''
											: 's'} done
									</span>
								</div>
								<button class="btn btn-primary" onclick={() => goto(`/roadmap/${goal.id}`)}>
									Continue
								</button>
							{:else if goal && goal.status === 'diagnostic_pending'}
								<button class="btn btn-primary" onclick={() => goto(`/diagnostic/${goal.id}`)}>
									Resume diagnostic
								</button>
							{:else if !topic.diagnostic_ready}
								<div class="row">
									<span class="tag tag-warn">Coming soon</span>
									<span class="muted small"
										>{topic.diagnostic_message || 'Diagnostic bank still being prepared'}</span
									>
								</div>
								<button class="btn" disabled title={topic.diagnostic_message || 'Not ready'}>
									Not ready yet
								</button>
							{:else}
								<button
									class="btn btn-primary"
									disabled={busyTopic === topic.id}
									onclick={() => startTopic(topic)}
								>
									{busyTopic === topic.id ? 'Starting...' : 'Start'}
								</button>
							{/if}
						</div>
					{/each}
				</div>
			</section>
		{/each}
	{/if}
</div>

<style>
	.hub-head {
		display: flex;
		justify-content: space-between;
		align-items: flex-start;
		gap: 24px;
		flex-wrap: wrap;
		margin-bottom: 8px;
	}

	.lead {
		max-width: 520px;
		margin-bottom: 0;
	}

	.momentum {
		display: flex;
		flex-wrap: wrap;
		gap: 8px;
		align-items: center;
		text-decoration: none;
		padding-top: 6px;
	}

	.momentum:hover {
		text-decoration: none;
	}

	.m-chip {
		font-size: 12.5px;
		font-weight: 650;
		padding: 6px 12px;
		border-radius: 999px;
		border: 1px solid var(--border);
		background: var(--bg-elevated);
		color: var(--text);
	}

	.m-chip.streak {
		color: var(--warn);
		border-color: color-mix(in srgb, var(--warn) 35%, var(--border));
	}

	.m-chip.level {
		color: var(--up);
		border-color: color-mix(in srgb, var(--up) 35%, var(--border));
	}

	.m-chip.xp {
		color: var(--gold);
		border-color: color-mix(in srgb, var(--gold) 35%, var(--border));
	}

	.cat-name {
		margin-top: 34px;
		margin-bottom: 4px;
	}

	.cat-desc {
		margin-bottom: 0;
	}

	.topics {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
		gap: 16px;
		margin-top: 18px;
	}

	.topic-card {
		display: flex;
		flex-direction: column;
		gap: 10px;
		padding: 20px 20px 18px;
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: var(--radius);
		box-shadow: var(--shadow);
	}

	.topic-card:hover {
		border-color: color-mix(in srgb, var(--accent) 40%, var(--border));
	}

	.topic-head {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 12px;
	}

	.topic-head h3 {
		margin: 0;
		font-size: 1.15rem;
	}

	.desc {
		flex: 1;
		margin: 0;
		font-size: 14.5px;
	}

	.row {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.small {
		font-size: 13px;
	}

	.btn {
		align-self: flex-start;
		margin-top: 4px;
	}

	.skeleton-stack {
		display: flex;
		flex-direction: column;
		gap: 14px;
		margin-top: 28px;
	}

	.skel {
		border-radius: var(--radius-sm);
		background: linear-gradient(90deg, var(--bg-card), var(--bg-hover), var(--bg-card));
		background-size: 200% 100%;
		animation: skel 1.2s ease-in-out infinite;
	}

	.skel-title {
		height: 34px;
		width: 48%;
	}

	.skel-line {
		height: 14px;
		width: 70%;
	}

	.topic-skels {
		display: flex;
		flex-direction: column;
		gap: 12px;
		margin-top: 18px;
	}

	.skel-card {
		height: 110px;
		width: 100%;
		border-radius: var(--radius);
	}

	@keyframes skel {
		0% {
			background-position: 100% 0;
		}
		100% {
			background-position: -100% 0;
		}
	}
</style>
