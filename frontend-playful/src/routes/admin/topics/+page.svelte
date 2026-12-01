<script>
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';

	onMount(() => {
		goto('/admin/catalog', { replaceState: true });
	});
</script>

<p class="faint">Moved to Platform catalog…</p>
