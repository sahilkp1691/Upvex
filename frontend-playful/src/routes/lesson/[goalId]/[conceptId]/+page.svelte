<script>
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { get, post } from '$lib/api.js';
	import { renderMarkdown } from '$lib/markdown.js';
	import LessonVisual from '$lib/LessonVisual.svelte';
	import LessonInteractive from '$lib/lesson/LessonInteractive.svelte';
	import SqlSandbox from '$lib/sandbox/SqlSandbox.svelte';
	import { pushToast, gamification, refreshGamification } from '$lib/stores.js';
	import { get as getStore } from 'svelte/store';

	const goalId = page.params.goalId;
	const conceptId = page.params.conceptId;

	let phase = $state('loading'); // loading | generating | lesson | quiz | done | failed
	let content = $state(null);
	let error = $state('');
	let pollTimer = null;
	let loadingMsgIndex = $state(0);
	let leveledUp = $state(false);
	let previousLevel = $state(null);

	const loadingMessages = [
		'Crafting your lesson...',
		'Tuning it to your level...',
		'Checking your root gaps...',
		'Sharpening the examples...',
		'Almost there — plotting your vector up...'
	];

	// quiz state
	let answers = $state([]);
	let sandboxStates = $state({});
	let quizResult = $state(null);
	let submittingQuiz = $state(false);
	let sandboxPassed = $state({});

	let isSandboxQuiz = $derived(
		content?.quiz?.mode === 'sandbox' || content?.quiz?.mode === 'mixed'
	);

	let hasSandboxQuestion = $derived(
		content?.quiz?.questions?.some((q) => q.type === 'sandbox_sql') ?? false
	);

	$effect(() => {
		load();
		const msgTimer = setInterval(() => {
			loadingMsgIndex = (loadingMsgIndex + 1) % loadingMessages.length;
		}, 2600);
		return () => {
			clearInterval(msgTimer);
			if (pollTimer) clearTimeout(pollTimer);
		};
	});

	async function load() {
		try {
			handle(await get(`/content/${goalId}/${conceptId}`));
		} catch (err) {
			error = err.message;
			phase = 'failed';
		}
	}

	function handle(res) {
		const prevVisits = content?.visit_count;
		const prevCompletions = content?.completion_count;
		const prevLast = content?.last_visited_at;
		content = {
			...res,
			visit_count: res.visit_count ?? prevVisits ?? 0,
			completion_count: res.completion_count ?? prevCompletions ?? 0,
			last_visited_at: res.last_visited_at ?? prevLast ?? null
		};
		if (res.status === 'ready') {
			answers = res.quiz.questions.map((q) => {
				if (q.type === 'sandbox_sql') {
					return { user_sql: q.starter_sql || '', hints_used: 0, check_attempts: 0, passed: false };
				}
				return { selected_option: null, answer_text: '' };
			});
			sandboxStates = {};
			sandboxPassed = {};
			phase = 'lesson';
		} else if (res.status === 'failed') {
			error = res.error || 'Generation failed';
			phase = 'failed';
		} else {
			phase = 'generating';
			pollTimer = setTimeout(poll, 2000);
		}
	}

	function plural(n, word) {
		return `${n} ${word}${n === 1 ? '' : 's'}`;
	}

	async function poll() {
		try {
			handle(await get(`/content/status/${content.content_id}`));
		} catch {
			pollTimer = setTimeout(poll, 3000);
		}
	}

	async function retry() {
		phase = 'loading';
		error = '';
		await load();
	}

	let canSubmitQuiz = $derived(
		content?.quiz &&
			answers.every((a, i) => {
				const q = content.quiz.questions[i];
				if (q.type === 'sandbox_sql') {
					return a.passed || (a.user_sql || '').trim().length > 0;
				}
				return q.type === 'multiple_choice'
					? a.selected_option !== null
					: a.answer_text.trim().length > 0;
			})
	);

	function onSandboxStateChange(i, state) {
		answers[i] = { ...answers[i], ...state };
		sandboxStates[i] = state;
	}

	function onSandboxPassed(i) {
		sandboxPassed[i] = true;
		answers[i] = { ...answers[i], passed: true };
	}

	async function submitQuiz() {
		submittingQuiz = true;
		leveledUp = false;
		const before = getStore(gamification);
		previousLevel = before?.level ?? null;
		try {
			quizResult = await post(`/content/${goalId}/${conceptId}/submit-quiz`, {
				generated_content_id: content.content_id,
				answers: answers.map((a, i) => {
					const q = content.quiz.questions[i];
					if (q.type === 'sandbox_sql') {
						return {
							question_index: i,
							user_sql: a.user_sql || '',
							hints_used: a.hints_used || 0,
							check_attempts: a.check_attempts || 0
						};
					}
					return {
						question_index: i,
						selected_option: a.selected_option,
						answer_text: a.answer_text || null
					};
				})
			});
			phase = 'done';
			if (previousLevel != null && quizResult.level > previousLevel) {
				leveledUp = true;
			}
			await refreshGamification(get);
			pushToast(`+${quizResult.xp_earned} XP`, `Streak: ${quizResult.streak.current} days`, 'xp');
			if (quizResult.streak?.broken && quizResult.streak?.previous) {
				pushToast(
					'Streak lost',
					quizResult.streak.message ||
						`Your ${quizResult.streak.previous}-day streak ended. Starting fresh.`,
					'error',
					7000
				);
			} else if (quizResult.streak?.message && quizResult.streak?.extended) {
				pushToast('Streak', quizResult.streak.message, 'info', 4500);
			}
			for (const b of quizResult.badges_earned) {
				pushToast(`Badge earned: ${b.name}`, b.description, 'badge', 6000);
			}
			if (leveledUp) {
				pushToast(`Level up!`, `You reached level ${quizResult.level}`, 'xp', 5000);
			}
		} catch (err) {
			pushToast('Quiz submission failed', err.message, 'error');
		} finally {
			submittingQuiz = false;
		}
	}

	let levelPct = $derived(
		quizResult?.xp_to_next_level != null
			? Math.min(
					100,
					Math.round(
						(quizResult.xp_into_level /
							(quizResult.xp_into_level + quizResult.xp_to_next_level || 1)) *
							100
					)
				)
			: 0
	);
