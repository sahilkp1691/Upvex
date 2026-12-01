<script>
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { isMarketingAuthed, marketingLogin, marketingLogout } from '$lib/marketingAuth.js';
	import Logo from '$lib/Logo.svelte';

	let { children } = $props();

	let ready = $state(false);
	let authed = $state(false);
	let username = $state('');
	let password = $state('');
	let error = $state('');

	let presenting = $derived(/^\/marketing\/(investor|customer)/.test(page.url.pathname));

	onMount(() => {
		authed = isMarketingAuthed();
		ready = true;
	});

	function submit(e) {
		e.preventDefault();
		error = '';
		if (!marketingLogin(username.trim(), password)) {
			error = 'Wrong username or password.';
			password = '';
			return;
		}
		authed = true;
		username = '';
		password = '';
	}

	function logout() {
		marketingLogout();
		authed = false;
		goto('/marketing');
	}
</script>

{#if !ready}
	<div class="gate mesh-bg">
		<p class="muted">Loading…</p>
	</div>
{:else if !authed}
	<div class="gate mesh-bg">
		<form class="panel" onsubmit={submit}>
			<div class="brand"><Logo size={28} /></div>
			<p class="eyebrow">Marketing</p>
			<h1>Pitch decks</h1>
			<p class="muted lead">Sign in to open the Investor or Customer presentation.</p>
			<label class="label" for="m-user">Username</label>
			<input id="m-user" class="input" autocomplete="username" bind:value={username} required />
			<label class="label" for="m-pass">Password</label>
			<input
				id="m-pass"
				class="input"
				type="password"
				autocomplete="current-password"
				bind:value={password}
				required
			/>
			{#if error}
				<p class="err">{error}</p>
			{/if}
			<button class="btn btn-primary" type="submit">Enter</button>
		</form>
	</div>
{:else if presenting}
	{@render children()}
{:else}
	<div class="shell mesh-bg">
		<header class="top">
			<a href="/marketing" class="brand"><Logo size={22} /></a>
			<span class="muted">Marketing</span>
			<button class="btn btn-sm btn-ghost" type="button" onclick={logout}>Sign out</button>
		</header>
		{@render children()}
	</div>
{/if}

<style>
	.gate {
		min-height: 100vh;
		display: grid;
		place-items: center;
		padding: 28px;
	}

	.panel {
		width: min(420px, 100%);
		background: var(--bg-elevated);
		border: 1px solid var(--border);
		border-radius: calc(var(--radius) + 4px);
		box-shadow: var(--shadow);
		padding: 32px 28px 28px;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.panel h1 {
		font-size: 1.85rem;
		letter-spacing: -0.04em;
		margin: 0 0 4px;
	}

	.lead {
		margin: 0 0 18px;
		font-size: 15px;
	}

	.panel .btn {
		margin-top: 14px;
		align-self: stretch;
	}

	.err {
		color: var(--danger);
		font-size: 14px;
		margin: 8px 0 0;
	}

	.shell {
		min-height: 100vh;
	}

	.top {
		display: flex;
		align-items: center;
		gap: 14px;
		padding: 16px 28px;
		border-bottom: 1px solid var(--border);
		background: var(--bg-elevated);
	}

	.top .btn {
		margin-left: auto;
	}

	.brand {
		display: inline-flex;
		text-decoration: none;
		color: inherit;
	}
</style>
