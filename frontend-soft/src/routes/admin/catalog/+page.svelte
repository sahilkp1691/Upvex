<script>
	import { get, post, patch } from '$lib/api.js';
	import { pushToast } from '$lib/stores.js';

	let categories = $state([]);
	let topics = $state([]);
	let contracts = $state([]);
	let loading = $state(true);
	let showNewTopic = $state(false);
	let newTopic = $state({ name: '', description: '', category_id: '' });
	let form = $state({ persona_text: '', structural_template: '', constraints_text: '' });
	let saving = $state(false);
	let viewingVersion = $state(null);
	let section = $state('modules');

	$effect(() => {
		load();
	});

	async function load() {
		try {
			const [cats, tops, cons] = await Promise.all([
				get('/admin/categories'),
				get('/admin/topics?scope=platform'),
				get('/admin/contracts')
			]);
			categories = cats;
			topics = tops;
			contracts = cons;
			if (!newTopic.category_id && categories.length) newTopic.category_id = categories[0].id;
			const active = contracts.find((c) => c.is_active);
			if (active) {
				form = {
					persona_text: active.persona_text,
					structural_template: active.structural_template,
					constraints_text: active.constraints_text
				};
			}
		} finally {
			loading = false;
		}
	}

	async function createTopic() {
		try {
			await post('/admin/topics', { ...newTopic, is_active: true });
			pushToast('Topic created', newTopic.name);
			showNewTopic = false;
			newTopic = { name: '', description: '', category_id: categories[0]?.id ?? '' };
			await load();
		} catch (err) {
			pushToast('Create failed', err.message, 'error');
		}
	}

	async function toggleTopic(topic) {
		try {
			await patch(`/admin/topics/${topic.id}`, {
				category_id: topic.category_id,
				name: topic.name,
				description: topic.description,
				is_active: !topic.is_active
			});
			await load();
		} catch (err) {
			pushToast('Update failed', err.message, 'error');
		}
	}

	async function saveContract() {
		saving = true;
		try {
			const res = await post('/admin/contracts', form);
			pushToast(`Contract v${res.version} activated`, '');
			await load();
		} catch (err) {
			pushToast('Save failed', err.message, 'error');
		} finally {
			saving = false;
		}
	}

	let active = $derived(contracts.find((c) => c.is_active));
</script>

<svelte:head><title>Platform catalog — Upvex Console</title></svelte:head>

<header class="head">
	<p class="eyebrow">Console</p>
	<h1>Platform catalog</h1>
	<p class="muted">
		Shared modules tenants can clone, plus the generation contract that shapes AI lessons.
	</p>
</header>

<nav class="tabs">
	<button class:active={section === 'modules'} onclick={() => (section = 'modules')}>Modules</button>
	<button class:active={section === 'contract'} onclick={() => (section = 'contract')}
		>Generation contract</button
	>
</nav>