</script>

<svelte:head><title>Lesson — Upvex</title></svelte:head>

<div class="page lesson-page" class:sandbox-mode={phase === 'quiz' && hasSandboxQuestion}>
	{#if phase === 'loading'}
		<div class="skeleton-stack center-skel" aria-busy="true">
			<div class="skel skel-pulse"></div>
			<div class="skel skel-title"></div>
			<div class="skel skel-line"></div>
		</div>
	{:else if phase === 'generating'}
		<div class="generating">
			<div class="pulse-arrow">
				<svg width="58" height="58" viewBox="0 0 32 32" fill="none">
					<path fill="var(--accent)" d="M5.2 22.6 16 7.2 26.8 22.6 16 17.4Z" />
				</svg>
			</div>
			<h2>{loadingMessages[loadingMsgIndex]}</h2>
			{#if content?.visit_count}
				<p class="visit-meta center-meta">
					Visited {plural(content.visit_count, 'time')} · Completed {plural(
						content.completion_count ?? 0,
						'time'
					)}
				</p>
			{/if}
			<p class="muted">
				Upvex is generating this lesson specifically for your profile — your level, your gaps, your
				style. First time takes a moment; it's cached for you and similar learners after.
			</p>
		</div>
	{:else if phase === 'failed'}
		<div class="card center-card">
			<h2>Generation hit a snag</h2>
			<p class="muted">{error}</p>
			<button class="btn btn-primary" onclick={retry}>Try again</button>
		</div>
	{:else if phase === 'lesson' && content?.lesson}
		<article class="lesson">
			<a href={`/roadmap/${goalId}`} class="back">Back to roadmap</a>
			{#if content.visit_count != null}
				<p class="visit-meta">
					Visited {plural(content.visit_count, 'time')} · Completed {plural(
						content.completion_count ?? 0,
						'time'
					)}
				</p>
			{/if}
			<h1>{content.lesson.title}</h1>
			<p class="intro">{content.lesson.intro}</p>

			{#each content.lesson.sections as section, i (i)}
				<section>
					<h2>{section.heading}</h2>
					<div class="md-body">{@html renderMarkdown(section.body)}</div>
					{#if section.visual}
						<LessonVisual visual={section.visual} />
					{/if}
					{#if section.code_example}
						<pre><code>{section.code_example.code}</code></pre>
					{/if}
					{#if section.interactive}
						<LessonInteractive interactive={section.interactive} />
					{/if}
				</section>
			{/each}

			<div class="card takeaways">
				<h3>Key takeaways</h3>
				<ul>
					{#each content.lesson.key_takeaways as t, i (i)}
						<li>{t}</li>
					{/each}
				</ul>
			</div>

			<div class="card check">
				<h3>Before the quiz, think about this</h3>
				<p class="muted">{content.lesson.check_understanding}</p>
			</div>

			<button class="btn btn-primary big" onclick={() => (phase = 'quiz')}>
				Take the quiz
			</button>
		</article>
	{:else if phase === 'quiz' && content?.quiz}
		<div class="quiz" class:sandbox-quiz={hasSandboxQuestion}>
			{#if hasSandboxQuestion}
				<div class="quiz-header">
					<div>
						<h1>SQL Practice Lab</h1>
						<p class="muted">Write real queries against a live database. Run, check, then submit.</p>
					</div>
					<a href={`/roadmap/${goalId}`} class="back-inline">Back to roadmap</a>
				</div>
			{:else}
				<h1>Quick check</h1>
				<p class="muted">Your answers update your knowledge map — honest attempts beat guesses.</p>
			{/if}

			{#each content.quiz.questions as q, i (i)}
				{#if q.type === 'sandbox_sql'}
					<div class="sandbox-wrap">
						<SqlSandbox
							question={q}
							contentId={content.content_id}
							questionIndex={i}
							allowSurprise={true}
							onStateChange={(state) => onSandboxStateChange(i, state)}
							onPassed={() => onSandboxPassed(i)}
						/>
					</div>
				{:else}
					<div class="card q-block">
						<p class="q-text"><strong>{i + 1}.</strong> {q.question_text}</p>
						{#if q.type === 'multiple_choice'}
							<div class="options">
								{#each q.options as opt, oi (oi)}
									<button
										class="option"
										class:selected={answers[i].selected_option === oi}
										onclick={() => (answers[i].selected_option = oi)}
									>
										{opt}
									</button>
								{/each}
							</div>
						{:else}
							<textarea
								class="input"
								rows="3"
								placeholder="A sentence or two..."
								bind:value={answers[i].answer_text}
							></textarea>
						{/if}
					</div>
				{/if}
			{/each}
			<button
				class="btn btn-primary big"
				disabled={!canSubmitQuiz || submittingQuiz}
				onclick={submitQuiz}
			>
				{submittingQuiz ? 'Scoring...' : 'Submit quiz'}
			</button>
		</div>
	{:else if phase === 'done' && quizResult}
		<div class="done">
			{#if leveledUp}
				<div class="level-up-banner">Level up — you reached level {quizResult.level}</div>
			{/if}

			<div class="card score-card">
				<span class="label">Quiz score</span>
				<div class="score-num">{Math.round(quizResult.quiz_score)}</div>
				<div class="reward-row">
					<span class="reward xp">+{quizResult.xp_earned} XP</span>
					<span class="reward streak">
						{quizResult.streak.current} day streak
					</span>
					{#if quizResult.level}
						<span class="reward lvl">Level {quizResult.level}</span>
					{/if}
				</div>
				{#if quizResult.xp_to_next_level != null}
					<div class="level-progress">
						<div class="progress-bar">
							<span style="width: {levelPct}%"></span>
						</div>
						<span class="faint lp-meta"
							>{quizResult.xp_to_next_level} XP to level {quizResult.level + 1}</span
						>
					</div>
				{/if}
				{#if quizResult.root_gap_resolved}
					<p class="resolved">Root gap resolved — concepts that depended on this just got closer.</p>
				{/if}
				{#if quizResult.streak?.broken && quizResult.streak?.previous}
					<p class="streak-lost">
						{quizResult.streak.message ||
							`Your ${quizResult.streak.previous}-day streak was lost. Starting a new one today.`}
					</p>
				{/if}
			</div>

			{#if quizResult.badges_earned?.length}
				<div class="badge-reveal">
					{#each quizResult.badges_earned as b (b.id)}
						<div class="badge-tile earned">
							<span class="tag tag-gold">New badge</span>
							<span class="b-name">{b.name}</span>
							<span class="b-desc">{b.description}</span>
						</div>
					{/each}
				</div>
			{/if}

			<div class="card review">
				<h3>Answer review</h3>
				{#each quizResult.review as r (r.question_index)}
					{@const q = content.quiz.questions[r.question_index]}
					<div class="review-row" class:sandbox-review={q?.type === 'sandbox_sql'}>
						<span class="mark" class:good={r.correct}>{r.correct ? 'Correct' : 'Missed'}</span>
						<div>
							<p class="rq">{q.question_text}</p>
							{#if r.user_sql}
								<pre class="sql-review"><code>{r.user_sql}</code></pre>
							{/if}
							{#if r.issues?.length && !r.correct}
								{#each r.issues as issue, ii (ii)}
									<p class="muted rexp">{issue}</p>
								{/each}
							{/if}
							{#if r.explanation}<p class="muted rexp">{r.explanation}</p>{/if}
						</div>
					</div>
				{/each}
			</div>

			{#if quizResult.gap_reasoning}
				<div class="card">
					<h3>Where you stand now</h3>
					<p>{quizResult.gap_reasoning}</p>
				</div>
			{/if}

			<button class="btn btn-primary big" onclick={() => goto(`/roadmap/${goalId}?celebrate=${conceptId}&root=${quizResult.root_gap_resolved ? '1' : '0'}`)}>
				See your updated map
			</button>
		</div>
	{/if}
</div>

<style>
	.lesson-page {
		max-width: 760px;
	}

	.lesson-page.sandbox-mode {
		max-width: 1200px;
	}

	.center {
		text-align: center;
		padding-top: 80px;
	}

	.center-skel {
		max-width: 420px;
		margin: 80px auto 0;
		align-items: center;
	}

	.skel {
		border-radius: var(--radius-sm);
		background: linear-gradient(90deg, var(--bg-card), var(--bg-hover), var(--bg-card));
		background-size: 200% 100%;
		animation: skel 1.2s ease-in-out infinite;
	}

	.skel-pulse {
		width: 56px;
		height: 56px;
		border-radius: 50%;
	}

	.skel-title {
		height: 28px;
		width: 70%;
	}

	.skel-line {
		height: 14px;
		width: 90%;
	}

	.skeleton-stack {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}

	@keyframes skel {
		0% {
			background-position: 100% 0;
		}
		100% {
			background-position: -100% 0;
		}
	}

	.generating {
		text-align: center;
		padding-top: 90px;
		max-width: 480px;
		margin: 0 auto;
	}

	.pulse-arrow {
		animation: upvex-pulse 1.2s ease-in-out infinite;
		margin-bottom: 18px;
	}

	.center-card {
		text-align: center;
		margin-top: 60px;
	}

	.back {
		display: inline-block;
		margin-bottom: 18px;
		color: var(--text-dim);
		font-size: 14px;
	}

	.visit-meta {
		margin: -8px 0 10px;
		font-size: 13px;
		color: var(--text-faint);
		letter-spacing: 0.01em;
	}

	.visit-meta.center-meta {
		margin: 0 0 12px;
	}

	.lesson,
	.quiz,
	.done {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: calc(var(--radius) + 2px);
		padding: 32px 36px 28px;
		box-shadow: var(--shadow);
	}

	.intro {
		font-size: 18px;
		line-height: 1.55;
		color: var(--text-dim);
	}

	section {
		margin-top: 28px;
	}

	.md-body {
		font-size: 17.5px;
		line-height: 1.65;
		color: var(--text);
	}

	.md-body :global(p) {
		margin: 0 0 0.9em;
	}

	.md-body :global(p:last-child) {
		margin-bottom: 0;
	}

	.md-body :global(ul),
	.md-body :global(ol) {
		margin: 0 0 0.9em;
		padding-left: 1.35em;
	}

	.md-body :global(li) {
		margin-bottom: 0.35em;
	}

	.md-body :global(strong) {
		font-weight: 650;
		color: var(--text);
	}

	.md-body :global(blockquote) {
		margin: 0 0 0.9em;
		padding: 8px 14px;
		border-left: 3px solid var(--accent);
		color: var(--text-dim);
		background: var(--bg-elevated);
		border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
	}

	.md-body :global(pre) {
		margin: 0 0 0.9em;
	}

	.md-body :global(.table-wrap) {
		width: 100%;
		max-width: 100%;
		overflow-x: auto;
		margin: 1em 0;
		border: 1px solid var(--border);
		border-radius: var(--radius-sm);
	}

	.md-body :global(table) {
		width: 100%;
		min-width: 520px;
		border-collapse: collapse;
		font-size: 14px;
		line-height: 1.45;
		margin: 0;
	}

	.md-body :global(thead) {
		background: var(--bg-elevated);
	}

	.md-body :global(th),
	.md-body :global(td) {
		padding: 10px 14px;
		text-align: left;
		vertical-align: top;
		border-bottom: 1px solid var(--border);
		border-right: 1px solid var(--border);
	}

	.md-body :global(th:last-child),
	.md-body :global(td:last-child) {
		border-right: none;
	}

	.md-body :global(tbody tr:last-child td) {
		border-bottom: none;
	}

	.md-body :global(th) {
		font-weight: 650;
		color: var(--text);
		white-space: nowrap;
	}

	.md-body :global(td) {
		color: var(--text-dim);
	}

	.md-body :global(tr:hover td) {
		background: var(--bg-hover);
	}

	.takeaways {
		margin-top: 30px;
	}

	.takeaways ul {
		margin: 8px 0 0;
		padding-left: 20px;
	}

	.takeaways li {
		margin-bottom: 6px;
	}

	.check {
		margin-top: 18px;
		border-left: 3px solid var(--accent);
	}

	.big {
		margin-top: 28px;
		padding: 13px 30px;
		font-size: 16px;
	}

	.q-block {
		margin-top: 16px;
	}

	.q-text {
		font-size: 15.5px;
	}

	.options {
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	.option {
		text-align: left;
		padding: 11px 15px;
		border-radius: var(--radius-sm);
		border: 1px solid var(--border-strong);
		background: var(--bg-elevated);
		color: var(--text);
		font-size: 14.5px;
		cursor: pointer;
	}

	.option:hover {
		border-color: var(--up);
	}

	.option.selected {
		border-color: var(--up);
		background: var(--up-soft);
	}

	.done {
		display: flex;
		flex-direction: column;
		gap: 18px;
	}

	.score-card {
		text-align: center;
		padding: 30px;
	}

	.score-num {
		font-family: var(--font-display);
		font-size: 58px;
		font-weight: 800;
		background: linear-gradient(100deg, var(--accent-bright), var(--up));
		-webkit-background-clip: text;
		background-clip: text;
		color: transparent;
		line-height: 1.1;
	}

	.reward-row {
		display: flex;
		flex-wrap: wrap;
		justify-content: center;
		gap: 10px;
		margin-top: 8px;
	}

	.reward {
		font-size: 13.5px;
		font-weight: 650;
		padding: 5px 12px;
		border-radius: 999px;
		border: 1px solid var(--border);
		background: var(--bg-elevated);
	}

	.reward.xp {
		color: var(--gold);
		border-color: color-mix(in srgb, var(--gold) 40%, var(--border));
	}

	.reward.streak {
		color: var(--warn);
		border-color: color-mix(in srgb, var(--warn) 40%, var(--border));
	}

	.reward.lvl {
		color: var(--up);
		border-color: color-mix(in srgb, var(--up) 40%, var(--border));
	}

	.level-progress {
		margin: 18px auto 0;
		max-width: 280px;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.lp-meta {
		font-size: 12.5px;
	}

	.badge-reveal {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
		gap: 12px;
	}

	.resolved {
		color: var(--up);
		font-weight: 600;
		margin-top: 14px;
	}

	.streak-lost {
		color: var(--danger);
		font-weight: 600;
		margin-top: 10px;
	}

	.review-row {
		display: grid;
		grid-template-columns: 74px 1fr;
		gap: 14px;
		padding: 12px 0;
		border-top: 1px solid var(--border);
	}

	.review-row:first-of-type {
		border-top: none;
	}

	.mark {
		font-size: 12px;
		font-weight: 700;
		color: var(--danger);
		text-transform: uppercase;
		letter-spacing: 0.04em;
		padding-top: 3px;
	}

	.mark.good {
		color: var(--up);
	}

	.rq {
		margin-bottom: 4px;
		font-size: 14.5px;
	}

	.rexp {
		font-size: 13.5px;
		margin: 0;
	}

	.quiz-header {
		display: flex;
		justify-content: space-between;
		align-items: flex-start;
		gap: 16px;
		margin-bottom: 8px;
	}

	.back-inline {
		font-size: 13px;
		color: var(--text-dim);
		white-space: nowrap;
	}

	.sandbox-wrap {
		margin-bottom: 20px;
	}

	.sandbox-quiz .big {
		margin-top: 8px;
	}

	.sql-review {
		margin: 8px 0;
		padding: 10px 12px;
		background: var(--pre-bg);
		border-radius: var(--radius-sm);
		font-size: 12px;
		overflow-x: auto;
	}

	.sandbox-review {
		grid-template-columns: 74px 1fr;
	}

	.sandbox-review .sql-review code {
		font-family: var(--mono);
	}
</style>
