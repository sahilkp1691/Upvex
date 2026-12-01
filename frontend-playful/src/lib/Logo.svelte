<script>
	let { size = 26 } = $props();
</script>

<span class="logo" style="--s: {size}px">
	<svg width={size} height={size} viewBox="0 0 32 32" fill="none" aria-hidden="true">
		<path fill="currentColor" d="M5.2 22.6 16 7.2 26.8 22.6 16 17.4Z" />
	</svg>
	<span class="word">Upvex</span>
</span>

<style>
	.logo {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		font-family: var(--font-display);
		font-weight: 700;
		font-size: calc(var(--s) * 0.7);
		letter-spacing: -0.045em;
		color: var(--text);
	}

	.word {
		color: var(--text);
	}
</style>
