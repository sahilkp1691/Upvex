<script>
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { get, post } from '$lib/api.js';
	import { currentUser, userLoaded, pushToast } from '$lib/stores.js';

	let token = $state('');
	let busy = $state(false);

	$effect(() => {
		token = page.url.searchParams.get('token') || '';
	});

	$effect(() => {
		if (!$userLoaded) return;
		if (!$currentUser) {
			goto(`/auth`);
		}
	});

	async function accept() {
		if (!token.trim()) return;
		busy = true;
		try {
			await post('/orgs/invites/accept', { token: token.trim() });
			currentUser.set(await get('/me'));
			pushToast('Joined organization', '', 'success');
			goto('/org');
		} catch (err) {
			pushToast('Could not join', err.message, 'error');
		} finally {
			busy = false;
		}
	}
</script>

<svelte:head><title>Join team — Upvex</title></svelte:head>

<div class="page narrow">
	<h1>Join your team</h1>
	<p class="muted">Paste the invite token from your manager, or open the invite link they sent.</p>
	<input class="input" placeholder="Invite token" bind:value={token} />
	<button class="btn btn-primary" disabled={busy || !token.trim()} onclick={accept}>
		{busy ? 'Joining...' : 'Accept invite'}
	</button>
</div>

<style>
	.narrow {
		max-width: 480px;
	}

	.input {
		margin: 16px 0;
		width: 100%;
	}
</style>
