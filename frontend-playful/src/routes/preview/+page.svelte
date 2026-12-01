<script>
	import PreviewNav from '$lib/PreviewNav.svelte';
	import { pushToast } from '$lib/stores.js';
	import {
		org,
		learners,
		staff,
		courses,
		trendLabels,
		priorLevels,
		learnerStatus,
		rootGapHeat,
		columnSummary,
		rosterRows,
		conceptById,
		scoreBand,
		rootGapLabel,
		STATUS_LABEL,
		STATUS_TAG,
		initials
	} from '$lib/previewData.js';

	let query = $state('');
	let inviteEmail = $state('');
	let inviteRole = $state('learner');
	let pending = $state([
		{ email: 'grace@northwind.example', role: 'learner', sent: '26 Nov' },
		{ email: 'ben@northwind.example', role: 'learner', sent: '28 Nov' }
	]);

	let diagnosed = $derived(learners.filter((p) => learnerStatus(p, 'spark') !== 'not-started'));
	let avgLevel = $derived(
		Math.round(diagnosed.reduce((sum, p) => sum + p.courses.spark.level, 0) / diagnosed.length)
	);
	let active = $derived(learners.filter((p) => p.lastActiveDays < 7).length);
	let onAGap = $derived(learners.filter((p) => p.courses.spark.rootGaps.length > 0).length);
	let lessonsWeek = $derived(
		learners.reduce((sum, p) => sum + (p.courses.spark?.lessonsThisWeek ?? 0), 0)
	);
	let heat = $derived(rootGapHeat('spark'));
	let maxHeat = $derived(heat[0]?.count ?? 1);
	let strip = $derived(
		courses.spark.concepts.map((concept) => ({
			...concept,
			...columnSummary(learners, 'spark', concept.id)
		}))
	);
	let weakest = $derived([...strip].filter((c) => c.avg != null).sort((a, b) => a.avg - b.avg)[0]);
	let trend = $derived([
		...priorLevels.map((level, i) => ({ label: trendLabels[i], level })),
		{ label: trendLabels[trendLabels.length - 1], level: avgLevel }
	]);
	let attention = $derived(
		learners
			.filter((p) => ['stalled', 'not-started', 'blocked'].includes(learnerStatus(p, 'spark')))
			.sort((a, b) => {
				const rank = { stalled: 0, 'not-started': 1, blocked: 2 };
				const byStatus = rank[learnerStatus(a, 'spark')] - rank[learnerStatus(b, 'spark')];
				if (byStatus) return byStatus;
				return worst(a) - worst(b);
			})
			.slice(0, 4)
	);
	let rows = $derived(rosterRows());
	let shown = $derived(
		rows.filter((p) => {
			const hay = `${p.name} ${p.email} ${p.team} ${p.role}`.toLowerCase();
			return hay.includes(query.trim().toLowerCase());
		})
	);
	let seats = $derived(learners.length + staff.length);

	function worst(person) {
		const gaps = person.courses.spark?.rootGaps ?? [];
		if (!gaps.length) return 999;
		return Math.min(...gaps.map((id) => person.courses.spark.scores[id] ?? 0));
	}

	function keepInvite() {
		const email = inviteEmail.trim().toLowerCase();
		if (!email.includes('@')) {
			pushToast('Add an email', 'Use a work address.', 'error');
			return;
		}
		pending = [{ email, role: inviteRole, sent: 'Just now' }, ...pending];
		inviteEmail = '';
		pushToast('Invite kept in this preview', 'Nothing was emailed.', 'success');
	}

	function exportCsv() {
		const headers = [
			'name',
			'email',
			'role',
			'team',
			'xp',
			'streak',
			'spark_level',
			'spark_root_gaps',
			'status',
			'last_active'
		];
		const lines = [headers.join(',')];
		for (const person of rows) {
			const rec = person.courses.spark;
			const gaps = (rec?.rootGaps ?? [])
				.map((id) => conceptById('spark', id)?.title)
				.join('; ');
			lines.push(
				[
					person.name,
					person.email,
					person.role,
					person.team,
					person.xp,
					person.streak,
					rec?.level ?? '',
					gaps,
					STATUS_LABEL[learnerStatus(person, 'spark')],
					person.lastActive
				]
					.map(csvCell)
					.join(',')
			);
		}
		const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = 'northwind-analytics-week-6.csv';
		a.click();
		URL.revokeObjectURL(url);
	}

	function csvCell(value) {
		const text = String(value ?? '');
		if (/[",\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
		return text;
	}
</script>

<svelte:head><title>Manager view — sample — Upvex</title></svelte:head>

<div class="page">
	<PreviewNav />

	<header class="head">
		<div>
			<p class="eyebrow">Manager view</p>
			<h1>{org.name}</h1>
			<p class="muted">
				{org.plan} · {seats}/{org.seatLimit} seats · Spark opened {org.opened} · as of {org.asOf}
			</p>
		</div>
		<div class="actions">
			<button type="button" class="btn" onclick={exportCsv}>Export CSV</button>
			<a class="btn btn-primary" href="/preview/heatmap">Open heatmap</a>
		</div>
	</header>

	<section class="kpis" aria-label="This week">
		<article>
			<p class="n">{active}<span>/{learners.length}</span></p>
			<p class="l">Active in the last 7 days</p>
		</article>
		<article>
			<p class="n">{avgLevel}</p>
			<p class="l">Average Spark level, diagnosed</p>
		</article>
		<article>
			<p class="n">{onAGap}</p>
			<p class="l">Still on a root gap</p>
		</article>
		<article>
			<p class="n">{lessonsWeek}</p>
			<p class="l">Lessons finished this week</p>
		</article>
	</section>

	<div class="split">
		<section class="panel">
			<h2>Needs a look</h2>
			<ul class="attention">
				{#each attention as person (person.id)}
					{@const status = learnerStatus(person, 'spark')}
					<li>
						<a href="/preview/heatmap?person={person.id}">
							<span class="avatar">{initials(person.name)}</span>
							<span class="who">
								<strong>{person.name}</strong>
								<span>{person.courses.spark.focus}</span>
							</span>
							<span class="tag {STATUS_TAG[status]}">{STATUS_LABEL[status]}</span>
						</a>
					</li>
				{/each}
			</ul>
		</section>

		<section class="panel">
			<h2>Average level since open</h2>
			<p class="muted tight">Diagnosed learners. Week 1 was {priorLevels[0]}. This week is {avgLevel}.</p>
			<div class="trend">
				{#each trend as point (point.label)}
					<div class="col">
						<span class="val">{point.level}</span>
						<span class="track"><span class="bar" style="height: {point.level}%"></span></span>
						<span class="wk">{point.label}</span>
					</div>
				{/each}
			</div>
		</section>
	</div>

	<div class="split heat-split">
		<section class="panel">
			<h2>Root-gap heatmap</h2>
			<p class="muted tight">
				{heat[0].count} learners have {heat[0].title} as a root gap.
				{#if weakest && weakest.id !== heat[0].id}
					{weakest.short} averages {weakest.avg}, lower than that root, because several of those scores sit downstream.
				{/if}
			</p>
			<div class="bars">
				{#each heat as gap (gap.id)}
					<a class="heat-row" href="/preview/heatmap?concept={gap.id}">
						<span class="heat-label">
							<strong>{gap.title}</strong>
							<span>{gap.blocks}</span>
						</span>
						<span class="bar-track">
							<span class="bar" style="width: {(gap.count / maxHeat) * 100}%"></span>
						</span>
						<span class="heat-count">{gap.count}</span>
					</a>
				{/each}
			</div>
		</section>

		<section class="panel">
			<h2>Cohort average by concept</h2>
			<p class="muted tight">
				A green average can hide a cluster. Open a cell to see the people behind it.
			</p>
			<div class="strip">
				{#each strip as concept (concept.id)}
					<a
						class="strip-cell {scoreBand(concept.avg)}"
						href="/preview/heatmap?concept={concept.id}"
						title={concept.avg == null ? concept.title : `${concept.weak} of ${concept.n} under 60`}
					>
						<span class="strip-score">{concept.avg ?? '—'}</span>
						<span class="strip-name">{concept.short}</span>
					</a>
				{/each}
			</div>
			<p class="muted tiny">Spark only. SQL for the six people who started it is on the heatmap page.</p>
		</section>
	</div>

	<section class="panel">
		<div class="roster-head">
			<h2>Roster</h2>
			<input class="input search" placeholder="Search name, team, or role" bind:value={query} />
		</div>
		{#if shown.length === 0}
			<p class="muted">Nobody matches that search.</p>
		{:else}
			<div class="table">
				<div class="tr head-row">
					<span>Name</span>
					<span>Status</span>
					<span>Level</span>
					<span>Root gap</span>
					<span>XP</span>
					<span>Streak</span>
					<span>Last active</span>
				</div>
				{#each shown as person (person.id)}
					{@const status = learnerStatus(person, 'spark')}
					{@const rec = person.courses.spark}
					<div class="tr">
						<span>
							{#if rec}
								<a href="/preview/heatmap?person={person.id}"><strong>{person.name}</strong></a>
							{:else}
								<strong>{person.name}</strong>
							{/if}
							<span class="muted tiny">{person.team} · {person.email}</span>
						</span>
						<span><span class="tag {STATUS_TAG[status]}">{STATUS_LABEL[status]}</span></span>
						<span>
							{#if rec?.level != null}
								{rec.level}
								{#if person.courses.sql}
									<span class="muted tiny">SQL {person.courses.sql.level}</span>
								{/if}
							{:else}
								<span class="muted">—</span>
							{/if}
						</span>
						<span>{rootGapLabel(person, 'spark')}</span>
						<span>{person.xp.toLocaleString()}</span>
						<span>{person.streak}d</span>
						<span class="muted">{person.lastActive}</span>
					</div>
				{/each}
			</div>
		{/if}
	</section>

	<section class="panel">
		<h2>Invites still open</h2>
		<form class="row" onsubmit={(e) => { e.preventDefault(); keepInvite(); }}>
			<input class="input" type="email" placeholder="email@northwind.example" bind:value={inviteEmail} />
			<select class="input role" bind:value={inviteRole}>
				<option value="learner">Learner</option>
				<option value="manager">Manager</option>
			</select>
			<button class="btn btn-primary" type="submit">Create invite</button>
		</form>
		<ul class="pending">
			{#each pending as invite (invite.email + invite.sent)}
				<li>
					<span>{invite.email}</span>
					<span class="muted">{invite.role} · sent {invite.sent} · not accepted</span>
				</li>
			{/each}
		</ul>
	</section>
</div>

<style>
	.head,
	.roster-head {
		display: flex;
		justify-content: space-between;
		gap: 12px 16px;
		flex-wrap: wrap;
		align-items: flex-end;
	}

	.head {
		margin-bottom: 18px;
	}

	.actions {
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
	}

	.kpis {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 12px;
		margin-bottom: 12px;
	}

	.kpis article,
	.panel {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: var(--radius);
		box-shadow: var(--shadow);
	}

	.kpis article {
		padding: 16px 18px 14px;
	}

	.n {
		margin: 0;
		font-family: var(--font-display);
		font-size: 1.85rem;
		letter-spacing: -0.04em;
		line-height: 1.1;
	}

	.n span {
		font-size: 1rem;
		color: var(--text-faint);
		font-weight: 650;
	}

	.l,
	.tight {
		margin: 4px 0 0;
		color: var(--text-dim);
		font-size: 13.5px;
	}

	.split {
		display: grid;
		grid-template-columns: 1.15fr 0.85fr;
		gap: 12px;
		margin-bottom: 12px;
	}

	.panel {
		padding: 18px 20px 16px;
		margin-bottom: 12px;
	}

	.split .panel {
		margin-bottom: 0;
	}

	.panel h2,
	.roster-head h2 {
		font-size: 1.05rem;
		margin: 0 0 8px;
	}

	.attention {
		list-style: none;
		margin: 8px 0 0;
		padding: 0;
	}

	.attention a {
		display: grid;
		grid-template-columns: auto 1fr auto;
		gap: 10px;
		align-items: center;
		padding: 10px 0;
		border-top: 1px solid var(--border);
		color: inherit;
		text-decoration: none;
	}

	.attention a:hover {
		text-decoration: none;
	}

	.attention a:hover strong {
		color: var(--accent);
	}

	.avatar {
		width: 32px;
		height: 32px;
		border-radius: 999px;
		display: grid;
		place-items: center;
		background: var(--bg-hover);
		color: var(--text-dim);
		font-size: 11px;
		font-weight: 750;
	}

	.who {
		min-width: 0;
	}

	.who strong {
		display: block;
		font-size: 14.5px;
	}

	.who span {
		display: block;
		color: var(--text-dim);
		font-size: 13px;
		line-height: 1.4;
	}

	.trend {
		display: flex;
		align-items: flex-end;
		gap: 8px;
		height: 168px;
		margin-top: 16px;
	}

	.col {
		flex: 1;
		display: flex;
		flex-direction: column;
		align-items: center;
		height: 100%;
		min-width: 0;
	}

	.val {
		font-size: 12px;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		color: var(--text-dim);
	}

	.track {
		flex: 1;
		width: 100%;
		min-height: 0;
		display: flex;
		align-items: flex-end;
		justify-content: center;
	}

	.bar {
		display: block;
		width: 100%;
		max-width: 36px;
		border-radius: 5px 5px 2px 2px;
		background: color-mix(in srgb, var(--accent) 55%, var(--bg-hover));
	}

	.col:last-child .bar {
		background: var(--accent);
	}

	.wk {
		margin-top: 6px;
		font-size: 11px;
		color: var(--text-faint);
		text-align: center;
	}

	.bars {
		display: flex;
		flex-direction: column;
		gap: 8px;
		margin-top: 12px;
	}

	.heat-row {
		display: grid;
		grid-template-columns: minmax(140px, 1.1fr) minmax(80px, 1.4fr) 28px;
		gap: 10px;
		align-items: center;
		color: inherit;
		text-decoration: none;
	}

	.heat-row:hover {
		text-decoration: none;
	}

	.heat-row:hover strong {
		color: var(--accent);
	}

	.heat-label strong,
	.heat-label span {
		display: block;
	}

	.heat-label strong {
		font-size: 13.5px;
		font-weight: 700;
	}

	.heat-label span {
		color: var(--text-faint);
		font-size: 12px;
		line-height: 1.35;
	}

	.bar-track {
		height: 10px;
		background: var(--bg-hover);
		border-radius: 999px;
		overflow: hidden;
	}

	.bar-track .bar {
		display: block;
		height: 100%;
		max-width: none;
		margin: 0;
		border-radius: 999px;
		background: linear-gradient(90deg, var(--warn), var(--danger));
	}

	.heat-count {
		font-variant-numeric: tabular-nums;
		font-weight: 750;
		text-align: right;
	}

	.strip {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(72px, 1fr));
		gap: 6px;
		margin-top: 14px;
	}

	.strip-cell {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 2px;
		padding: 8px 4px 7px;
		border-radius: 6px;
		text-decoration: none;
		min-height: 58px;
	}

	.strip-cell:hover {
		text-decoration: none;
		filter: brightness(0.97);
	}

	.strip-score {
		font-family: var(--font-display);
		font-weight: 700;
		font-size: 1.05rem;
		font-variant-numeric: tabular-nums;
	}

	.strip-name {
		font-size: 11px;
		font-weight: 650;
		text-align: center;
		line-height: 1.2;
	}

	.strip-cell.low { background: var(--danger-soft); color: var(--danger); }
	.strip-cell.mid { background: var(--warn-soft); color: var(--warn); }
	.strip-cell.ok { background: var(--gold-soft); color: var(--gold); }
	.strip-cell.high { background: var(--up-soft); color: var(--up); }
	.strip-cell.empty { background: var(--bg-hover); color: var(--text-faint); }

	.tiny {
		display: block;
		font-size: 12px;
		margin-top: 2px;
	}

	.search {
		max-width: 260px;
		margin-bottom: 8px;
	}

	.table {
		display: flex;
		flex-direction: column;
	}

	.tr {
		display: grid;
		grid-template-columns: 1.5fr 0.7fr 0.55fr 1.1fr 0.45fr 0.45fr 0.7fr;
		gap: 8px;
		padding: 10px 2px;
		border-bottom: 1px solid var(--border);
		font-size: 13.5px;
		align-items: start;
	}

	.head-row {
		font-weight: 700;
		color: var(--text-dim);
		font-size: 12px;
		letter-spacing: 0.04em;
		text-transform: uppercase;
	}

	.row {
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
		margin: 8px 0 12px;
	}

	.row .input {
		flex: 1;
		min-width: 180px;
	}

	.role {
		flex: 0 0 140px !important;
		min-width: 120px !important;
	}

	.pending {
		list-style: none;
		margin: 0;
		padding: 0;
	}

	.pending li {
		display: flex;
		justify-content: space-between;
		gap: 12px;
		flex-wrap: wrap;
		padding: 8px 0;
		border-top: 1px solid var(--border);
		font-size: 14px;
	}

	@media (max-width: 980px) {
		.kpis {
			grid-template-columns: 1fr 1fr;
		}

		.split {
			grid-template-columns: 1fr;
		}

		.tr {
			grid-template-columns: 1fr 1fr;
		}

		.head-row {
			display: none;
		}
	}

	@media (max-width: 640px) {
		.kpis {
			grid-template-columns: 1fr 1fr;
		}
	}
</style>
