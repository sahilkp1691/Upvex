<script>
	import { goto } from '$app/navigation';
	import { currentUser, userLoaded } from '$lib/stores.js';
	import { postLoginPath } from '$lib/workspace.js';
	import MarketingFrame from '$lib/MarketingFrame.svelte';
	import ContactForm from '$lib/ContactForm.svelte';

	$effect(() => {
		if ($userLoaded && $currentUser) {
			goto(postLoginPath($currentUser));
		}
	});
</script>

<svelte:head>
	<title>Upvex — Generate the course from the requirement</title>
	<meta
		name="description"
		content="Generate a course from the requirement. Diagnose what people know, build a prerequisite graph from your materials, and teach the gap at the root."
	/>
</svelte:head>

<MarketingFrame>
	<section class="hero">
		<div class="hero-copy">
			<p class="eyebrow">Any course, from the requirement</p>
			<h1>Close the gap at the root.</h1>
			<p class="sub">
				Bring a role, a standard, or the materials you already have. Upvex generates the course,
				finds the prerequisite that is actually missing, and teaches that.
			</p>
			<div class="cta">
				<a href="/auth" class="btn btn-primary btn-lg">Start for your team</a>
				<a href="#contact" class="btn btn-lg">Contact us</a>
			</div>
			<p class="fine">Any subject. Seat-based plans. Your materials stay the source of the course.</p>
			<p class="fine"><a href="/preview">See a sample team in week 6</a></p>
		</div>

		<aside class="panel" aria-hidden="true">
			<div class="panel-top">
				<span>Root gaps</span>
				<span class="panel-org">Example course</span>
			</div>
			<ul>
				<li>
					<div class="row-top">
						<span class="concept">Spark partitioning</span>
						<span class="tag tag-warn">Root</span>
					</div>
					<p>Blocking 7 learners. Unlocks optimization and joins.</p>
					<div class="progress-bar"><span style="width: 28%"></span></div>
				</li>
				<li>
					<div class="row-top">
						<span class="concept">Shuffle mechanics</span>
						<span class="tag tag-dim">Downstream</span>
					</div>
					<p>Waiting on the root gap above.</p>
					<div class="progress-bar"><span style="width: 46%"></span></div>
				</li>
				<li class="clear">
					<div class="row-top">
						<span class="concept">Broadcast joins</span>
						<span class="tag tag-up">Clear</span>
					</div>
					<p>Mastered. No lesson queued.</p>
					<div class="progress-bar"><span style="width: 86%"></span></div>
				</li>
			</ul>
			<p class="panel-foot">Lessons generated from your runbooks, not a generic catalog.</p>
		</aside>
	</section>

	<section class="band">
		<div class="band-inner">
			<article>
				<h2>Diagnose</h2>
				<p>Adaptive checks map mastery, then walk upstream to the concept that actually blocks the team.</p>
			</article>
			<article>
				<h2>Your materials</h2>
				<p>PDF, Word, PowerPoint, and Excel become a prerequisite graph instead of another file dump.</p>
			</article>
			<article>
				<h2>Manager proof</h2>
				<p>Heatmaps, roster progress, and CSV exports give L&amp;D something to show besides completion rates.</p>
			</article>
		</div>
	</section>

	<section class="how" id="how">
		<p class="eyebrow">How it works</p>
		<h2>A graph you curate. Lessons the model writes. A view managers can trust.</h2>
		<div class="steps">
			<article>
				<span class="n">01</span>
				<h3>Upload the standard</h3>
				<p>Internal docs become concepts and prerequisites. Clone a starter graph or generate one from what you already teach.</p>
			</article>
			<article>
				<span class="n">02</span>
				<h3>Find the root gap</h3>
				<p>Each learner is scored per concept. Weakness is traced to the earliest missing prerequisite, not the last quiz they failed.</p>
			</article>
			<article>
				<span class="n">03</span>
				<h3>Teach that, then manage it</h3>
				<p>Lessons match the gap and the person’s level. Managers see who is blocked, on what, and whether the cohort moved.</p>
			</article>
		</div>
	</section>

	<section class="pricing" id="pricing">
		<p class="eyebrow">Pricing</p>
		<h2>Seat-based. Start with a design-partner pilot.</h2>
		<div class="price-grid">
			<div class="price-tier">
				<span class="tier">Team</span>
				<p class="amount">£79<span>/seat/mo</span></p>
				<p class="tier-note">For a squad that wants diagnostics and a shared graph.</p>
				<ul>
					<li>Diagnostics and personalized roadmaps</li>
					<li>AI lessons and an org leaderboard</li>
					<li>Up to 5 company courses</li>
					<li>Minimum 5 seats</li>
				</ul>
				<a href="/auth" class="btn">Start trial</a>
			</div>
			<div class="price-tier featured">
				<span class="tier">Business</span>
				<p class="amount">£129<span>/seat/mo</span></p>
				<p class="tier-note">For L&amp;D leads who need the heatmap and the builder.</p>
				<ul>
					<li>Everything in Team</li>
					<li>Manager gap heatmap and CSV</li>
					<li>Upload to AI skill-graph builder</li>
					<li>Up to 25 company courses</li>
				</ul>
				<a href="#contact" class="btn btn-primary">Talk to us</a>
			</div>
		</div>
	</section>

	<section class="contact" id="contact">
		<div class="contact-copy">
			<p class="eyebrow">Contact</p>
			<h2>Tell us who you want to train.</h2>
			<p class="muted">
				One team, one course, and the requirement you already have. We’ll say whether a pilot is a fit.
			</p>
		</div>
		<div class="contact-panel">
			<ContactForm />
		</div>
	</section>
</MarketingFrame>

