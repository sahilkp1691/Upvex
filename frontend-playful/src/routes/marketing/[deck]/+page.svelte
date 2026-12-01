<script>
	import { page } from '$app/state';
	import { goto } from '$app/navigation';

	const allowed = {
		investor: { title: 'Investor deck', src: '/marketing/decks/investor.html' },
		customer: { title: 'Customer deck', src: '/marketing/decks/customer.html' }
	};

	let deck = $derived(allowed[page.params.deck]);

	$effect(() => {
		if (!deck) goto('/marketing');
	});
</script>

<svelte:head>
	<title>{deck ? `${deck.title} — Upvex` : 'Marketing — Upvex'}</title>
</svelte:head>

{#if deck}
	<div class="present">
		<a class="exit" href="/marketing">All decks</a>
		<iframe title={deck.title} src={deck.src} allowfullscreen></iframe>
	</div>
{/if}

<style>
	.present {
		position: fixed;
		inset: 0;
		background: #0c0b0a;
		z-index: 100;
	}

	iframe {
		width: 100%;
		height: 100%;
		border: 0;
		display: block;
		background: #0c0b0a;
	}

	.exit {
		position: fixed;
		top: 14px;
		left: 14px;
		z-index: 110;
		padding: 7px 12px;
		border-radius: 8px;
		background: rgba(20, 19, 17, 0.82);
		border: 1px solid #3d3932;
		color: #f4f0e8;
		font-size: 13px;
		font-weight: 600;
		text-decoration: none;
		opacity: 0;
		transition: opacity 0.2s;
	}

	.present:hover .exit {
		opacity: 0.9;
	}

	.exit:hover {
		text-decoration: none;
		border-color: #7dcec0;
		color: #7dcec0;
	}
</style>
