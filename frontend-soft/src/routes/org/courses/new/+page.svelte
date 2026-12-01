<script>
	import { goto, replaceState } from '$app/navigation';
	import { page } from '$app/state';
	import { get, post, upload } from '$lib/api.js';
	import { currentUser, userLoaded, pushToast } from '$lib/stores.js';

	let orgId = $state(null);
	let mode = $state('guide');
	let curation = $state(null);
	let draft = $state('');
	let busy = $state(false);

	let title = $state('');
	let description = $state('');
	let files = $state([]);
	let build = $state(null);
	let pollTimer = $state(null);

	const opener = {
		message:
			'What should this course teach, and who is it for? One or two sentences is enough. You do not need documents — a security lead, a commercial manager, and a supply-chain manager all start here.',
		question: 'What is the course about?',
		suggestions: [
			{ id: 's1', label: 'Phishing emails for automotive employees' },
			{ id: 's2', label: 'How our commercial team should set a target price' },
			{ id: 's3', label: 'Reorder decisions in Excel for supply-chain planners' }
		],
		concepts: [],
		outcomes: [],
		moments: [],
		ready: false,
		ready_reason: 'Name the course first.'
	};

	let guide = $derived(curation || opener);
	let building = $derived(
		build && ['pending', 'extracting', 'generating', 'ready', 'failed'].includes(build.status)
	);

	$effect(() => {
		if (!$userLoaded) return;
		if (!$currentUser) {
			goto('/auth');
			return;
		}
		bootstrap();
		return () => {
			if (pollTimer) clearInterval(pollTimer);
		};
	});

	async function bootstrap() {
		const mine = await get('/orgs/mine');
		if (!mine.organization) {
			goto('/org');
			return;
		}
		orgId = mine.organization.id;
		const draftId = page.url.searchParams.get('draft');
		if (!draftId) return;
		try {
			build = await get(`/orgs/${orgId}/courses/${draftId}`);
			curation = build.curation;
			if (building) poll();
		} catch (err) {
			pushToast('Could not reopen that draft', err.message, 'error');
		}
	}

	function onFiles(e) {
		files = Array.from(e.target.files || []);
	}

	async function guideTurn(body) {
		if (!orgId || busy) return;
		busy = true;
		try {
			const next = await post(`/orgs/${orgId}/courses/guide`, {
				build_id: build?.status === 'curating' ? build.id : undefined,
				...body
			});
			build = next;
			curation = next.curation;
			draft = '';
			if (!page.url.searchParams.get('draft')) {
				replaceState(`?draft=${next.id}`, {});
			}
		} catch (err) {
			pushToast('Could not continue', err.message, 'error');
		} finally {
			busy = false;
		}
	}

	function send(event) {
		event?.preventDefault();
		const text = draft.trim();
		if (!text) return;
		guideTurn({ message: text });
	}

	function useSuggestion(suggestion) {
		if (build?.status === 'curating') guideTurn({ suggestion_id: suggestion.id });
		else guideTurn({ message: suggestion.label });
	}

	function dropConcept(id) {
		guideTurn({ drop_concept_id: id });
	}

	async function buildCourse() {
		if (!orgId || !build?.id || busy) return;
		busy = true;
		try {
			build = await post(`/orgs/${orgId}/courses/${build.id}/build`, {});
			curation = build.curation || curation;
			pushToast('Building the course', 'The outline is becoming a skill graph.', 'success');
			poll();
		} catch (err) {
			pushToast('Could not build yet', err.message, 'error');
		} finally {
			busy = false;
		}
	}

	function poll() {
		if (pollTimer) clearInterval(pollTimer);
		pollTimer = setInterval(refreshBuild, 2500);
		refreshBuild();
	}

	async function refreshBuild() {
		if (!build?.id || !orgId) return;
		try {
			build = await get(`/orgs/${orgId}/courses/${build.id}`);
			if (build.status === 'ready' || build.status === 'failed') {
				if (pollTimer) clearInterval(pollTimer);
				pollTimer = null;
				if (build.status === 'ready') {
					pushToast('Course ready', 'The skill graph is live.', 'success');
				}
			}
		} catch {
			/* keep polling */
		}
	}

	async function submitFiles(event) {
		event.preventDefault();
		if (!orgId || !title.trim() || !files.length) return;
		busy = true;
		try {
			const fd = new FormData();
			fd.append('title', title.trim());
			fd.append('description', description.trim());
			for (const f of files) fd.append('files', f);
			build = await upload(`/orgs/${orgId}/courses`, fd);
			pushToast('Course build started', 'Reading your materials and drafting the graph.', 'success');
			poll();
		} catch (err) {
			pushToast('Upload failed', err.message, 'error');
		} finally {
			busy = false;
		}
	}
</script>

<svelte:head><title>Create course — Upvex</title></svelte:head>

