<script>
	import MarketingFrame from '$lib/MarketingFrame.svelte';
	import ContactForm from '$lib/ContactForm.svelte';
</script>

<svelte:head>
	<title>Contact — Upvex</title>
	<meta
		name="description"
		content="Talk to Upvex about generating a course from your requirement."
	/>
</svelte:head>

<MarketingFrame>
	<section class="wrap">
		<div class="copy">
			<p class="eyebrow">Contact</p>
			<h1>Tell us about the team you want to level up.</h1>
			<p class="muted lead">
				A short note is enough: who learns, what the course has to cover, and whether you already have
				materials we should generate it from.
			</p>
			<ul>
				<li>We reply from a person, not a sequence.</li>
				<li>Pilots start with one team and one course.</li>
				<li>No seat is billed until you choose a plan.</li>
			</ul>
		</div>
		<div class="panel">
			<ContactForm />
		</div>
	</section>
</MarketingFrame>

<style>
	.wrap {
		max-width: 1120px;
		margin: 0 auto;
		padding: 56px 28px 72px;
		display: grid;
		grid-template-columns: 0.9fr 1.1fr;
		gap: 48px;
		align-items: start;
	}

	h1 {
		font-size: clamp(2rem, 4vw, 2.8rem);
		letter-spacing: -0.04em;
		margin: 0 0 14px;
	}

	.lead {
		font-size: 17px;
		max-width: 42ch;
	}

	ul {
		margin: 8px 0 0;
		padding: 0;
		list-style: none;
		color: var(--text-dim);
	}

	li {
		padding: 8px 0 8px 16px;
		border-top: 1px solid var(--border);
		position: relative;
	}

	li::before {
		content: '';
		position: absolute;
		left: 0;
		top: 16px;
		width: 6px;
		height: 6px;
		border-radius: 50%;
		background: var(--accent);
	}

	.panel {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: calc(var(--radius) + 4px);
		box-shadow: var(--shadow);
		padding: 26px 26px 22px;
	}

	@media (max-width: 860px) {
		.wrap {
			grid-template-columns: 1fr;
			gap: 28px;
			padding-top: 36px;
		}
	}
</style>