{#if loading}
	<p class="faint">Loading...</p>
{:else if section === 'modules'}
	<div class="toolbar">
		<h2>Template topics</h2>
		<button class="btn btn-primary" onclick={() => (showNewTopic = !showNewTopic)}>
			{showNewTopic ? 'Cancel' : 'New topic'}
		</button>
	</div>

	{#if showNewTopic}
		<div class="card form">
			<label class="label" for="t-cat">Category</label>
			<select id="t-cat" class="input" bind:value={newTopic.category_id}>
				{#each categories as c (c.id)}
					<option value={c.id}>{c.name}</option>
				{/each}
			</select>
			<label class="label" for="t-name">Name</label>
			<input id="t-name" class="input" bind:value={newTopic.name} />
			<label class="label" for="t-desc">Description</label>
			<textarea id="t-desc" class="input" bind:value={newTopic.description}></textarea>
			<button class="btn btn-primary save" disabled={!newTopic.name.trim()} onclick={createTopic}>
				Create
			</button>
		</div>
	{/if}

	<div class="topic-list">
		{#each topics as topic (topic.id)}
			<div class="card topic-row">
				<div class="t-info">
					<span class="t-name">{topic.name}</span>
					<span class="muted t-desc">{topic.description}</span>
					<span class="faint t-meta">{topic.concept_count} concepts</span>
				</div>
				<div class="t-actions">
					<span class="tag {topic.is_active ? 'tag-up' : 'tag-dim'}">
						{topic.is_active ? 'Active' : 'Inactive'}
					</span>
					<a class="btn" href={`/admin/graph/${topic.id}`}>Edit graph</a>
					<button class="btn" onclick={() => toggleTopic(topic)}>
						{topic.is_active ? 'Deactivate' : 'Activate'}
					</button>
				</div>
			</div>
		{/each}
	</div>
{:else}
	<div class="head-row">
		<div>
			<h2>Generation contract</h2>
			<p class="muted">Global lesson/quiz generation rules. Saving creates a new active version.</p>
		</div>
		{#if active}<span class="tag tag-up">Active: v{active.version}</span>{/if}
	</div>

	<div class="card form">
		<label class="label" for="c-persona">Persona</label>
		<textarea id="c-persona" class="input tall" bind:value={form.persona_text}></textarea>
		<label class="label" for="c-template">Structural template</label>
		<textarea id="c-template" class="input tall" bind:value={form.structural_template}></textarea>
		<label class="label" for="c-constraints">Constraints</label>
		<textarea id="c-constraints" class="input tall" bind:value={form.constraints_text}></textarea>
		<button
			class="btn btn-primary save"
			disabled={saving ||
				!form.persona_text.trim() ||
				!form.structural_template.trim() ||
				!form.constraints_text.trim()}
			onclick={saveContract}
		>
			{saving ? 'Saving...' : 'Save as new version'}
		</button>
	</div>

	<h3 class="history-h">Version history</h3>
	<div class="versions">
		{#each contracts as c (c.id)}
			<div class="card v-row">
				<div class="v-head">
					<span class="v-name">
						v{c.version}
						{#if c.is_active}<span class="tag tag-up">active</span>{/if}
					</span>
					<span class="faint">{new Date(c.created_at).toLocaleString()}</span>
					<button
						class="btn btn-sm"
						onclick={() => (viewingVersion = viewingVersion === c.version ? null : c.version)}
					>
						{viewingVersion === c.version ? 'Hide' : 'View'}
					</button>
				</div>
				{#if viewingVersion === c.version}
					<div class="v-body">
						<p class="muted pre">{c.persona_text}</p>
					</div>
				{/if}
			</div>
		{/each}
	</div>
{/if}

<style>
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
	}

	.tabs button {
		padding: 8px 14px;
		border-radius: var(--radius-sm);
		border: none;
		background: transparent;
		color: var(--text-dim);
		font-weight: 600;
		cursor: pointer;
	}

	.tabs button.active {
		background: var(--accent-soft);
		color: var(--accent);
	}

	.toolbar {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin-bottom: 16px;
	}

	.toolbar h2,
	.head-row h2 {
		margin: 0 0 4px;
	}

	.card {
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
		background: var(--bg-elevated);
		padding: 16px 18px;
	}

	.form {
		margin-bottom: 20px;
	}

	.form .label {
		margin-top: 12px;
		display: block;
	}

	.save {
		margin-top: 16px;
	}

	.topic-list {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}

	.topic-row {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 20px;
	}

	.t-info {
		display: flex;
		flex-direction: column;
		gap: 3px;
	}

	.t-name {
		font-weight: 650;
		font-size: 16px;
	}

	.t-desc {
		font-size: 14px;
	}

	.t-meta {
		font-size: 12.5px;
	}

	.t-actions {
		display: flex;
		align-items: center;
		gap: 10px;
		flex-shrink: 0;
	}

	.head-row {
		display: flex;
		justify-content: space-between;
		align-items: flex-start;
		gap: 20px;
		margin-bottom: 16px;
	}

	.tall {
		min-height: 100px;
		font-size: 13.5px;
	}

	.history-h {
		margin-top: 28px;
	}

	.versions {
		display: flex;
		flex-direction: column;
		gap: 10px;
	}

	.v-head {
		display: flex;
		align-items: center;
		gap: 14px;
	}

	.v-name {
		font-weight: 650;
		display: flex;
		gap: 8px;
		align-items: center;
		flex: 1;
	}

	.v-body {
		margin-top: 12px;
		border-top: 1px solid var(--border);
		padding-top: 10px;
	}

	.pre {
		white-space: pre-wrap;
		font-size: 13px;
	}
</style>