<div class="page studio">
	<div class="crumb"><a href="/org/topics">Skill graphs</a> / New course</div>
	<h1>Create a course</h1>
	<p class="lead muted">
		Start from what the team must be able to do. A guide will ask one question at a time, suggest
		what is missing, and hold an outline you can edit before anything is generated. Files are
		optional.
	</p>

	{#if !building}
		<div class="modes" role="tablist">
			<button class:active={mode === 'guide'} type="button" onclick={() => (mode = 'guide')}>
				Shape it with a guide
			</button>
			<button class:active={mode === 'files'} type="button" onclick={() => (mode = 'files')}>
				I already have files
			</button>
		</div>
	{/if}

	{#if building}
		<section class="panel status">
			<h2>{build.title}</h2>
			<p class="status-line">
				Status: <span class="tag tag-up">{build.status}</span>
			</p>
			{#if build.status === 'pending' || build.status === 'extracting' || build.status === 'generating'}
				<p class="muted">Building the graph from the outline. This usually takes under a minute.</p>
				<div class="progress-bar"><span class="indeterminate"></span></div>
			{/if}
			{#if build.error}
				<p class="error">{build.error}</p>
			{/if}
			{#if build.materials?.length}
				<h3>Materials</h3>
				<ul class="files">
					{#each build.materials as m}
						<li>
							{m.filename}
							<span class="tag tag-dim">{m.extract_status}</span>
						</li>
					{/each}
				</ul>
			{/if}
			{#if build.status === 'ready' && build.topic_id}
				<div class="actions">
					<a class="btn btn-primary" href={`/org/graph/${build.topic_id}`}>Edit skill graph</a>
					<a class="btn" href="/topics">Open in Learn</a>
					<a class="btn" href="/org/topics">Back to topics</a>
				</div>
			{/if}
			{#if build.status === 'failed'}
				<button class="btn" type="button" onclick={() => (build = { ...build, status: 'curating' })}>
					Back to the outline
				</button>
			{/if}
		</section>
	{:else if mode === 'files'}
		<form class="panel" onsubmit={submitFiles}>
			<label class="label" for="title">Course title</label>
			<input id="title" class="input" bind:value={title} placeholder="Internal pricing standard" required />

			<label class="label" for="desc">What the files are for</label>
			<textarea
				id="desc"
				class="input"
				bind:value={description}
				rows="3"
				placeholder="Who this is for, and what the documents already decide."
			></textarea>

			<label class="label" for="files">Training materials</label>
			<input
				id="files"
				class="input file"
				type="file"
				multiple
				accept=".pdf,.docx,.pptx,.xlsx,.xls,.txt,.md,.csv"
				onchange={onFiles}
			/>
			{#if files.length}
				<ul class="files">
					{#each files as f}
						<li>{f.name} <span class="muted">({Math.round(f.size / 1024)} KB)</span></li>
					{/each}
				</ul>
			{/if}
			<p class="hint muted">PDF, DOCX, PPTX, XLSX, TXT, MD, CSV · max 15 files · 25 MB each</p>
			<button class="btn btn-primary" type="submit" disabled={busy || !title.trim() || !files.length}>
				{busy ? 'Uploading...' : 'Generate from these files'}
			</button>
		</form>
	{:else}
		<div class="split">
			<aside class="brief">
				<p class="eyebrow">The course so far</p>
				<section>
					<h2>Subject</h2>
					<p>{guide.subject || 'Not named yet.'}</p>
				</section>
				<section>
					<h2>Who takes it</h2>
					<p>{guide.audience || 'Not decided.'}</p>
				</section>
				<section>
					<h2>They must be able to</h2>
					{#if guide.outcomes?.length}
						<ul>
							{#each guide.outcomes as item}
								<li>{item}</li>
							{/each}
						</ul>
					{:else}
						<p>No outcomes yet.</p>
					{/if}
				</section>
				<section>
					<h2>Real situations</h2>
					{#if guide.moments?.length}
						<ul>
							{#each guide.moments as item}
								<li>{item}</li>
							{/each}
						</ul>
					{:else}
						<p>No situation yet.</p>
					{/if}
				</section>
				<section>
					<h2>Outline</h2>
					{#if guide.concepts?.some((c) => c.kept !== false)}
						<ol>
							{#each guide.concepts.filter((c) => c.kept !== false) as concept (concept.id)}
								<li>
									<div>
										<strong>{concept.title}</strong>
										<span>{concept.why || concept.objective}</span>
									</div>
									{#if build?.status === 'curating'}
										<button type="button" class="btn btn-sm btn-ghost" onclick={() => dropConcept(concept.id)}>
											Drop
										</button>
									{/if}
								</li>
							{/each}
						</ol>
					{:else}
						<p>The outline appears after the situation is clear.</p>
					{/if}
				</section>
			</aside>

			<section class="guide">
				<p class="eyebrow">{guide.question || 'Guide'}</p>
				<p class="agent">{guide.message}</p>
				{#if guide.suggestions?.length}
					<div class="chips">
						{#each guide.suggestions as suggestion (suggestion.id)}
							<button type="button" class="chip" disabled={busy} onclick={() => useSuggestion(suggestion)}>
								{suggestion.label}
							</button>
						{/each}
					</div>
				{/if}
				<form onsubmit={send}>
					<label class="label" for="reply">Your reply</label>
					<textarea
						id="reply"
						class="input"
						rows="3"
						bind:value={draft}
						placeholder="Answer in your own words, or correct the guide."
					></textarea>
					<div class="row">
						<button class="btn btn-primary" type="submit" disabled={busy || !draft.trim()}>
							{busy ? 'Thinking...' : 'Send'}
						</button>
						<button
							class="btn"
							type="button"
							disabled={busy || !guide.ready}
							onclick={buildCourse}
						>
							Build this course
						</button>
					</div>
					<p class="hint muted">{guide.ready_reason}</p>
				</form>
			</section>
		</div>
	{/if}
</div>

<style>
	.studio {
		max-width: 1080px;
	}

	.crumb {
		font-size: 13px;
		color: var(--text-faint);
		margin-bottom: 8px;
	}

	.lead {
		max-width: 68ch;
		margin-bottom: 20px;
	}

	.modes {
		display: flex;
		gap: 6px;
		margin-bottom: 18px;
		padding: 4px;
		width: fit-content;
		border: 1px solid var(--border);
		border-radius: var(--radius);
		background: var(--bg-elevated);
	}

	.modes button {
		border: 0;
		background: transparent;
		color: var(--text-dim);
		font: inherit;
		font-weight: 650;
		font-size: 14px;
		padding: 8px 12px;
		border-radius: var(--radius-sm);
		cursor: pointer;
	}

	.modes button.active {
		background: var(--accent-soft);
		color: var(--accent);
	}

	.split {
		display: grid;
		grid-template-columns: 0.9fr 1.1fr;
		gap: 16px;
		align-items: start;
	}

	.brief,
	.guide,
	.panel {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: calc(var(--radius) + 2px);
		box-shadow: var(--shadow);
		padding: 20px 22px;
	}

	.brief section {
		padding: 12px 0;
		border-top: 1px solid var(--border);
	}

	.brief h2,
	.brief p,
	.brief ul,
	.brief ol {
		margin: 0;
	}

	.brief h2 {
		font-size: 12px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--text-faint);
		margin-bottom: 6px;
	}

	.brief p,
	.brief li {
		color: var(--text-dim);
		font-size: 14.5px;
	}

	.brief ul,
	.brief ol {
		padding-left: 18px;
	}

	.brief li {
		margin: 8px 0;
	}

	.brief ol li {
		display: flex;
		justify-content: space-between;
		gap: 10px;
		align-items: flex-start;
	}

	.brief li span {
		display: block;
		color: var(--text-faint);
		font-size: 13px;
		margin-top: 2px;
	}

	.brief li strong {
		color: var(--text);
	}

	.agent {
		font-size: 17px;
		line-height: 1.5;
		margin: 0 0 14px;
	}

	.chips {
		display: flex;
		flex-direction: column;
		gap: 8px;
		margin-bottom: 16px;
	}

	.chip {
		text-align: left;
		border: 1px solid var(--border-strong);
		background: var(--bg);
		color: var(--text);
		border-radius: var(--radius-sm);
		padding: 10px 12px;
		font: inherit;
		font-size: 14.5px;
		cursor: pointer;
	}

	.chip:hover:not(:disabled) {
		border-color: var(--accent);
	}

	.row {
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
		margin-top: 12px;
	}

	.hint {
		margin: 8px 0 0;
	}

	.panel {
		display: flex;
		flex-direction: column;
		gap: 6px;
		max-width: 680px;
	}

	.file {
		padding: 12px;
	}

	.files {
		list-style: none;
		padding: 0;
		margin: 8px 0;
		font-size: 13.5px;
	}

	.files li {
		padding: 6px 0;
		border-bottom: 1px solid var(--border);
		display: flex;
		gap: 8px;
		align-items: center;
	}

	.status-line {
		margin: 8px 0 12px;
	}

	.progress-bar {
		height: 6px;
		border-radius: 999px;
		background: var(--bg-hover);
		overflow: hidden;
		margin: 12px 0 20px;
	}

	.indeterminate {
		display: block;
		height: 100%;
		width: 40%;
		background: linear-gradient(90deg, var(--accent), var(--up));
		animation: slide 1.2s ease-in-out infinite;
	}

	@keyframes slide {
		0% {
			transform: translateX(-100%);
		}
		100% {
			transform: translateX(280%);
		}
	}

	.actions {
		display: flex;
		gap: 10px;
		flex-wrap: wrap;
		margin-top: 16px;
	}

	.error {
		color: var(--danger);
	}

	@media (max-width: 860px) {
		.split {
			grid-template-columns: 1fr;
		}
	}
</style>
