<script>
	const decks = [
		{
			id: 'investor',
			title: 'Investor deck',
			tag: 'Internal',
			blurb:
				'Problem, product loop, GTM, unit economics, path to £10k MRR, and the design-partner ask.',
			meta: '19 slides · speaker notes · UK pricing'
		},
		{
			id: 'customer',
			title: 'Customer deck',
			tag: 'External',
			blurb:
				'Any department can build a course, with a non-technical and a technical walkthrough.',
			meta: '14 slides · speaker notes · pilot proposal'
		}
	];
</script>

<svelte:head>
	<title>Marketing decks — Upvex</title>
</svelte:head>

<main class="page">
	<p class="eyebrow">Presentations</p>
	<h1>Choose a deck</h1>
	<p class="muted intro">
		Open fullscreen with <kbd>F</kbd>, advance with arrows or click, speaker notes with <kbd>N</kbd>.
	</p>

	<div class="grid">
		{#each decks as d (d.id)}
			<a class="card deck" href={`/marketing/${d.id}`}>
				<span class="tag" class:tag-accent={d.id === 'investor'} class:tag-up={d.id === 'customer'}
					>{d.tag}</span
				>
				<h2>{d.title}</h2>
				<p>{d.blurb}</p>
				<span class="meta faint">{d.meta}</span>
				<span class="start">Start presentation</span>
			</a>
		{/each}
	</div>
</main>

<style>
	.page {
		max-width: 960px;
		margin: 0 auto;
		padding: 48px 28px 80px;
	}

	.page h1 {
		font-size: clamp(2rem, 4vw, 2.8rem);
		letter-spacing: -0.04em;
		margin: 0 0 10px;
	}

	.intro {
		margin: 0 0 36px;
		font-size: 17px;
		max-width: 48ch;
	}

	kbd {
		font-family: var(--mono);
		font-size: 12.5px;
		padding: 1px 6px;
		border-radius: 4px;
		border: 1px solid var(--border-strong);
		background: var(--bg-elevated);
	}

	.grid {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 18px;
	}

	.deck {
		text-align: left;
		cursor: pointer;
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: 10px;
		padding: 28px 26px 24px;
		text-decoration: none;
		color: inherit;
		transition:
			border-color 0.15s,
			transform 0.12s,
			box-shadow 0.15s;
	}

	.deck:hover {
		border-color: var(--accent);
		box-shadow: var(--shadow);
		transform: translateY(-2px);
		text-decoration: none;
	}

	.deck h2 {
		font-size: 1.55rem;
		margin: 0;
		letter-spacing: -0.03em;
	}

	.deck p {
		margin: 0;
		color: var(--text-dim);
		font-size: 15.5px;
		line-height: 1.5;
		flex: 1;
	}

	.meta {
		font-size: 13.5px;
	}

	.start {
		margin-top: 8px;
		font-weight: 650;
		color: var(--accent);
		font-size: 14.5px;
	}

	@media (max-width: 720px) {
		.grid {
			grid-template-columns: 1fr;
		}
	}
</style>
