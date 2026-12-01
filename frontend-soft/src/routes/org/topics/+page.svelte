<script>
	import { goto } from '$app/navigation';
	import { get, post } from '$lib/api.js';
	import { currentUser, userLoaded, pushToast } from '$lib/stores.js';

	let orgId = $state(null);
	let orgTopics = $state([]);
	let catalog = $state([]);
	let sourceId = $state('');
	let cloneName = $state('');
	let loading = $state(true);
	let cloning = $state(false);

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
			orgId = mine.organization.id;
			const [topics, cat] = await Promise.all([
				get(`/orgs/${orgId}/topics`),
				get('/catalog')
			]);
			orgTopics = topics;
			catalog = cat;
			const platform = cat.flatMap((c) => c.topics.filter((t) => !t.is_company_topic));
			if (platform.length && !sourceId) sourceId = platform[0].id;
		} catch (err) {
			pushToast('Failed to load topics', err.message, 'error');
		} finally {
			loading = false;
		}
	}

	let platformTopics = $derived(
		catalog.flatMap((c) => c.topics.filter((t) => !t.is_company_topic))
	);

	async function cloneTopic() {
		if (!sourceId || !orgId) return;
		cloning = true;
		try {
			const res = await post(`/orgs/${orgId}/topics/clone`, {
				source_topic_id: sourceId,
				name: cloneName.trim() || null
			});
			pushToast('Topic cloned', res.name, 'success');
			cloneName = '';
			orgTopics = await get(`/orgs/${orgId}/topics`);
		} catch (err) {
			pushToast('Clone failed', err.message, 'error');
		} finally {
			cloning = false;
		}
	}
</script>

<svelte:head><title>Company skill graphs — Upvex</title></svelte:head>

<div class="page">
	<div class="crumb"><a href="/org">Team</a> / Skill graphs</div>
	<div class="title-row">
		<div>
			<h1>Company skill graphs</h1>
			<p class="muted lead">
				Upload training materials to generate a course roadmap, or clone a platform topic and tune
				it. Learners see company topics in the catalog.
			</p>
		</div>
		<a class="btn btn-primary" href="/org/courses/new">Create from materials</a>
	</div>

	{#if loading}
		<p class="faint">Loading...</p>
	{:else}
		<section class="panel highlight">
			<h2>MVP: build a course from your docs</h2>
			<p class="muted">
				Upload PDF, Word, PowerPoint, or Excel. Agents extract the content and draft a prerequisite
				graph + diagnostic your team can take immediately.
			</p>
			<a class="btn btn-primary" href="/org/courses/new">Upload materials</a>
		</section>

		<section class="panel">
			<h2>Clone from platform</h2>
			<div class="row">
				<select class="input" bind:value={sourceId}>
					{#each platformTopics as t (t.id)}
						<option value={t.id}>{t.name} ({t.concept_count} concepts)</option>
					{/each}
				</select>
				<input class="input" placeholder="Optional custom name" bind:value={cloneName} />
				<button class="btn btn-primary" disabled={cloning || !sourceId} onclick={cloneTopic}>
					{cloning ? 'Cloning...' : 'Clone topic'}
				</button>
			</div>
		</section>

		<section class="panel">
			<h2>Your topics</h2>
			{#if orgTopics.length === 0}
				<p class="muted">No company topics yet.</p>
			{:else}
				<ul class="list">
					{#each orgTopics as t (t.id)}
						<li>
							<div>
								<strong>{t.name}</strong>
								<span class="muted"> · {t.concept_count} concepts</span>
							</div>
							<a class="btn btn-sm" href={`/org/graph/${t.id}`}>Edit graph</a>
						</li>
					{/each}
				</ul>
			{/if}
		</section>
	{/if}
</div>

<style>
	.crumb {
		font-size: 13px;
		color: var(--text-faint);
		margin-bottom: 8px;
	}

	.title-row {
		display: flex;
		justify-content: space-between;
		gap: 16px;
		align-items: flex-start;
		flex-wrap: wrap;
		margin-bottom: 20px;
	}

	.lead {
		max-width: 640px;
		margin-bottom: 0;
	}

	.highlight {
		border-color: color-mix(in srgb, var(--up) 40%, var(--border));
		background: color-mix(in srgb, var(--up-soft) 55%, var(--bg-elevated));
	}

	.highlight .btn {
		margin-top: 12px;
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

	.list {
		list-style: none;
		padding: 0;
		margin: 0;
	}

	.list li {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 12px;
		padding: 12px 0;
		border-bottom: 1px solid var(--border);
	}
</style>
