<script>
	import { page } from '$app/state';
	import PreviewNav from '$lib/PreviewNav.svelte';
	import {
		courses,
		learners,
		conceptById,
		scoreBand,
		learnerStatus,
		enrolled,
		columnSummary,
		STATUS_LABEL,
		STATUS_TAG,
		initials
	} from '$lib/previewData.js';

	let courseId = $state('spark');
	let filter = $state('all');
	let selected = $state({ personId: 'mateo', conceptId: 'spark_distributed_storage' });

	$effect(() => {
		const course = page.url.searchParams.get('course');
		const person = page.url.searchParams.get('person');
		const concept = page.url.searchParams.get('concept');
		if (!course && !person && !concept) return;
		const cid = course === 'sql' ? 'sql' : 'spark';
		courseId = cid;
		if (person === 'cohort' && concept) {
			selected = { personId: 'cohort', conceptId: concept };
			return;
		}
		if (person) {
			const learner = learners.find((p) => p.id === person);
			const rec = learner?.courses[cid];
			if (!rec) {
				selected = { personId: 'cohort', conceptId: courses[cid].concepts[0].id };
				return;
			}
			const conceptId =
				concept && rec.scores[concept] !== undefined
					? concept
					: rec.rootGaps[0] || courses[cid].concepts[0].id;
			selected = { personId: person, conceptId };
			return;
		}
		if (concept && courses[cid].concepts.some((c) => c.id === concept)) {
			selected = { personId: 'cohort', conceptId: concept };
		}
	});

	let course = $derived(courses[courseId]);
	let people = $derived(enrolled(courseId));

	let visible = $derived(
		people.filter((person) => {
			const rec = person.courses[courseId];
			if (filter === 'gaps') return rec.rootGaps.length > 0;
			if (filter === 'weak') return Object.values(rec.scores).some((s) => s != null && s < 60);
			if (filter === 'quiet') {
				const status = learnerStatus(person, courseId);
				return status === 'stalled' || status === 'not-started';
			}
			return true;
		})
	);

	let counts = $derived({
		all: people.length,
		gaps: people.filter((p) => p.courses[courseId].rootGaps.length > 0).length,
		weak: people.filter((p) => Object.values(p.courses[courseId].scores).some((s) => s != null && s < 60)).length,
		quiet: people.filter((p) => {
			const status = learnerStatus(p, courseId);
			return status === 'stalled' || status === 'not-started';
		}).length
	});

	let summaries = $derived(
		course.concepts.map((concept) => ({
			...concept,
			...columnSummary(people, courseId, concept.id)
		}))
	);

	let weakest = $derived(
		[...summaries].filter((c) => c.avg != null).sort((a, b) => a.avg - b.avg)[0]
	);

	let selectedPerson = $derived(
		selected.personId === 'cohort' ? null : people.find((p) => p.id === selected.personId) ?? null
	);
	let selectedConcept = $derived(conceptById(courseId, selected.conceptId));
	let selectedScore = $derived(
		selectedPerson ? selectedPerson.courses[courseId]?.scores[selected.conceptId] : null
	);
	let selectedIsRoot = $derived(
		!!selectedPerson?.courses[courseId]?.rootGaps.includes(selected.conceptId)
	);
	let cohortCell = $derived(summaries.find((c) => c.id === selected.conceptId) ?? null);

	function setCourse(id) {
		courseId = id;
		filter = 'all';
		const fallback = id === 'sql' ? 'mateo' : 'mateo';
		const concept = id === 'sql' ? 'sql_filtering' : 'spark_distributed_storage';
		selected = { personId: fallback, conceptId: concept };
	}

	function cellStory() {
		if (!selectedConcept) return '';
		if (!selectedPerson) {
			if (!cohortCell || cohortCell.avg == null) return 'Nobody has a score on this concept yet.';
			return `${cohortCell.weak} of ${cohortCell.n} scored people are under 60. The average is ${cohortCell.avg}. An outline on a person’s cell means this concept is their root gap, not just a low score.`;
		}
		const rec = selectedPerson.courses[courseId];
		if (selectedScore == null) {
			return `${selectedPerson.name} has not been scored on ${selectedConcept.title} yet.`;
		}
		if (selectedIsRoot) {
			const holding = selectedConcept.blocks.startsWith('Nothing')
				? 'Nothing else on the path depends on it.'
				: `It is holding back ${selectedConcept.blocks.charAt(0).toLowerCase()}${selectedConcept.blocks.slice(1)}.`;
			return `${selectedConcept.title} is a root gap for ${selectedPerson.name}, at ${selectedScore}. Red cells further along this row are usually symptoms of it. ${holding}`;
		}
		if (selectedScore < 60 && rec.rootGaps.length) {
			const roots = rec.rootGaps.map((id) => conceptById(courseId, id)?.title).join(' and ');
			return `${selectedScore} on ${selectedConcept.title}. The weak score traces back to ${roots}, which is why this cell is not outlined.`;
		}
		if (selectedScore >= 80) {
			return `${selectedPerson.name} is at ${selectedScore}. Nothing is queued on this concept.`;
		}
		return `${selectedScore}. Strong enough to build on, and not the concept holding the rest of the row back.`;
	}
