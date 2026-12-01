<script>
	import { goto } from '$app/navigation';
	import { onMount } from 'svelte';

	onMount(() => {
		goto('/admin/orgs', { replaceState: true });
	});
</script>

<p class="faint">Content review is per tenant — open an organization…</p>