<style>
	.hero {
		max-width: 1120px;
		margin: 0 auto;
		padding: 72px 28px 64px;
		display: grid;
		grid-template-columns: 1.05fr 0.95fr;
		gap: 56px;
		align-items: center;
	}

	.hero h1 {
		font-size: clamp(2.7rem, 5.4vw, 4.35rem);
		letter-spacing: -0.045em;
		line-height: 0.98;
		margin: 0 0 18px;
		max-width: 11ch;
	}

	.sub {
		color: var(--text-dim);
		font-size: 18px;
		line-height: 1.5;
		max-width: 42ch;
		margin: 0 0 28px;
	}

	.cta {
		display: flex;
		gap: 10px;
		flex-wrap: wrap;
		margin-bottom: 16px;
	}

	.btn-lg {
		padding: 12px 20px;
		font-size: 15px;
	}

	.fine {
		margin: 0;
		color: var(--text-faint);
		font-size: 13.5px;
		max-width: 42ch;
	}

	.panel {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: calc(var(--radius) + 6px);
		box-shadow: var(--shadow);
		padding: 18px 18px 14px;
	}

	.panel-top,
	.row-top {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 12px;
	}

	.panel-top {
		padding: 0 6px 12px;
		font-size: 12px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--text-faint);
	}

	.panel-org {
		color: var(--accent);
		letter-spacing: 0.04em;
	}

	.panel ul {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	.panel li {
		padding: 14px 14px 12px;
		border-radius: var(--radius);
		background: var(--bg);
		border: 1px solid var(--border);
	}

	.panel li.clear {
		opacity: 0.72;
	}

	.concept {
		font-family: var(--font-display);
		font-weight: 700;
		font-size: 15px;
	}

	.panel li p {
		margin: 6px 0 10px;
		color: var(--text-dim);
		font-size: 13.5px;
	}

	.panel-foot {
		margin: 12px 6px 2px;
		font-size: 12.5px;
		color: var(--text-faint);
	}

	.band {
		border-top: 1px solid var(--border);
		border-bottom: 1px solid var(--border);
		background: color-mix(in srgb, var(--bg-elevated) 70%, var(--bg));
	}

	.band-inner {
		max-width: 1120px;
		margin: 0 auto;
		padding: 28px;
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 28px;
	}

	.band h2 {
		font-size: 15px;
		margin: 0 0 6px;
		letter-spacing: -0.02em;
	}

	.band p {
		margin: 0;
		color: var(--text-dim);
		font-size: 14.5px;
	}

	.how,
	.pricing,
	.contact {
		max-width: 1120px;
		margin: 0 auto;
		padding: 80px 28px 8px;
		width: 100%;
	}

	.how h2,
	.pricing h2,
	.contact h2 {
		font-size: clamp(1.7rem, 3vw, 2.35rem);
		letter-spacing: -0.035em;
		max-width: 18ch;
		margin: 0 0 28px;
	}

	.steps {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 14px;
	}

	.steps article {
		padding: 22px 22px 24px;
		border: 1px solid var(--border);
		border-radius: var(--radius);
		background: var(--bg-elevated);
		min-height: 220px;
	}

	.steps h3 {
		font-size: 1.15rem;
		margin: 0 0 8px;
	}

	.steps p {
		margin: 0;
		color: var(--text-dim);
		font-size: 15px;
	}

	.n {
		display: block;
		margin-bottom: 28px;
		font-family: var(--font-display);
		font-weight: 700;
		font-size: 13px;
		letter-spacing: 0.12em;
		color: var(--accent);
	}

	.price-grid {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 16px;
		max-width: 820px;
	}

	.price-tier {
		padding: 28px 26px 24px;
		border: 1px solid var(--border);
		border-radius: calc(var(--radius) + 2px);
		background: var(--bg-elevated);
	}

	.price-tier.featured {
		border-color: color-mix(in srgb, var(--accent) 55%, var(--border));
		box-shadow: var(--shadow);
		background:
			linear-gradient(180deg, var(--accent-soft), transparent 90px),
			var(--bg-elevated);
	}

	.tier {
		font-size: 12px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--text-dim);
	}

	.amount {
		font-family: var(--font-display);
		font-size: 2.6rem;
		font-weight: 700;
		margin: 10px 0 6px;
		letter-spacing: -0.04em;
		line-height: 1;
	}

	.amount span {
		font-size: 0.95rem;
		font-weight: 500;
		color: var(--text-faint);
		letter-spacing: 0;
	}

	.tier-note {
		margin: 0 0 16px;
		color: var(--text-dim);
		font-size: 14.5px;
		min-height: 2.8em;
	}

	.price-tier ul {
		margin: 0 0 22px;
		padding: 0;
		list-style: none;
		color: var(--text);
		font-size: 14.5px;
	}

	.price-tier li {
		padding: 8px 0;
		border-top: 1px solid var(--border);
	}

	.contact {
		display: grid;
		grid-template-columns: 0.8fr 1.2fr;
		gap: 36px;
		align-items: start;
		padding-bottom: 72px;
		scroll-margin-top: 80px;
	}

	.how,
	.pricing {
		scroll-margin-top: 80px;
	}

	.contact h2 {
		margin-bottom: 12px;
	}

	.contact-panel {
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: calc(var(--radius) + 4px);
		box-shadow: var(--shadow);
		padding: 22px 22px 18px;
	}

	@media (max-width: 900px) {
		.hero,
		.band-inner,
		.steps,
		.price-grid,
		.contact {
			grid-template-columns: 1fr;
		}

		.hero {
			padding-top: 40px;
			gap: 32px;
		}

		.hero h1 {
			max-width: none;
		}

		.tier-note {
			min-height: 0;
		}
	}
</style>