</script>

<svelte:head><title>Performance heatmap — sample — Upvex</title></svelte:head>

<div class="page wide">
	<PreviewNav />

	<header class="head">
		<div>
			<p class="eyebrow">Performance heatmap</p>
			<h1>{course.name}</h1>
			<p class="muted lead">{course.blurb}</p>
		</div>
		<div class="tabs" role="tablist" aria-label="Course">
			{#each Object.values(courses) as c (c.id)}
				<button
					type="button"
					class="btn btn-sm"
					class:btn-primary={courseId === c.id}
					role="tab"
					aria-selected={courseId === c.id}
					onclick={() => setCourse(c.id)}
				>
					{c.name}
				</button>
			{/each}
		</div>
	</header>

	{#if weakest}
		<p class="callout">
			{weakest.title} has the lowest average, {weakest.avg}. Outlines show the root gap for each person,
			which is often an earlier concept than the reddest column.
		</p>
	{/if}

	<div class="layout">
		<div class="grid-card">
			<div class="filters" role="group" aria-label="Filter learners">
				{#each [
					['all', `All ${counts.all}`],
					['gaps', `Has a root gap ${counts.gaps}`],
					['weak', `Any score under 60 ${counts.weak}`],
					['quiet', `Quiet ${counts.quiet}`]
				] as [id, label] (id)}
					<button type="button" class:on={filter === id} onclick={() => (filter = id)}>{label}</button>
				{/each}
			</div>

			<div class="legend">
				<span><i class="swatch high"></i> 80–100</span>
				<span><i class="swatch ok"></i> 60–79</span>
				<span><i class="swatch mid"></i> 40–59</span>
				<span><i class="swatch low"></i> Under 40</span>
				<span><i class="swatch empty"></i> Not scored</span>
				<span><i class="swatch root"></i> Outline = root gap</span>
			</div>

			<div class="scroller">
				<table>
					<thead>
						<tr>
							<th class="name-col" scope="col">Learner</th>
							{#each course.concepts as concept (concept.id)}
								<th scope="col" title={concept.title}>{concept.short}</th>
							{/each}
						</tr>
					</thead>
					<tbody>
						{#each visible as person (person.id)}
							{@const rec = person.courses[courseId]}
							{@const status = learnerStatus(person, courseId)}
							<tr class:picked={selected.personId === person.id}>
								<th scope="row" class="name-col">
									<button
										type="button"
										class="who"
										onclick={() =>
											(selected = {
												personId: person.id,
												conceptId: rec.rootGaps[0] || course.concepts[0].id
											})}
									>
										<span class="avatar">{initials(person.name)}</span>
										<span>
											<strong>{person.name}</strong>
											<span class="meta">{person.team} · {STATUS_LABEL[status]}</span>
										</span>
									</button>
								</th>
								{#each course.concepts as concept (concept.id)}
									{@const score = rec.scores[concept.id]}
									{@const isRoot = rec.rootGaps.includes(concept.id)}
									<td>
										<button
											type="button"
											class="cell {scoreBand(score)}"
											class:root={isRoot}
											class:on={selected.personId === person.id && selected.conceptId === concept.id}
											aria-pressed={selected.personId === person.id && selected.conceptId === concept.id}
											aria-label="{person.name}, {concept.title}, {score == null ? 'not scored' : score}{isRoot ? ', root gap' : ''}"
											onclick={() => (selected = { personId: person.id, conceptId: concept.id })}
										>
											{score == null ? '—' : score}
										</button>
									</td>
								{/each}
							</tr>
						{:else}
							<tr>
								<td class="empty-filter" colspan={course.concepts.length + 1}>Nobody matches this filter.</td>
							</tr>
						{/each}
					</tbody>
					<tfoot>
						<tr>
							<th scope="row" class="name-col cohort">Cohort avg</th>
							{#each summaries as concept (concept.id)}
								<td>
									<button
										type="button"
										class="cell {scoreBand(concept.avg)}"
										class:on={selected.personId === 'cohort' && selected.conceptId === concept.id}
										title={concept.avg == null ? 'No scores' : `${concept.weak} of ${concept.n} under 60`}
										onclick={() => (selected = { personId: 'cohort', conceptId: concept.id })}
									>
										{concept.avg == null ? '—' : concept.avg}
									</button>
								</td>
							{/each}
						</tr>
					</tfoot>
				</table>
			</div>
		</div>

		<aside class="detail" aria-live="polite">
			{#if selectedConcept}
				<p class="eyebrow">{selectedPerson ? selectedPerson.team : 'Cohort'}</p>
				<h2>{selectedPerson ? selectedPerson.name : 'Everyone scored'}</h2>
				<p class="concept-name">{selectedConcept.title}</p>
				<p class="score {scoreBand(selectedPerson ? selectedScore : cohortCell?.avg)}">
					{selectedPerson
						? selectedScore == null
							? '—'
							: selectedScore
						: cohortCell?.avg == null
							? '—'
							: cohortCell.avg}
				</p>
				{#if selectedIsRoot}
					<p><span class="tag tag-danger">Root gap</span></p>
				{:else if selectedPerson && selectedScore != null && selectedScore < 60}
					<p><span class="tag tag-warn">Downstream</span></p>
				{/if}
				<p class="story">{cellStory()}</p>
				{#if selectedPerson}
					{@const rec = selectedPerson.courses[courseId]}
					<dl>
						<div>
							<dt>Status</dt>
							<dd><span class="tag {STATUS_TAG[learnerStatus(selectedPerson, courseId)]}">{STATUS_LABEL[learnerStatus(selectedPerson, courseId)]}</span></dd>
						</div>
						<div>
							<dt>Level</dt>
							<dd>{rec.level ?? '—'}</dd>
						</div>
						<div>
							<dt>This week</dt>
							<dd>{rec.lessonsThisWeek} lessons · {selectedPerson.streak}d streak</dd>
						</div>
						<div>
							<dt>Last active</dt>
							<dd>{selectedPerson.lastActive}</dd>
						</div>
						<div>
							<dt>Root gaps</dt>
							<dd>
								{#if rec.rootGaps.length}
									{rec.rootGaps.map((id) => conceptById(courseId, id)?.title).join(', ')}
								{:else if learnerStatus(selectedPerson, courseId) === 'not-started'}
									Diagnostic not opened
								{:else}
									None
								{/if}
							</dd>
						</div>
					</dl>
					<p class="focus">{rec.focus}</p>
				{/if}
			{:else}
				<p class="muted">Select a cell.</p>
			{/if}
		</aside>
	</div>
</div>

<style>
	.wide {
		max-width: 1440px;
	}

	.head {
		display: flex;
		justify-content: space-between;
		gap: 16px;
		align-items: flex-end;
		flex-wrap: wrap;
		margin-bottom: 14px;
	}

	.lead {
		max-width: 68ch;
		margin: 0;
	}

	.tabs {
		display: flex;
		gap: 8px;
	}

	.callout {
		margin: 0 0 16px;
		padding: 12px 14px;
		border-radius: var(--radius-sm);
		background: var(--accent-soft);
		color: var(--text);
		font-size: 14.5px;
	}

	.layout {
		display: grid;
		grid-template-columns: minmax(0, 1fr) 300px;
		gap: 16px;
		align-items: start;
	}

	.grid-card,
	.detail {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: var(--radius);
		box-shadow: var(--shadow);
	}

	.grid-card {
		padding: 14px;
		min-width: 0;
	}

	.filters {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		margin-bottom: 12px;
	}

	.filters button {
		border: 1px solid var(--border);
		background: var(--bg);
		color: var(--text-dim);
		border-radius: 999px;
		padding: 5px 11px;
		font: inherit;
		font-size: 13px;
		font-weight: 650;
		cursor: pointer;
	}

	.filters button.on {
		background: var(--accent-soft);
		color: var(--accent);
		border-color: color-mix(in srgb, var(--accent) 35%, var(--border));
	}

	.legend {
		display: flex;
		flex-wrap: wrap;
		gap: 10px 14px;
		margin-bottom: 12px;
		color: var(--text-dim);
		font-size: 12.5px;
	}

	.legend span {
		display: inline-flex;
		align-items: center;
		gap: 6px;
	}

	.swatch {
		width: 14px;
		height: 14px;
		border-radius: 3px;
		display: inline-block;
	}

	.swatch.root {
		background: transparent;
		box-shadow: inset 0 0 0 2px var(--danger);
	}

	.scroller {
		overflow-x: auto;
	}

	table {
		border-collapse: separate;
		border-spacing: 4px;
		width: 100%;
		min-width: 760px;
	}

	th {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.01em;
		color: var(--text-faint);
		text-align: center;
		padding: 0 2px 6px;
		line-height: 1.2;
		vertical-align: bottom;
	}

	.name-col {
		position: sticky;
		left: 0;
		text-align: left;
		min-width: 176px;
		background: var(--bg-elevated);
		z-index: 1;
		text-transform: none;
		letter-spacing: 0;
	}

	.who {
		display: flex;
		align-items: center;
		gap: 8px;
		width: 100%;
		text-align: left;
		border: 0;
		background: transparent;
		color: inherit;
		font: inherit;
		cursor: pointer;
		padding: 2px 4px;
		border-radius: 6px;
	}

	.who:hover,
	tr.picked .who {
		background: var(--accent-soft);
	}

	.avatar {
		width: 28px;
		height: 28px;
		border-radius: 999px;
		display: grid;
		place-items: center;
		background: var(--bg-hover);
		color: var(--text-dim);
		font-size: 11px;
		font-weight: 750;
		flex: none;
	}

	.who strong {
		display: block;
		font-size: 13.5px;
		font-weight: 700;
	}

	.meta {
		display: block;
		color: var(--text-faint);
		font-size: 12px;
		font-weight: 550;
	}

	.cell {
		width: 100%;
		min-width: 48px;
		height: 34px;
		border: 0;
		border-radius: 5px;
		font: inherit;
		font-size: 12.5px;
		font-weight: 750;
		font-variant-numeric: tabular-nums;
		cursor: pointer;
	}

	.cell:hover {
		filter: brightness(0.97);
	}

	.cell:focus-visible,
	.who:focus-visible,
	.filters button:focus-visible {
		outline: 2px solid var(--accent);
		outline-offset: 1px;
	}

	.cell.low {
		background: var(--danger-soft);
		color: var(--danger);
	}

	.cell.mid {
		background: var(--warn-soft);
		color: var(--warn);
	}

	.cell.ok {
		background: var(--gold-soft);
		color: var(--gold);
	}

	.cell.high {
		background: var(--up-soft);
		color: var(--up);
	}

	.cell.empty {
		background: var(--bg-hover);
		color: var(--text-faint);
		font-weight: 600;
	}

	.cell.root {
		box-shadow: inset 0 0 0 2px var(--danger);
	}

	.cell.on {
		box-shadow: inset 0 0 0 2px var(--text);
	}

	.cell.root.on {
		box-shadow: inset 0 0 0 2px var(--text), inset 0 -3px 0 var(--danger);
	}

	.cohort {
		font-size: 12.5px;
		color: var(--text-dim);
		font-weight: 700;
	}

	.empty-filter {
		text-align: left;
		color: var(--text-dim);
		padding: 12px;
	}

	.detail {
		padding: 18px 18px 16px;
		position: sticky;
		top: 76px;
	}

	.detail h2 {
		margin: 0 0 4px;
		font-size: 1.25rem;
	}

	.concept-name {
		margin: 0;
		color: var(--text-dim);
		font-size: 14px;
	}

	.score {
		margin: 8px 0 10px;
		font-family: var(--font-display);
		font-size: 2.4rem;
		letter-spacing: -0.04em;
		line-height: 1;
	}

	.score.low { color: var(--danger); }
	.score.mid { color: var(--warn); }
	.score.ok { color: var(--gold); }
	.score.high { color: var(--up); }
	.score.empty { color: var(--text-faint); }

	.story,
	.focus {
		font-size: 14.5px;
		color: var(--text);
	}

	.focus {
		margin: 12px 0 0;
		color: var(--text-dim);
	}

	dl {
		margin: 14px 0 0;
	}

	dl div {
		display: grid;
		grid-template-columns: 92px 1fr;
		gap: 8px;
		padding: 7px 0;
		border-top: 1px solid var(--border);
		font-size: 13.5px;
	}

	dt {
		color: var(--text-faint);
		font-weight: 650;
	}

	dd {
		margin: 0;
	}

	@media (max-width: 980px) {
		.layout {
			grid-template-columns: 1fr;
		}

		.detail {
			position: static;
		}
	}
</style>
