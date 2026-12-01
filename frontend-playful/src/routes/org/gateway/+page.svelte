<script>
	import { goto } from '$app/navigation';
	import { currentUser, userLoaded, gamification } from '$lib/stores.js';
	import { learningAppPath, isOrgManagerUser } from '$lib/workspace.js';
	import Logo from '$lib/Logo.svelte';
	import ThemeToggle from '$lib/ThemeToggle.svelte';
	import { setDevAdminSession } from '$lib/api.js';
	import { supabase, authEnabled } from '$lib/supabase.js';

	$effect(() => {
		if (!$userLoaded) return;
		if (!$currentUser) {
			goto('/auth');
			return;
		}
		if ($currentUser.is_admin) {
			goto('/gateway');
			return;
		}
		if (!isOrgManagerUser($currentUser)) {
			goto(learningAppPath($currentUser));
		}
	});

	async function signOut() {
		setDevAdminSession(false);
		if (authEnabled) await supabase.auth.signOut();
		currentUser.set(null);
		gamification.set(null);
		goto('/');
	}
</script>

<svelte:head><title>Choose workspace — Upvex</title></svelte:head>

{#if $userLoaded && $currentUser && isOrgManagerUser($currentUser) && !$currentUser.is_admin}
	<div class="wrap mesh-bg">
		<div class="top">
			<Logo size={24} />
			<div class="top-right">
				<ThemeToggle />
				<button class="btn btn-sm btn-ghost" onclick={signOut}>Sign out</button>
			</div>
		</div>

		<section class="hero">
			<p class="eyebrow">Team access</p>
			<h1>Where do you want to go?</h1>
			<p class="muted lead">
				You’re a manager for {$currentUser.organization?.name || 'your organization'}. Open team
				admin tools, or jump into the learning app.
			</p>
		</section>

		<section class="choices">
			<a class="choice" href="/org">
				<span class="k">Team admin</span>
				<span class="t">Organization</span>
				<span class="d">Roster, gap heatmap, skill graphs, courses, and billing for your team.</span>
			</a>
			<a class="choice" href={learningAppPath($currentUser)}>
				<span class="k">Product</span>
				<span class="t">Learning app</span>
				<span class="d">Roadmaps, diagnostics, and lessons — the learner experience.</span>
			</a>
		</section>

		<p class="hint muted">
			Signed in as {$currentUser.display_name || $currentUser.email}
		</p>
	</div>
{/if}

<style>
	.wrap {
		min-height: 100vh;
		padding: 28px 28px 64px;
		max-width: 880px;
		margin: 0 auto;
	}

	.top {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 56px;
	}

	.top-right {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.hero h1 {
		margin: 0 0 12px;
		font-size: clamp(1.8rem, 4vw, 2.4rem);
	}

	.lead {
		max-width: 38rem;
		font-size: 1.05rem;
		line-height: 1.5;
		margin: 0;
	}

	.choices {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
		gap: 14px;
		margin-top: 36px;
	}

	.choice {
		display: flex;
		flex-direction: column;
		gap: 6px;
		padding: 22px 24px;
		border: 1px solid var(--border);
		border-radius: var(--radius);
		background: var(--bg-elevated);
		box-shadow: var(--shadow);
		text-decoration: none;
		color: inherit;
		transition:
			border-color 0.15s,
			transform 0.12s;
	}

	.choice:hover {
		border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
		text-decoration: none;
		transform: translateY(-1px);
	}

	.k {
		font-size: 11px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--accent);
	}

	.t {
		font-family: var(--font-display);
		font-weight: 700;
		font-size: 1.2rem;
	}

	.d {
		color: var(--text-dim);
		font-size: 14.5px;
		line-height: 1.45;
	}

	.hint {
		margin-top: 28px;
		font-size: 13.5px;
	}
</style>
